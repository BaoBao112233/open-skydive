// Fails when a static index.html string has no translation.
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { extractStrings } from "./i18n-extract.mjs";
import { collect } from "./i18n-source.mjs";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const load = (name) => JSON.parse(readFileSync(join(root, "src/locales", name), "utf8"));
const core = load("core.json");
const en = load("en.json");
const strings = extractStrings(join(root, "index.html"));
const coreSources = new Set(core.map((row) => row[0]));
const vietnamese = /[ăâđêôơưàáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵ]/i;
const problems = [];

for (const source of strings) {
  if (!coreSources.has(source) && !(source in en)) problems.push(`no en entry: ${source}`);
  else if (!coreSources.has(source) && en[source] === source && vietnamese.test(source)) {
    problems.push(`untranslated Vietnamese: ${source}`);
  }
}
for (const row of core) {
  if (row.length !== 8 || row.some((cell) => !cell)) problems.push(`incomplete core row: ${row[0]}`);
}
// Navigation, settings tabs/headings, onboarding and the merged sections need all languages.
const html = readFileSync(join(root, "index.html"), "utf8");
const required = [...html.matchAll(/<(?:legend|h2)[^>]*>([^<]{2,})</g), ...html.matchAll(/role="tab"[^>]*>([^<]{2,})</g)]
  .map((match) => match[1].replaceAll("&amp;", "&").trim())
  .filter((text) => vietnamese.test(text));
for (const text of required) if (!coreSources.has(text)) problems.push(`no core row for heading: ${text}`);

// Strings built in TypeScript must go through t() and have at least an English entry.
const DATA = new Set(["bạn", "Kiểm tra mức sử dụng CPU, RAM, GPU và dung lượng ổ đĩa hiện tại.", "Hải Đăng", "Thiện Minh"]);
const PROPER_NAMES = /Hải Đăng|Thiện Minh|Trúc Ly|Mai Anh|Thùy Dung|Tiếng Việt/g;
const normalize = (text) => text.replace(/\s+/g, " ").trim();
const known = new Map(Object.entries(en).map(([key, value]) => [normalize(key), value]));
for (const [source, value] of core) known.set(normalize(source), value);
let runtime = 0;
for (const file of ["main.ts", "integrations.ts", "files.ts", "markdown.ts", "pet-chat.ts"]) {
  for (const found of collect(join(root, "src", file))) {
    if (DATA.has(found.key) || found.compared) continue;
    runtime += 1;
    const where = `${file}:${found.line}`;
    const value = known.get(normalize(found.key));
    // Comparisons would break if translated, so t() is required everywhere else.
    if (!found.translated) problems.push(`${where} not wrapped in t(): ${found.key}`);
    else if (value === undefined) problems.push(`${where} no en entry: ${found.key}`);
    else if (vietnamese.test(value.replace(PROPER_NAMES, ""))) problems.push(`${where} en is Vietnamese: ${found.key}`);
  }
}

if (problems.length) {
  console.error(problems.join("\n"));
  process.exit(1);
}
console.log(`i18n ok: ${strings.length} static and ${runtime} runtime strings, ${core.length} rows in all 8 languages`);
