//! Small chat box opened by clicking the pet. The pet starts this program with
//! `--pet-chat x,y,w,h [--listen]`; the single-instance plugin hands that to the running copy.

use crate::chat::Outcome;
use serde_json::json;
use std::path::Path;
use tauri::{AppHandle, Emitter, Manager, PhysicalPosition, WebviewUrl, WebviewWindowBuilder};

pub const LABEL: &str = "petchat";
const GAP: i32 = 10;

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Area {
    pub x: i32,
    pub y: i32,
    pub w: i32,
    pub h: i32,
}

#[derive(Debug, PartialEq)]
pub struct Request {
    pub pet: Area,
    pub listen: bool,
}

/// `None` when the program was started normally or the box is malformed.
pub fn parse_args(args: &[String]) -> Option<Request> {
    let at = args.iter().position(|a| a == "--pet-chat")?;
    let values: Vec<i32> = args.get(at + 1)?.split(',').map(|v| v.trim().parse().ok()).collect::<Option<_>>()?;
    let [x, y, w, h] = values[..] else { return None };
    let sane = |v: i32| (-100_000..=100_000).contains(&v);
    (sane(x) && sane(y) && (1..=4000).contains(&w) && (1..=4000).contains(&h)).then(|| Request {
        pet: Area { x, y, w, h },
        listen: args.iter().any(|a| a == "--listen"),
    })
}

/// Above the pet when there is room, else below, always inside the work area.
pub fn place(pet: Area, width: i32, height: i32, work: Area) -> (i32, i32) {
    let above = pet.y - height - GAP;
    let below = pet.y + pet.h + GAP;
    let y = if above >= work.y {
        above
    } else if below + height <= work.y + work.h {
        below
    } else {
        above
    };
    let fit = |v: i32, start: i32, room: i32, size: i32| v.min(start + room - size).max(start);
    (
        fit(pet.x + pet.w / 2 - width / 2, work.x, work.w, width),
        fit(y, work.y, work.h, height),
    )
}

pub fn create(app: &AppHandle) -> tauri::Result<()> {
    WebviewWindowBuilder::new(app, LABEL, WebviewUrl::App("index.html?petchat=1".into()))
        .title("Jarvis Chat")
        .inner_size(380.0, 460.0)
        .resizable(false)
        .maximizable(false)
        .minimizable(false)
        .decorations(false)
        .always_on_top(true)
        .skip_taskbar(true)
        .visible(false)
        .build()?;
    Ok(())
}

pub fn hide(app: &AppHandle) {
    if let Some(win) = app.get_webview_window(LABEL) {
        let _ = win.hide();
    }
}

/// Returns false when the click closed the box instead.
pub fn open(app: &AppHandle, request: &Request) -> bool {
    let Some(win) = app.get_webview_window(LABEL) else { return false };
    if win.is_visible().unwrap_or(false) && !request.listen {
        let _ = win.hide();
        return false;
    }
    let pet = request.pet;
    let centre = (f64::from(pet.x + pet.w / 2), f64::from(pet.y + pet.h / 2));
    let monitor = win
        .monitor_from_point(centre.0, centre.1)
        .ok()
        .flatten()
        .or_else(|| win.primary_monitor().ok().flatten());
    if let Some(monitor) = monitor {
        let area = monitor.work_area();
        let work = Area {
            x: area.position.x,
            y: area.position.y,
            w: area.size.width as i32,
            h: area.size.height as i32,
        };
        // Moving to a screen with another scale resizes the window, so place it twice.
        for _ in 0..2 {
            if let Ok(size) = win.outer_size() {
                let (x, y) = place(pet, size.width as i32, size.height as i32, work);
                let _ = win.set_position(PhysicalPosition::new(x, y));
            }
        }
    }
    let _ = win.show();
    let _ = win.set_focus();
    let _ = app.emit_to(LABEL, "pet-chat-open", json!({ "listen": request.listen }));
    true
}

/// Tells the pet which program to start when it is clicked.
pub fn announce(home: &Path) -> Outcome<()> {
    let exe = std::env::current_exe().map_err(|e| e.to_string())?;
    std::fs::create_dir_all(home).map_err(|e| e.to_string())?;
    let tmp = home.join("app.tmp");
    std::fs::write(&tmp, json!({ "exe": exe }).to_string()).map_err(|e| e.to_string())?;
    std::fs::rename(tmp, home.join("app.json")).map_err(|e| e.to_string())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn args(list: &[&str]) -> Vec<String> {
        list.iter().map(|s| (*s).to_owned()).collect()
    }

    #[test]
    fn reads_only_well_formed_requests() {
        let pet = Area { x: -10, y: 20, w: 30, h: 40 };
        assert_eq!(parse_args(&args(&["j.exe", "--pet-chat", "-10,20,30,40"])), Some(Request { pet, listen: false }));
        assert!(parse_args(&args(&["j.exe", "--pet-chat", "-10,20,30,40", "--listen"])).unwrap().listen);
        for bad in ["", "1,2,3", "1,2,3,4,5", "a,2,3,4", "1,2,0,4", "1,2,3,99999", "9999999,2,3,4"] {
            assert_eq!(parse_args(&args(&["j.exe", "--pet-chat", bad])), None, "{bad}");
        }
        assert_eq!(parse_args(&args(&["j.exe", "--pet-chat"])), None);
        assert_eq!(parse_args(&args(&["j.exe"])), None);
    }

    #[test]
    fn stays_on_screen_wherever_the_pet_is() {
        for work in [Area { x: 0, y: 0, w: 1920, h: 1040 }, Area { x: -1280, y: -200, w: 1280, h: 984 }] {
            for x in (work.x - 200..work.x + work.w + 200).step_by(37) {
                for y in (work.y - 200..work.y + work.h + 200).step_by(41) {
                    let (px, py) = place(Area { x, y, w: 112, h: 112 }, 380, 460, work);
                    assert!(px >= work.x && px + 380 <= work.x + work.w);
                    assert!(py >= work.y && py + 460 <= work.y + work.h);
                }
            }
        }
        let work = Area { x: 0, y: 0, w: 1920, h: 1040 };
        assert_eq!(place(Area { x: 900, y: 928, w: 112, h: 112 }, 380, 460, work), (766, 458));
    }

    #[test]
    fn announces_a_program_path() {
        let home = tempfile::tempdir().unwrap();
        announce(&home.path().join("new")).unwrap();
        let raw = std::fs::read_to_string(home.path().join("new/app.json")).unwrap();
        let info: serde_json::Value = serde_json::from_str(&raw).unwrap();
        assert!(Path::new(info["exe"].as_str().unwrap()).is_file());
    }
}
