// Dependency-free extraction of the translatable strings in index.html.
import { readFileSync } from "node:fs";

const SKIP = new Set(["script", "style", "code", "pre", "textarea"]);
const VOID = new Set(["area", "br", "hr", "img", "input", "link", "meta", "source", "col", "wbr"]);
const ATTRS = ["placeholder", "title", "aria-label"];
const ENTITIES = { amp: "&", lt: "<", gt: ">", quot: '"', apos: "'", nbsp: "\u00a0", hellip: "…", mdash: "—", ndash: "–", times: "×", larr: "←", rarr: "→", middot: "·" };

const decode = (s) => s.replace(/&(#x?[0-9a-f]+|\w+);/gi, (m, e) => {
  if (e[0] === "#") return String.fromCodePoint(Number(e[1].toLowerCase() === "x" ? `0${e.slice(1)}` : e.slice(1)));
  return ENTITIES[e] ?? m;
});

export const normalize = (s) => s.replace(/\s+/g, " ").trim();

export function extractStrings(path) {
  const html = readFileSync(path, "utf8").replace(/<!--[\s\S]*?-->|<!doctype[^>]*>/gi, "");
  const out = new Set();
  const stack = [];
  const add = (raw) => {
    const text = normalize(decode(raw));
    if (/\p{L}{2,}/u.test(text)) out.add(text);
  };
  const tokens = html.match(/<\/?[a-z][^\s/>]*(?:\s+[^\s=/>]+(?:\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+))?)*\s*\/?>|[^<]+|</gi) ?? [];
  for (const token of tokens) {
    const tag = /^<(\/?)([a-z][^\s/>]*)/i.exec(token);
    const skipped = stack.some((e) => e.skip);
    if (!tag) {
      if (!skipped) add(token);
      continue;
    }
    const name = tag[2].toLowerCase();
    if (tag[1]) {
      const at = stack.map((e) => e.name).lastIndexOf(name);
      if (at >= 0) stack.length = at;
      continue;
    }
    const noI18n = /\sdata-no-i18n\b/.test(token);
    if (!skipped && !noI18n) {
      for (const attr of ATTRS) {
        const found = new RegExp(`\\s${attr}\\s*=\\s*(?:"([^"]*)"|'([^']*)')`, "i").exec(token);
        if (found) add(found[1] ?? found[2]);
      }
    }
    if (!VOID.has(name) && !token.endsWith("/>")) stack.push({ name, skip: SKIP.has(name) || noI18n });
  }
  return [...out];
}
