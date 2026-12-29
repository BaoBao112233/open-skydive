//! The cloud connection in use, and the one kept aside while the hub is in use.

use crate::{hub, workspaces::Workspaces, Outcome, Profile, Settings};
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;

/// Everything `use_hub_provider` replaces. `key` stays DPAPI-encrypted.
#[derive(Clone, Default, Serialize, Deserialize)]
#[serde(default)]
pub struct Connection {
    pub base_url: String,
    pub key: Vec<u8>,
    pub model: String,
    pub local_only: bool,
    pub workspace_models: BTreeMap<u32, String>,
}

pub fn is_hub_url(profile: &Profile, url: &str) -> bool {
    !url.is_empty()
        && (url == profile.hub_base || hub::read_info().is_some_and(|i| hub::same_origin(url, &i.url)))
}

pub fn on_hub(profile: &Profile) -> bool {
    is_hub_url(profile, &profile.settings.base_url)
}

/// The URL and key that cloud speech uses when it has none of its own.
/// The hub has no audio routes, so on the hub this is the previous cloud connection.
pub fn speech_main(profile: &Profile) -> (String, Vec<u8>) {
    if !on_hub(profile) {
        return (profile.settings.base_url.clone(), profile.key.clone());
    }
    match &profile.previous {
        Some(p) if !p.base_url.is_empty() && !p.key.is_empty() && !is_hub_url(profile, &p.base_url) => {
            (p.base_url.clone(), p.key.clone())
        }
        _ => (String::new(), Vec::new()),
    }
}

fn workspace_models(workspaces: &mut Workspaces, settings: &Settings) -> Outcome<BTreeMap<u32, String>> {
    let ids: Vec<u32> = workspaces.entries().iter().map(|w| w.id).collect();
    ids.into_iter()
        .map(|id| Ok((id, workspaces.config(id, settings)?.model)))
        .collect()
}

/// Keeps the live connection aside. A hub connection or an empty one never replaces a saved one.
fn remember(profile: &mut Profile, workspaces: &mut Workspaces) -> Outcome<()> {
    let empty = profile.key.is_empty() && profile.settings.base_url.is_empty();
    if on_hub(profile) || (empty && profile.previous.is_some()) {
        return Ok(());
    }
    profile.previous = Some(Connection {
        base_url: profile.settings.base_url.clone(),
        key: profile.key.clone(),
        model: profile.settings.model.clone(),
        local_only: profile.settings.local_only,
        workspace_models: workspace_models(workspaces, &profile.settings)?,
    });
    Ok(())
}

fn set_model(workspaces: &mut Workspaces, settings: &Settings, id: u32, model: &str) -> Outcome<()> {
    workspaces.update_config(id, settings, |c| {
        c.model = model.to_owned();
        Ok(())
    })?;
    Ok(())
}

/// The active workspace takes the model; others only if theirs cannot exist on the hub.
pub fn switch_to_hub(
    profile: &mut Profile,
    workspaces: &mut Workspaces,
    base: &str,
    token: Vec<u8>,
    model: &str,
) -> Outcome<()> {
    remember(profile, workspaces)?;
    profile.settings.base_url = base.to_owned();
    profile.settings.model = model.to_owned();
    profile.settings.local_only = false;
    profile.hub_base = base.to_owned();
    profile.key = token;
    let active = workspaces.active();
    for (id, current) in workspace_models(workspaces, &profile.settings)? {
        if id == active || !current.contains(':') {
            set_model(workspaces, &profile.settings, id, model)?;
        }
    }
    Ok(())
}

pub fn restore(profile: &mut Profile, workspaces: &mut Workspaces) -> Outcome<()> {
    let previous = profile.previous.clone().ok_or("Không có kết nối trước đó để khôi phục.")?;
    profile.settings.base_url = previous.base_url;
    profile.settings.model = previous.model.clone();
    profile.settings.local_only = previous.local_only;
    profile.key = previous.key;
    for id in workspace_models(workspaces, &profile.settings)?.into_keys() {
        let model = previous.workspace_models.get(&id).unwrap_or(&previous.model);
        set_model(workspaces, &profile.settings, id, model)?;
    }
    profile.previous = None;
    profile.hub_base = String::new();
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    const HUB: &str = "http://127.0.0.1:8799/v1";

    #[test]
    fn hub_switch_keeps_the_old_connection_and_restores_it() {
        let root = tempfile::tempdir().unwrap();
        let mut workspaces = Workspaces::load(root.path()).unwrap();
        let mut profile = Profile::default();
        profile.settings.base_url = "https://api.example.com/v1".into();
        profile.settings.model = "gpt".into();
        profile.settings.local_only = true;
        profile.key = vec![1, 2, 3];
        let id = workspaces.active();
        set_model(&mut workspaces, &profile.settings, id, "my-model").unwrap();

        switch_to_hub(&mut profile, &mut workspaces, HUB, vec![9], "chatgpt:").unwrap();
        switch_to_hub(&mut profile, &mut workspaces, HUB, vec![8], "claudecode:").unwrap();
        assert_eq!(speech_main(&profile), ("https://api.example.com/v1".into(), vec![1, 2, 3]));
        assert_eq!(workspaces.config(id, &profile.settings).unwrap().model, "claudecode:");

        restore(&mut profile, &mut workspaces).unwrap();
        assert_eq!(profile.settings.base_url, "https://api.example.com/v1");
        assert_eq!((profile.key.clone(), profile.settings.local_only), (vec![1, 2, 3], true));
        assert_eq!(workspaces.config(id, &profile.settings).unwrap().model, "my-model");
        assert!(restore(&mut profile, &mut workspaces).is_err());
    }

    #[test]
    fn speech_has_no_connection_on_the_hub_without_a_previous_cloud() {
        let mut profile = Profile { hub_base: HUB.into(), key: vec![9], ..Profile::default() };
        profile.settings.base_url = HUB.into();
        assert_eq!(speech_main(&profile), (String::new(), Vec::new()));
    }
}
