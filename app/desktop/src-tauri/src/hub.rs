//! Local AI hub (`jarvis_hub`): discovery, process lifetime, HTTP queries and token handling.
//! Contract: docs/CONTRACT.md. The hub token never leaves the Rust side.

use crate::chat::{self, Outcome};
use reqwest::{Client, Url};
use serde::{Deserialize, Serialize};
use std::{
    os::windows::process::CommandExt,
    path::{Path, PathBuf},
    process::{Child, Command, Stdio},
    sync::Mutex,
    time::Duration,
};

const CREATE_NO_WINDOW: u32 = 0x0800_0000;
const DEFAULT_URL: &str = "http://127.0.0.1:8799";
pub const MCP_ID: &str = "jarvis-hub";

/// The hub process, only when this app instance started it.
static CHILD: Mutex<Option<Child>> = Mutex::new(None);
static START_GATE: tokio::sync::Mutex<()> = tokio::sync::Mutex::const_new(());

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct HubPaths {
    pub root: PathBuf,
    pub hub_dir: PathBuf,
    pub python: PathBuf,
}

#[derive(Clone, Deserialize)]
pub struct HubInfo {
    pub url: String,
    pub token: String,
}

#[derive(Serialize)]
pub struct HubStatus {
    pub found: bool,
    pub running: bool,
    pub owned: bool,
    pub url: String,
}

#[derive(Serialize, Deserialize, Default)]
pub struct HubProvider {
    pub id: String,
    #[serde(default)]
    pub label: String,
    #[serde(default)]
    pub kind: String,
    #[serde(default)]
    pub ready: bool,
    #[serde(default)]
    pub hint: String,
}

/// Shared data folder of the merged project (`JARVIS_ONE_HOME` overrides).
pub fn data_home() -> Option<PathBuf> {
    home_from(
        std::env::var_os("JARVIS_ONE_HOME").map(PathBuf::from),
        std::env::var_os("LOCALAPPDATA").map(PathBuf::from),
    )
}

fn home_from(explicit: Option<PathBuf>, local: Option<PathBuf>) -> Option<PathBuf> {
    explicit
        .filter(|p| !p.as_os_str().is_empty())
        .or_else(|| local.map(|p| p.join("JarvisOne")))
}

/// Explicit environment pair wins; otherwise walk up from each start folder.
pub fn discover(env_python: Option<PathBuf>, env_dir: Option<PathBuf>, starts: &[PathBuf]) -> Option<HubPaths> {
    if let (Some(python), Some(hub_dir)) = (env_python, env_dir) {
        if python.is_file() && hub_dir.join("jarvis_hub").is_dir() {
            let root = hub_dir.parent()?.to_path_buf();
            return Some(HubPaths { root, hub_dir, python });
        }
    }
    starts.iter().flat_map(|s| s.ancestors()).find_map(|root| {
        let hub_dir = root.join("hub");
        let python = root.join(".venv").join("Scripts").join("python.exe");
        (hub_dir.join("jarvis_hub").is_dir() && python.is_file()).then(|| HubPaths {
            root: root.to_path_buf(),
            hub_dir,
            python,
        })
    })
}

/// An installed build never searches the current folder: it may hold someone else's `python.exe`.
fn search_starts(exe: Option<PathBuf>, cwd: Option<PathBuf>, debug: bool) -> Vec<PathBuf> {
    [exe, cwd.filter(|_| debug)].into_iter().flatten().collect()
}

pub fn locate() -> Option<HubPaths> {
    let starts = search_starts(
        std::env::current_exe().ok(),
        std::env::current_dir().ok(),
        cfg!(debug_assertions),
    );
    discover(
        std::env::var_os("JARVIS_HUB_PYTHON").map(PathBuf::from),
        std::env::var_os("JARVIS_HUB_DIR").map(PathBuf::from),
        &starts,
    )
}

fn loopback_url(raw: &str) -> Option<Url> {
    let url = Url::parse(raw.trim()).ok()?;
    let local = matches!(url.host_str(), Some("127.0.0.1" | "localhost" | "[::1]"));
    (url.scheme() == "http" && local).then_some(url)
}

/// Parses `hub.json`; anything that is not a loopback HTTP hub is ignored.
pub fn read_info_from(home: &Path) -> Option<HubInfo> {
    let raw = std::fs::read(home.join("hub.json")).ok()?;
    let info: HubInfo = serde_json::from_slice(&raw).ok()?;
    (loopback_url(&info.url).is_some() && !info.token.trim().is_empty()).then_some(info)
}

pub fn read_info() -> Option<HubInfo> {
    read_info_from(&data_home()?)
}

pub fn same_origin(a: &str, b: &str) -> bool {
    match (loopback_url(a), loopback_url(b)) {
        (Some(a), Some(b)) => {
            a.host_str() == b.host_str() && a.port_or_known_default() == b.port_or_known_default()
        }
        _ => false,
    }
}

/// The hub issues a new token at every start, so requests to it use the current one.
pub fn substitute_key(base_url: &str, saved: String, info: Option<&HubInfo>) -> String {
    match info {
        Some(info) if same_origin(base_url, &info.url) => info.token.clone(),
        _ => saved,
    }
}

pub fn effective_key(base_url: &str, saved: String) -> String {
    substitute_key(base_url, saved, read_info().as_ref())
}

fn current_url() -> String {
    read_info().map_or_else(|| DEFAULT_URL.to_owned(), |i| i.url.trim_end_matches('/').to_owned())
}

async fn healthy(client: &Client) -> bool {
    let url = format!("{}/health", current_url());
    let request = chat::route(&url, client)
        .get(&url)
        .timeout(Duration::from_millis(800));
    matches!(request.send().await, Ok(r) if r.status().is_success())
}

fn spawn_hub(paths: &HubPaths) -> Outcome<Child> {
    Command::new(&paths.python)
        .args(["-m", "jarvis_hub", "serve"])
        .current_dir(&paths.hub_dir)
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .creation_flags(CREATE_NO_WINDOW)
        .spawn()
        .map_err(|e| format!("Không khởi chạy được hub AI: {e}"))
}

/// Starts the hub unless one already answers `/health`, then waits until it does.
pub async fn ensure_running(client: &Client) -> Outcome<()> {
    let _gate = START_GATE.lock().await;
    if healthy(client).await {
        return Ok(());
    }
    let paths = locate().ok_or("Không tìm thấy hub AI (thư mục hub/ và .venv).")?;
    stop();
    *CHILD.lock().unwrap() = Some(spawn_hub(&paths)?);
    for _ in 0..40 {
        tokio::time::sleep(Duration::from_millis(250)).await;
        if healthy(client).await {
            return Ok(());
        }
        let exited = CHILD.lock().unwrap().as_mut().map_or(true, |c| !matches!(c.try_wait(), Ok(None)));
        if exited {
            break;
        }
    }
    Err("Hub AI không phản hồi sau khi khởi động.".into())
}

/// Stops the hub (and its children) only if this app started it.
pub fn stop() {
    let Some(mut child) = CHILD.lock().unwrap().take() else {
        return;
    };
    if matches!(child.try_wait(), Ok(None)) {
        let _ = Command::new("taskkill")
            .args(["/PID", &child.id().to_string(), "/T", "/F"])
            .creation_flags(CREATE_NO_WINDOW)
            .status();
        let _ = child.kill();
    }
    let _ = child.wait();
}

pub async fn status(client: &Client) -> HubStatus {
    HubStatus {
        found: locate().is_some(),
        running: healthy(client).await,
        owned: CHILD.lock().unwrap().is_some(),
        url: current_url(),
    }
}

async fn get_json(client: &Client, info: &HubInfo, path: &str) -> Outcome<serde_json::Value> {
    let url = format!("{}{path}", info.url.trim_end_matches('/'));
    let response = chat::route(&url, client)
        .get(&url)
        .bearer_auth(&info.token)
        .timeout(Duration::from_secs(20))
        .send()
        .await
        .map_err(|_| "Không kết nối được hub AI.".to_owned())?;
    if !response.status().is_success() {
        return Err(format!("Hub AI trả lỗi HTTP {}.", response.status().as_u16()));
    }
    response.json().await.map_err(|_| "Hub AI trả dữ liệu không hợp lệ.".to_owned())
}

pub async fn providers(client: &Client) -> Outcome<Vec<HubProvider>> {
    ensure_running(client).await?;
    let info = read_info().ok_or("Hub AI chưa ghi hub.json.")?;
    let raw = get_json(client, &info, "/providers").await?;
    serde_json::from_value(raw).map_err(|_| "Danh sách nhà cung cấp không hợp lệ.".to_owned())
}

pub fn valid_model(model: &str) -> bool {
    model.len() <= 200 && model.contains(':') && !model.chars().any(|c| c.is_whitespace() || c.is_control())
}

/// Catalogue entry for the hub's stdio MCP server (multi-cursor and pet control).
pub fn catalog_item(paths: &HubPaths) -> crate::mcp::McpCatalogItem {
    crate::mcp::McpCatalogItem {
        id: MCP_ID.into(),
        name: "Jarvis Hub (đa con trỏ & pet)".into(),
        category: "Máy tính".into(),
        description: "Công cụ điều khiển nhiều con trỏ chuột cùng lúc và điều khiển pet trên màn hình.".into(),
        transport: "stdio".into(),
        runtime: "python".into(),
        command: paths.python.to_string_lossy().into_owned(),
        args: vec!["-m".into(), "jarvis_hub".into(), "mcp".into()],
        url: String::new(),
        fields: Vec::new(),
        official: true,
    }
}

/// Built only from the discovered paths, never from values sent by the webview.
pub fn mcp_input(paths: &HubPaths) -> crate::mcp::McpServerInput {
    let item = catalog_item(paths);
    crate::mcp::McpServerInput {
        id: item.id,
        name: item.name,
        transport: item.transport,
        command: item.command,
        args: item.args,
        cwd: paths.hub_dir.to_string_lossy().into_owned(),
        url: String::new(),
        env: Default::default(),
        headers: Default::default(),
        keep_existing_secrets: false,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn fake_tree(root: &Path) {
        std::fs::create_dir_all(root.join("hub/jarvis_hub")).unwrap();
        std::fs::create_dir_all(root.join(".venv/Scripts")).unwrap();
        std::fs::write(root.join(".venv/Scripts/python.exe"), b"").unwrap();
    }

    #[test]
    fn discovery_walks_up_and_env_pair_wins() {
        let a = tempfile::tempdir().unwrap();
        let b = tempfile::tempdir().unwrap();
        fake_tree(a.path());
        fake_tree(b.path());
        let deep = a.path().join("app/desktop/target/debug");
        std::fs::create_dir_all(&deep).unwrap();
        let found = discover(None, None, &[deep.clone()]).unwrap();
        assert_eq!(found.root, a.path());
        let python = b.path().join(".venv/Scripts/python.exe");
        let found = discover(Some(python), Some(b.path().join("hub")), &[deep]).unwrap();
        assert_eq!(found.root, b.path());
        let empty = tempfile::tempdir().unwrap();
        assert_eq!(discover(None, None, &[empty.path().to_path_buf()]), None);
    }

    #[test]
    fn token_is_substituted_only_for_the_hub_origin() {
        let info = HubInfo { url: "http://127.0.0.1:8799".into(), token: "fresh".into() };
        let key = |url: &str| substitute_key(url, "saved".into(), Some(&info));
        assert_eq!(key("http://127.0.0.1:8799/v1"), "fresh");
        assert_eq!(key("http://127.0.0.1:8800/v1"), "saved");
        assert_eq!(key("https://api.example.com/v1"), "saved");
        assert_eq!(substitute_key("http://127.0.0.1:8799/v1", "saved".into(), None), "saved");
    }

    #[test]
    fn hub_json_must_point_at_loopback() {
        let home = tempfile::tempdir().unwrap();
        let write = |url: &str| {
            let body = serde_json::json!({"url": url, "token": "t", "pid": 1}).to_string();
            std::fs::write(home.path().join("hub.json"), body).unwrap();
        };
        write("http://127.0.0.1:9000");
        assert!(read_info_from(home.path()).is_some());
        write("http://evil.example.com:9000");
        assert!(read_info_from(home.path()).is_none());
        assert_eq!(home_from(Some("x".into()), Some("y".into())), Some("x".into()));
        assert_eq!(home_from(None, Some("y".into())), Some(PathBuf::from("y").join("JarvisOne")));
    }

    #[test]
    fn release_builds_ignore_the_current_folder() {
        let (exe, cwd) = (PathBuf::from("exe"), PathBuf::from("cwd"));
        assert_eq!(search_starts(Some(exe.clone()), Some(cwd.clone()), false), [exe.clone()]);
        assert_eq!(search_starts(Some(exe.clone()), Some(cwd.clone()), true), [exe, cwd]);
    }

    #[test]
    fn model_names_need_a_vendor_prefix() {
        assert!(valid_model("chatgpt:") && valid_model("claudecode:sonnet"));
        assert!(!valid_model("gpt 4:") && !valid_model("plain"));
    }
}
