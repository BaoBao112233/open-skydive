//! Control channel of the desktop pet (`pet.json`, one JSON line each way).
//! Every call has a short timeout; state updates are fire-and-forget.

use crate::chat::Outcome;
use serde_json::{json, Value};
use std::{
    io::{BufRead, BufReader, Read, Write},
    net::{Ipv4Addr, SocketAddr, TcpStream},
    os::windows::process::CommandExt,
    path::Path,
    process::{Child, Command, Stdio},
    sync::{mpsc, Mutex, OnceLock},
    time::Duration,
};

const CREATE_NO_WINDOW: u32 = 0x0800_0000;
const MAX_LINE: usize = 64 * 1024;
const TIMEOUT: Duration = Duration::from_millis(700);
/// Changing the look reloads images, which takes much longer than a state update.
const SLOW_TIMEOUT: Duration = Duration::from_secs(5);
static LAST_STATE: Mutex<&str> = Mutex::new("idle");
const UI_OPS: [&str; 7] = ["ping", "skins", "preview", "set_skin", "delete_skin", "appearance", "language"];

/// One request line: parameters plus `token` and `op`, which parameters cannot override.
pub fn message(token: &str, op: &str, params: &Value) -> Outcome<String> {
    let mut body = params.as_object().cloned().unwrap_or_default();
    body.insert("token".into(), token.into());
    body.insert("op".into(), op.into());
    let line = format!("{}\n", Value::Object(body));
    if line.len() > MAX_LINE {
        return Err("Yêu cầu gửi tới pet quá dài.".into());
    }
    Ok(line)
}

fn timeout_for(op: &str) -> Duration {
    if matches!(op, "set_skin" | "appearance" | "preview" | "import_skin" | "delete_skin") {
        SLOW_TIMEOUT
    } else {
        TIMEOUT
    }
}

pub fn request_at(home: &Path, op: &str, params: &Value) -> Outcome<Value> {
    let offline = || "Pet chưa chạy.".to_owned();
    let raw = std::fs::read(home.join("pet.json")).map_err(|_| offline())?;
    let info: Value = serde_json::from_slice(&raw).map_err(|_| offline())?;
    let port = info["port"].as_u64().and_then(|p| u16::try_from(p).ok()).ok_or_else(offline)?;
    let line = message(info["token"].as_str().ok_or_else(offline)?, op, params)?;
    let addr = SocketAddr::from((Ipv4Addr::LOCALHOST, port));
    let mut stream = TcpStream::connect_timeout(&addr, TIMEOUT).map_err(|_| offline())?;
    let _ = stream.set_read_timeout(Some(timeout_for(op)));
    let _ = stream.set_write_timeout(Some(TIMEOUT));
    stream.write_all(line.as_bytes()).map_err(|_| offline())?;
    let mut reply = String::new();
    BufReader::new(stream.take(MAX_LINE as u64)).read_line(&mut reply).map_err(|_| offline())?;
    let reply: Value = serde_json::from_str(&reply).map_err(|_| "Pet trả lời không hợp lệ.")?;
    if reply["ok"] != true {
        return Err(reply["error"].as_str().unwrap_or("Pet từ chối yêu cầu.").to_owned());
    }
    Ok(reply)
}

pub fn request(op: &str, params: &Value) -> Outcome<Value> {
    let home = crate::hub::data_home().ok_or("Không xác định được thư mục dữ liệu.")?;
    request_at(&home, op, params)
}

/// Requests allowed from the settings page.
pub fn ui_request(op: &str, params: &Value) -> Outcome<Value> {
    if !UI_OPS.contains(&op) {
        return Err("Thao tác pet không được phép.".into());
    }
    request(op, params)
}

/// Queues an assistant state; one worker keeps the order and never blocks the caller.
pub fn state(value: &'static str) {
    static QUEUE: OnceLock<mpsc::Sender<&'static str>> = OnceLock::new();
    let queue = QUEUE.get_or_init(|| {
        let (tx, rx) = mpsc::channel::<&'static str>();
        std::thread::spawn(move || {
            for value in rx {
                let _ = request("state", &json!({ "value": value }));
            }
        });
        tx
    });
    *LAST_STATE.lock().unwrap() = value;
    let _ = queue.send(value);
}

fn needs_idle(last: &str) -> bool {
    matches!(last, "listening" | "thinking" | "working")
}

/// Listening can end in many ways (silence, cancel, error): all of them hide or fail the overlay.
pub fn end_listening() {
    let listening = *LAST_STATE.lock().unwrap() == "listening";
    if listening {
        state("idle");
    }
}

/// On app exit the queue may never drain, so a busy pet is told directly.
pub fn shutdown() {
    if needs_idle(*LAST_STATE.lock().unwrap()) {
        let _ = request("state", &json!({ "value": "idle" }));
    }
}

fn spawn_pet() -> Outcome<Child> {
    let paths = crate::hub::locate().ok_or("Không tìm thấy thư mục pet/ và .venv.")?;
    let script = paths.root.join("pet").join("taskbar_roomba.py");
    let pythonw = paths.python.with_file_name("pythonw.exe");
    if !script.is_file() || !pythonw.is_file() {
        return Err("Thiếu pet/taskbar_roomba.py hoặc pythonw.exe.".into());
    }
    Command::new(pythonw)
        .arg(&script)
        .current_dir(paths.root.join("pet"))
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .creation_flags(CREATE_NO_WINDOW)
        .spawn()
        .map_err(|e| format!("Không khởi chạy được pet: {e}"))
}

/// Returns once the pet answers. Concurrent calls wait here and never start a second pet.
pub fn start() -> Outcome<()> {
    static CHILD: Mutex<Option<Child>> = Mutex::new(None);
    let mut child = CHILD.lock().unwrap();
    if request("ping", &Value::Null).is_ok() {
        return Ok(());
    }
    if !child.as_mut().is_some_and(|c| matches!(c.try_wait(), Ok(None))) {
        *child = Some(spawn_pet()?);
    }
    for _ in 0..20 {
        std::thread::sleep(Duration::from_millis(500));
        if request("ping", &Value::Null).is_ok() {
            return Ok(());
        }
    }
    Err("Pet chưa phản hồi sau khi khởi động.".into())
}

pub fn stop() -> Outcome<()> {
    request("quit", &Value::Null).map(|_| ())
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::net::TcpListener;

    #[test]
    fn look_changes_wait_longer_and_busy_states_are_cleared() {
        assert_eq!(timeout_for("set_skin"), SLOW_TIMEOUT);
        assert_eq!(timeout_for("appearance"), SLOW_TIMEOUT);
        assert_eq!(timeout_for("state"), TIMEOUT);
        assert!(needs_idle("listening") && needs_idle("working") && !needs_idle("done"));
    }

    #[test]
    fn message_is_one_line_and_params_cannot_override_auth() {
        let line = message("secret", "state", &json!({"value": "working", "token": "x", "op": "quit"})).unwrap();
        assert!(line.ends_with('\n') && line.matches('\n').count() == 1);
        let body: Value = serde_json::from_str(&line).unwrap();
        assert_eq!(body, json!({"token": "secret", "op": "state", "value": "working"}));
        assert!(message("t", "say", &json!({"text": "a".repeat(MAX_LINE)})).is_err());
        assert!(ui_request("quit", &Value::Null).is_err());
    }

    #[test]
    fn request_round_trips_with_a_fake_pet_and_reports_absence() {
        let home = tempfile::tempdir().unwrap();
        assert!(request_at(home.path(), "ping", &Value::Null).is_err());
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let port = listener.local_addr().unwrap().port();
        std::fs::write(home.path().join("pet.json"), json!({"port": port, "token": "t"}).to_string()).unwrap();
        let server = std::thread::spawn(move || {
            let (mut stream, _) = listener.accept().unwrap();
            let mut line = String::new();
            BufReader::new(stream.try_clone().unwrap()).read_line(&mut line).unwrap();
            stream.write_all(b"{\"ok\":true,\"active\":\"a\"}\n").unwrap();
            line
        });
        let reply = request_at(home.path(), "skins", &Value::Null).unwrap();
        assert_eq!(reply["active"], "a");
        assert!(server.join().unwrap().contains("\"op\":\"skins\""));
    }
}
