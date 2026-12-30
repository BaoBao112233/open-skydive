// Khung chat nhỏ mở cạnh pet. Dùng chung cuộc trò chuyện đang mở với cửa sổ chính.
import { invoke } from "@tauri-apps/api/core";
import { listen } from "@tauri-apps/api/event";
import { t } from "./i18n";
import { renderMarkdown } from "./markdown";

interface Message { role: string; content: string }
interface Sessions { active: number; sessions: { id: number; title: string }[]; messages: Message[] }
interface TurnEvent { phase: string; workspace: number; session: number; prompt?: string; value?: string; error?: boolean }
interface VoiceEvent { phase: string; detail: string }

const RECENT = 12; // khung nhỏ chỉ cần vài tin gần nhất
const byId = <T extends HTMLElement = HTMLElement>(id: string) => document.getElementById(id) as T;

export async function bootPetChat() {
  document.body.classList.add("petchat-mode");
  byId("app-shell").hidden = true;
  byId("petchat").hidden = false;
  const list = byId("petchat-messages");
  const field = byId<HTMLTextAreaElement>("petchat-input");
  const send = byId<HTMLButtonElement>("petchat-send");
  const mic = byId<HTMLButtonElement>("petchat-mic");
  const status = byId("petchat-status");
  let workspace = 0;
  let session = 0;
  let running = false;
  let voice = "idle";
  let stream: { body: HTMLElement; text: string } | undefined;

  const say = (text: string) => { status.textContent = text; };
  const scroll = () => { list.scrollTop = list.scrollHeight; };

  function busy() {
    const active = running || voice === "speaking";
    send.disabled = !active && !field.value.trim();
    send.classList.toggle("stop", active);
    send.title = active ? t("Dừng") : t("Gửi");
    send.setAttribute("aria-label", send.title);
    send.firstElementChild!.textContent = active ? "\uE71A" : "\uE724";
    mic.disabled = running || voice === "transcribing";
    mic.classList.toggle("recording", voice === "listening");
  }

  function bubble(role: string, text: string): HTMLElement {
    const node = document.createElement("div");
    node.className = `petchat-msg ${role === "user" ? "user" : "assistant"}`;
    if (role === "user") node.textContent = text;
    else node.append(renderMarkdown(text));
    list.append(node);
    return node;
  }

  async function refresh() {
    try {
      const view = await invoke<{ workspace: number; view: Sessions }>("pet_chat_view");
      // Keep the turn's identity until its final event arrives.
      if (running) return;
      workspace = view.workspace;
      session = view.view.active;
      list.replaceChildren();
      const shown = view.view.messages.filter((m) => (m.role === "user" || m.role === "assistant") && m.content).slice(-RECENT);
      shown.forEach((m) => bubble(m.role, m.content));
      byId("petchat-empty").hidden = shown.length > 0;
      scroll();
    } catch (error) {
      say(String(error));
    }
  }

  async function submit() {
    if (running) {
      await invoke("stop_voice");
      return;
    }
    if (voice === "speaking") await invoke("stop_voice"); // gửi câu mới thì ngắt câu đang đọc
    const text = field.value.trim();
    if (!text) return;
    field.value = "";
    say("");
    running = true;
    busy();
    try {
      await invoke("pet_chat_ask", { text });
    } catch (error) {
      if (!field.value) field.value = text; // không làm mất câu vừa gõ
      say(String(error));
    } finally {
      running = false;
      stream = undefined;
      await refresh();
      busy();
    }
  }

  field.oninput = busy;
  field.onkeydown = (event) => {
    // isComposing: Enter đang chốt chữ của bộ gõ, chưa phải gửi.
    if (event.key !== "Enter" || event.shiftKey || event.isComposing) return;
    event.preventDefault();
    if (!running) void submit();
  };
  byId<HTMLFormElement>("petchat-form").onsubmit = (event) => { event.preventDefault(); void submit(); };
  mic.onclick = () => void invoke("pet_chat_listen").catch((error) => say(String(error)));
  byId("petchat-close").onclick = () => void invoke("pet_chat_close");
  byId("petchat-expand").onclick = () => void invoke("pet_chat_expand");
  byId("petchat-new").onclick = async () => {
    if (running) return;
    try {
      await invoke("pet_chat_new");
      say("");
    } catch (error) {
      say(String(error));
    }
    await refresh();
    field.focus();
  };
  window.addEventListener("keydown", (event) => { if (event.key === "Escape") void invoke("pet_chat_close"); });

  await listen<TurnEvent>("background-turn", ({ payload }) => {
    if (payload.phase === "started") {
      // Other workspaces and sessions also broadcast on this channel.
      if (payload.workspace !== workspace || payload.session !== session || stream) return;
      running = true;
      byId("petchat-empty").hidden = true;
      bubble("user", payload.prompt ?? "");
      stream = { body: bubble("assistant", ""), text: "" };
      stream.body.classList.add("waiting");
      say(t("Đang suy nghĩ…"));
      scroll();
    } else if (payload.workspace !== workspace || payload.session !== session) {
      return;
    } else if (payload.phase === "text" && stream) {
      stream.text += payload.value ?? "";
      stream.body.classList.toggle("waiting", !stream.text.trim());
      stream.body.replaceChildren(renderMarkdown(stream.text));
      scroll();
    } else if (payload.phase === "tool" || payload.phase === "tool_step") {
      say(t("Đang thao tác trên máy…"));
    } else if (payload.phase === "finished") {
      running = false;
      stream = undefined;
      say(payload.error ? payload.value ?? "" : "");
      void refresh();
    }
    busy();
  });
  await listen<VoiceEvent>("voice-state", ({ payload }) => {
    voice = payload.phase;
    if (!running || payload.phase === "error") say(payload.detail);
    busy();
  });
  await listen("pet-chat-open", () => { void refresh(); field.focus(); });
  busy();
  await refresh();
  field.focus();
}
