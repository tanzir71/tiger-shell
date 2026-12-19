use std::collections::BTreeMap;
use std::fs;
use std::os::unix::fs::{DirBuilderExt, MetadataExt};
use std::path::Path;
use tauri::Manager;

use crate::spaces::NativeSpaces;

pub(crate) fn first_folder(spaces: &NativeSpaces, data: &Path, home: &Path) {
    if data.join("desktop-spaces.json").exists() || data.join("desktop-session.json").exists() {
        return;
    }
    let folder = home.join("Notes");
    let created = fs::DirBuilder::new().mode(0o700).create(&folder).is_ok();
    let (Ok(owner), Ok(meta)) = (fs::metadata(home), fs::symlink_metadata(&folder)) else {
        return;
    };
    if !meta.is_dir() || meta.uid() != owner.uid() || meta.mode() & 0o022 != 0 {
        return;
    }
    if created {
        // create_workspace_file never replaces an existing sheet.
        let _ = slate_core::create_workspace_file(&folder, "Welcome.md", include_bytes!("Welcome.md"));
    }
    if let Ok(record) = spaces.register(&folder) {
        let _ = spaces.remember(&record.id);
    }
}

#[tauri::command]
pub fn desk_palette(app: tauri::AppHandle) -> BTreeMap<String, String> {
    let saved = app.path().config_dir().ok()
        .map(|p| p.join("tigershell/slate.css"))
        .filter(|p| fs::symlink_metadata(p).is_ok_and(|m| m.is_file() && m.len() <= 16384))
        .and_then(|p| fs::read_to_string(p).ok());
    // Only colour values cross the bridge. Never inject CSS from disk.
    include_str!("monsoon.css").lines().chain(saved.as_deref().unwrap_or("").lines())
        .filter_map(|line| {
            let (name, raw) = line.trim().strip_prefix("--")?.strip_suffix(';')?.split_once(':')?;
            let value = raw.trim().strip_prefix('#')?;
            if value.len() != 6 || !value.bytes().all(|b| b.is_ascii_hexdigit()) {
                return None;
            }
            Some((name.to_owned(), format!("#{value}")))
        })
        .collect()
}
