// Translates the UI by matching the Vietnamese source strings. Chat messages,
// user content and code are never touched.
import core from "./locales/core.json";
import en from "./locales/en.json";

export const LANGUAGES = [
  ["vi", "Tiếng Việt"], ["en", "English"], ["ja", "日本語"], ["ko", "한국어"],
  ["zh", "中文"], ["fr", "Français"], ["es", "Español"], ["de", "Deutsch"],
] as const;
export type Language = (typeof LANGUAGES)[number][0];

export interface I18n {
  language: () => Language;
  setLanguage: (language: Language) => void;
}

const STORAGE_KEY = "jarvis.language";
const ATTRS = ["placeholder", "title", "aria-label"];
const PROTECTED = [
  "[data-no-i18n]", "code", "pre", "textarea", "script", "style",
  "#messages > :not(#welcome)", "#petchat-messages", "#session-list", "#chat-title", "#workspace-items",
  "#workspace-name-current", "#workspace-legend", "#memories", "#folders", "#skills",
  "#apps", ".about-release-item",
].join(",");
// Column order of core.json rows after the Vietnamese source.
const CORE_COLUMNS: Language[] = ["en", "ja", "ko", "zh", "fr", "es", "de"];

/** A string built by `t`, kept so it can be rebuilt in another language. */
interface Message { key: string; params: unknown[] }
type Source = string | Message;
interface Applied { source: Source; rendered: string }

const produced = new Map<string, Message>();
const MAX_PRODUCED = 3000;
const isLanguage = (value: string): value is Language => LANGUAGES.some(([code]) => code === value);
const normalize = (text: string) => text.replace(/\s+/g, " ").trim();

function initialLanguage(): Language {
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved && isLanguage(saved)) return saved;
  } catch { /* storage unavailable */ }
  const preferred = navigator.language.slice(0, 2).toLowerCase();
  return isLanguage(preferred) ? preferred : "vi";
}

function buildDictionary(language: Language): Map<string, string> {
  const dictionary = new Map<string, string>();
  if (language === "vi") return dictionary;
  for (const [source, value] of Object.entries(en as Record<string, string>)) {
    dictionary.set(normalize(source), value);
  }
  for (const [source, ...values] of core as string[][]) {
    dictionary.set(normalize(source), values[CORE_COLUMNS.indexOf(language)] || values[0]);
  }
  return dictionary;
}

let dictionary = buildDictionary(initialLanguage());

function lookup(source: string): string {
  const hit = dictionary.get(normalize(source));
  return hit ? source.replace(source.trim(), () => hit) : source;
}

function render(source: Source): string {
  if (typeof source === "string") return lookup(source);
  // A parameter may itself be an earlier translation, possibly in another language.
  const param = (index: string) => {
    const value = source.params[Number(index)];
    if (typeof value !== "string") return String(value);
    return produced.has(value) ? render(produced.get(value)!) : value;
  };
  return lookup(source.key).replace(/\{(\d+)\}/g, (_, index: string) => param(index));
}

/** Translates a Vietnamese source string; `{0}`, `{1}`… are replaced by `params`. */
export function t(key: string, params: unknown[] = []): string {
  const message = { key, params };
  const text = render(message);
  if (produced.size >= MAX_PRODUCED) produced.clear();
  produced.set(text, message);
  return text;
}

export function initI18n(): I18n {
  let language = initialLanguage();
  const texts = new WeakMap<Text, Applied>();
  const attributes = new WeakMap<Element, Map<string, Applied>>();

  const translate = (current: string, applied: Applied | undefined): Applied => {
    // Anything we did not write ourselves is a new source string.
    const source = applied && applied.rendered === current ? applied.source : produced.get(current) ?? current;
    return { source, rendered: render(source) };
  };

  const translateText = (node: Text) => {
    const parent = node.parentElement;
    if (!parent || !node.data.trim() || parent.closest(PROTECTED)) return;
    const next = translate(node.data, texts.get(node));
    texts.set(node, next);
    if (node.data !== next.rendered) node.data = next.rendered;
  };

  const translateAttribute = (element: Element, name: string) => {
    const value = element.getAttribute(name);
    // Attributes of a textarea are UI chrome even though its content is not.
    const guard = element.tagName === "TEXTAREA" ? element.parentElement : element;
    if (value === null || guard?.closest(PROTECTED)) return;
    const known = attributes.get(element) ?? new Map<string, Applied>();
    const next = translate(value, known.get(name));
    known.set(name, next);
    attributes.set(element, known);
    if (value !== next.rendered) element.setAttribute(name, next.rendered);
  };

  const walk = (root: Node) => {
    if (root instanceof Text) return translateText(root);
    if (!(root instanceof Element)) return;
    ATTRS.forEach((name) => translateAttribute(root, name));
    root.childNodes.forEach(walk);
  };

  const apply = () => {
    document.documentElement.lang = language;
    walk(document.body);
  };

  new MutationObserver((records) => {
    for (const record of records) {
      if (record.type === "characterData") translateText(record.target as Text);
      else if (record.type === "attributes") translateAttribute(record.target as Element, record.attributeName!);
      else record.addedNodes.forEach(walk);
    }
  }).observe(document.body, {
    subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ATTRS,
  });
  apply();

  const use = (next: Language) => {
    language = next;
    dictionary = buildDictionary(next);
    apply();
  };
  // The voice overlay is a second webview: follow the choice made in the main window.
  window.addEventListener("storage", (event) => {
    if (event.key === STORAGE_KEY && event.newValue && isLanguage(event.newValue)) use(event.newValue);
  });

  return {
    language: () => language,
    setLanguage: (next) => {
      try { localStorage.setItem(STORAGE_KEY, next); } catch { /* storage unavailable */ }
      use(next);
    },
  };
}
