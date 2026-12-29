// Settings sections added by the merge: language, hub providers, pet and update source.
import { invoke } from "@tauri-apps/api/core";
import { LANGUAGES, t, type I18n, type Language } from "./i18n";

interface HubProvider { id: string; label: string; kind: string; ready: boolean; hint: string }
export interface UpdateInfo { configured: boolean; repo_url: string }
interface Skin { id: string; name: string }

export interface IntegrationHooks {
  i18n: I18n;
  openExternal: (url: string) => void;
  isLocalOnly: () => boolean;
  applyHubModel: (model: string, allowCloud: boolean) => Promise<void>;
  restoreConnection: () => Promise<void>;
}

const UPSTREAM_URL = "https://github.com/ducanh040102/Jarvis-AI";
const PLAN_MODEL_HINTS: Record<string, string> = { "claudecode:": "sonnet" };
const RANGE_FIELDS = ["height", "hue", "saturation", "opacity"] as const;

const byId = <T extends HTMLElement = HTMLElement>(id: string) => document.getElementById(id) as T;
const all = (selector: string) => Array.from(document.querySelectorAll<HTMLElement>(selector));
const say = (nodes: HTMLElement[], text: string) => nodes.forEach((node) => { node.textContent = text; });

function element<K extends keyof HTMLElementTagNameMap>(tag: K, text = "", className = "") {
  const node = document.createElement(tag);
  node.textContent = text;
  node.className = className;
  return node;
}

function providerRow(provider: HubProvider, hooks: IntegrationHooks): HTMLLIElement {
  const row = element("li");
  const info = element("div");
  const state = element("span", provider.ready ? t("Sẵn sàng") : t("Chưa sẵn sàng"), "mem-badge");
  info.append(element("strong", provider.label), " ", state, element("p", provider.hint, "hint"));
  const model = element("input");
  model.placeholder = PLAN_MODEL_HINTS[provider.id] ?? "";
  model.setAttribute("aria-label", t("Tên model"));
  model.hidden = provider.kind === "plan" && !PLAN_MODEL_HINTS[provider.id];
  const use = element("button", t("Dùng"), "secondary");
  use.type = "button";
  use.disabled = !provider.ready;
  use.onclick = () => void useProvider(provider, model.value.trim(), hooks);
  row.append(info, model, use);
  return row;
}

async function useProvider(provider: HubProvider, model: string, hooks: IntegrationHooks) {
  const status = all(".hub-status");
  if (provider.kind !== "plan" && !model) return say(status, t("Hãy nhập tên model trước."));
  const prefix = provider.id.endsWith(":") ? provider.id : `${provider.id}:`;
  const leavingLocal = hooks.isLocalOnly();
  if (leavingLocal && !(await confirmLeaveLocal())) return;
  try {
    await hooks.applyHubModel(prefix + model, leavingLocal);
    say(status, t("Đã lưu kết nối qua hub."));
  } catch (error) {
    say(status, String(error));
  }
}

/** Turning off local-only sends chats to a cloud provider, so it needs an explicit yes. */
function confirmLeaveLocal(): Promise<boolean> {
  const dialog = byId<HTMLDialogElement>("hub-confirm-dialog");
  dialog.returnValue = "";
  dialog.showModal();
  return new Promise((resolve) => {
    dialog.addEventListener("close", () => resolve(dialog.returnValue === "ok"), { once: true });
  });
}

function initRestore(hooks: IntegrationHooks) {
  byId("hub-restore").onclick = () => {
    const status = all(".hub-status");
    void hooks.restoreConnection().then(
      () => say(status, t("Đã khôi phục kết nối trước đó.")),
      (error) => say(status, String(error)),
    );
  };
}

async function loadProviders(hooks: IntegrationHooks) {
  const status = all(".hub-status");
  say(status, t("Đang tải danh sách…"));
  try {
    const providers = await invoke<HubProvider[]>("hub_providers");
    all(".hub-provider-list").forEach((list) => {
      list.replaceChildren(...providers.map((provider) => providerRow(provider, hooks)));
    });
    say(status, "");
  } catch (error) {
    say(status, String(error));
  }
}

const petStatus = (text: string) => say([byId("pet-status")], text);

async function petRequest<T>(op: string, params: object = {}): Promise<T> {
  return invoke<T>("pet_request", { op, params });
}

async function loadPet() {
  try {
    const { skins, active } = await petRequest<{ skins: Skin[]; active: string }>("skins");
    const select = byId<HTMLSelectElement>("pet-skin");
    select.replaceChildren(...skins.map((skin) => new Option(skin.name, skin.id, false, skin.id === active)));
    const look = await petRequest<Record<string, string | number>>("appearance");
    for (const key of [...RANGE_FIELDS, "name"] as const) {
      if (look[key] !== undefined) byId<HTMLInputElement>(`pet-${key}`).value = String(look[key]);
    }
    petStatus(t("Pet đang chạy."));
  } catch (error) {
    petStatus(String(error));
  }
}

async function petAction(work: () => Promise<unknown>, done: string) {
  try {
    await work();
    petStatus(done);
  } catch (error) {
    petStatus(String(error));
  }
}

async function startPet(language: Language) {
  const button = byId<HTMLButtonElement>("pet-start");
  button.disabled = true;
  petStatus(t("Đang khởi động pet…"));
  try {
    // Resolves once the pet answers on its control channel.
    await invoke("pet_start");
    await petRequest("language", { value: language }).catch(() => {});
    await loadPet();
  } catch (error) {
    petStatus(String(error));
  } finally {
    button.disabled = false;
  }
}

function initPet(hooks: IntegrationHooks) {
  byId("pet-start").onclick = () => void startPet(hooks.i18n.language());
  byId("pet-stop").onclick = () => void petAction(() => invoke("pet_stop"), t("Đã tắt pet."));
  const skin = byId<HTMLSelectElement>("pet-skin");
  skin.onchange = () => void petAction(() => petRequest("set_skin", { id: skin.value }), t("Đã đổi skin."));
  for (const key of [...RANGE_FIELDS, "name"] as const) {
    const field = byId<HTMLInputElement>(`pet-${key}`);
    field.onchange = () => {
      const value = key === "name" ? field.value.trim() : Number(field.value);
      void petAction(() => petRequest("appearance", { [key]: value }), t("Đã cập nhật giao diện pet."));
    };
  }
}

function initLanguage(hooks: IntegrationHooks) {
  const select = byId<HTMLSelectElement>("ui-language");
  select.replaceChildren(...LANGUAGES.map(([code, name]) => new Option(name, code)));
  select.value = hooks.i18n.language();
  select.onchange = () => {
    hooks.i18n.setLanguage(select.value as Language);
    void petRequest("language", { value: select.value }).catch(() => {});
  };
}

async function initUpdateSource(hooks: IntegrationHooks): Promise<UpdateInfo> {
  byId("about-upstream-btn").onclick = () => hooks.openExternal(UPSTREAM_URL);
  const info = await invoke<UpdateInfo>("get_update_info").catch(() => ({ configured: false, repo_url: "" }));
  byId("about-website-btn").onclick = () => hooks.openExternal(info.repo_url);
  byId("about-releases-btn").onclick = () => hooks.openExternal(`${info.repo_url}/releases`);
  byId("about-star-btn").onclick = () => hooks.openExternal(info.repo_url);
  if (!info.configured) {
    const ids = [
      "about-website-btn", "about-releases-btn", "about-recent-btn", "about-star-banner",
      "about-primary-btn", "check-update-btn", "update-url", "about-auto-update", "auto-check-updates",
    ];
    ids.forEach((id) => { (byId(id).closest("label") ?? byId(id)).hidden = true; });
    all('label[for="update-url"], .about-toggle-row').forEach((node) => { node.hidden = true; });
    byId("update-unconfigured").hidden = false;
    byId("about-status").textContent = t("Chưa cấu hình cập nhật cho bản dựng này, nên Jarvis không kiểm tra bản mới.");
  }
  return info;
}

export function initIntegrations(hooks: IntegrationHooks): { ready: Promise<UpdateInfo> } {
  initLanguage(hooks);
  initPet(hooks);
  initRestore(hooks);
  all(".hub-refresh").forEach((button) => { button.onclick = () => void loadProviders(hooks); });
  // Listing providers may start the hub, so wait until settings or onboarding is shown.
  let loaded = false;
  const loadOnce = () => {
    if (loaded || (byId("settings").hidden && !byId<HTMLDialogElement>("onboarding-dialog").open)) return;
    loaded = true;
    void loadProviders(hooks);
    void loadPet();
  };
  const observer = new MutationObserver(loadOnce);
  observer.observe(byId("settings"), { attributeFilter: ["hidden"] });
  observer.observe(byId("onboarding-dialog"), { attributeFilter: ["open"] });
  return { ready: initUpdateSource(hooks) };
}
