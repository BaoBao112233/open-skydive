//! Sends only the tool groups a conversation needs, with `load_tools` as the fallback.
//! The selection is derived from the whole session, so it only ever grows (stable prompt cache).

use serde_json::{json, Value};
use std::collections::BTreeSet;

pub const LOAD_TOOL: &str = "load_tools";
/// At or below this many tools the meta tool would save too little to matter.
const MIN_TOOLS: usize = 9;

pub const PROMPT_HINT: &str = "\nChỉ một phần công cụ được nạp sẵn để tiết kiệm token. Nếu cần công cụ chưa thấy trong danh sách (tệp/mã nguồn, giao diện/chuột/bàn phím, hệ thống, MCP), hãy gọi `load_tools` trước; đừng trả lời là không làm được.";

pub fn group_of(name: &str) -> String {
    if let Some(rest) = name.strip_prefix("mcp__") {
        return format!("mcp:{}", rest.split("__").next().unwrap_or(rest));
    }
    match name {
        "list_dir" | "read_file" | "write_file" | "edit_file" | "search_files" | "run_command" => "files",
        "manage_windows" | "send_input" | "ui_inspect" | "ui_action" | "inspect_active_window"
        | "take_screenshot" | "game_capture" => "desktop",
        "get_hardware_status" | "diagnose_windows" | "manage_workspace" => "system",
        _ => "core",
    }
    .to_owned()
}

/// Space-delimited entries match whole words; CJK entries match anywhere.
fn keywords(group: &str) -> &'static [&'static str] {
    match group {
        "files" => &[
            "tệp", "file", "files", "thư mục", "folder", "mã nguồn", "code", "git", "repo", "build",
            "test", "npm", "cargo", "python", "powershell", "terminal", "lệnh", "command", "dự án",
            "project", "sửa lỗi", "bug", "readme", "script", "fichier", "archivo", "datei",
            "文件", "代码", "ファイル", "コード", "파일", "코드",
        ],
        "desktop" => &[
            "cửa sổ", "window", "windows", "chuột", "mouse", "click", "bấm", "nhấn", "gõ", "type",
            "phím", "nút", "button", "màn hình", "screen", "screenshot", "chụp", "quay", "record",
            "giao diện", "con trỏ", "cursor", "điền", "notepad", "fenêtre", "ventana", "fenster",
            "窗口", "鼠标", "屏幕", "ウィンドウ", "マウス", "画面", "마우스", "화면",
        ],
        "system" => &[
            "cpu", "ram", "gpu", "ổ đĩa", "disk", "phần cứng", "hardware", "chậm", "lag", "treo",
            "crash", "lỗi", "error", "nhiệt", "workspace", "cuộc trò chuyện", "hệ thống", "system",
        ],
        "mcp:jarvis-hub" => &[
            "chuột", "con trỏ", "mouse", "cursor", "cursors", "pet", "skin", "thú cưng", "macro",
            "鼠标", "マウス", "마우스",
        ],
        _ => &[],
    }
}

fn normalize(text: &str) -> String {
    let words: String = text
        .to_lowercase()
        .chars()
        .map(|c| if c.is_alphanumeric() { c } else { ' ' })
        .collect();
    format!(" {} ", words.split_whitespace().collect::<Vec<_>>().join(" "))
}

fn mentions(text: &str, group: &str) -> bool {
    let by_name = group
        .strip_prefix("mcp:")
        .is_some_and(|id| text.contains(&normalize(id)));
    by_name
        || keywords(group).iter().any(|k| {
            if k.chars().any(|c| c >= '\u{2E80}') {
                text.contains(k)
            } else {
                text.contains(&format!(" {k} "))
            }
        })
}

fn tool_name(schema: &Value) -> &str {
    schema["function"]["name"].as_str().unwrap_or_default()
}

/// Groups a tool call unlocks: the loaded group, or the group of the called tool.
pub fn groups_for_call(name: &str, args: &str) -> Vec<String> {
    if name != LOAD_TOOL {
        return vec![group_of(name)];
    }
    let args: Value = serde_json::from_str(args).unwrap_or_default();
    args["groups"]
        .as_array()
        .map(|list| list.iter().filter_map(Value::as_str).map(str::to_owned).collect())
        .unwrap_or_default()
}

/// Groups needed by everything said or done so far in this session.
pub fn session_groups(all: &[Value], history: &[Value], prompt: &str) -> BTreeSet<String> {
    let available: BTreeSet<String> = all.iter().map(|s| group_of(tool_name(s))).collect();
    let mut texts = vec![normalize(prompt)];
    let mut groups = BTreeSet::from(["core".to_owned()]);
    for message in history {
        if message["role"] == "user" {
            texts.push(normalize(message["content"].as_str().unwrap_or_default()));
        }
        for call in message["tool_calls"].as_array().into_iter().flatten() {
            let function = &call["function"];
            groups.extend(groups_for_call(
                function["name"].as_str().unwrap_or_default(),
                function["arguments"].as_str().unwrap_or_default(),
            ));
        }
    }
    for group in &available {
        if texts.iter().any(|t| mentions(t, group)) {
            groups.insert(group.clone());
        }
    }
    groups
}

fn load_schema(all: &[Value]) -> Value {
    let groups: BTreeSet<String> = all.iter().map(|s| group_of(tool_name(s))).filter(|g| g != "core").collect();
    let listing: Vec<String> = groups
        .iter()
        .map(|group| {
            let names: Vec<&str> = all
                .iter()
                .map(tool_name)
                .filter(|n| group_of(n) == *group)
                .map(|n| n.rsplit("__").next().unwrap_or(n))
                .collect();
            format!("{group} ({})", names.join(", "))
        })
        .collect();
    json!({"type": "function", "function": {
        "name": LOAD_TOOL,
        "description": format!("Nạp thêm nhóm công cụ trước khi dùng. Nhóm: {}.", listing.join("; ")),
        "parameters": {"type": "object", "properties": {
            "groups": {"type": "array", "items": {"type": "string", "enum": groups}}
        }, "required": ["groups"], "additionalProperties": false}
    }})
}

/// Removes the hint from the system message when every tool is sent.
pub fn drop_hint(messages: &mut [Value]) {
    let Some(system) = messages.first_mut() else {
        return;
    };
    if let Some(text) = system["content"].as_str() {
        system["content"] = text.replace(PROMPT_HINT, "").into();
    }
}

/// Core first, then loaded groups in full-list order, then the meta tool.
pub fn select(all: &[Value], groups: &BTreeSet<String>) -> Vec<Value> {
    if all.len() < MIN_TOOLS {
        return all.to_vec();
    }
    let mut chosen: Vec<Value> = all
        .iter()
        .filter(|s| groups.contains(&group_of(tool_name(s))))
        .cloned()
        .collect();
    chosen.push(load_schema(all));
    chosen
}

/// Result returned to the model for a `load_tools` call.
pub fn load_result(all: &[Value], args: &str) -> Value {
    let wanted = groups_for_call(LOAD_TOOL, args);
    let loaded: Vec<&str> = all.iter().map(tool_name).filter(|n| wanted.contains(&group_of(n))).collect();
    if loaded.is_empty() {
        json!({"error": "Không có nhóm công cụ nào khớp."})
    } else {
        json!({"loaded": loaded})
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_hint_is_removed_from_the_system_message() {
        let mut messages = [json!({"role": "system", "content": format!("a{PROMPT_HINT}b")})];
        drop_hint(&mut messages);
        assert_eq!(messages[0]["content"], "ab");
    }
}
