import { t } from "./i18n";

export function copyTextFeedback(btn: HTMLButtonElement, text: string, defaultLabel: string) {
  void navigator.clipboard.writeText(text).then(() => {
    btn.textContent = t("Đã chép");
    setTimeout(() => { btn.textContent = defaultLabel; }, 1400);
  }).catch(() => {});
}

export function renderInlineMarkdown(text: string): DocumentFragment {
  const frag = document.createDocumentFragment();
  const tokenRe = /(`[^`]+`|\*\*[^*]+\*\*|\*[^*]+\*|\[([^\]]+)\]\((https?:\/\/[^\s)]+)\))/g;
  let last = 0;
  let match: RegExpExecArray | null;
  while ((match = tokenRe.exec(text)) !== null) {
    if (match.index > last) frag.append(text.slice(last, match.index));
    const full = match[0];
    if (full.startsWith("`")) {
      const code = document.createElement("code");
      code.className = "md-inline";
      code.textContent = full.slice(1, -1);
      frag.append(code);
    } else if (full.startsWith("**")) {
      const b = document.createElement("b");
      b.textContent = full.slice(2, -2);
      frag.append(b);
    } else if (full.startsWith("*")) {
      const em = document.createElement("em");
      em.textContent = full.slice(1, -1);
      frag.append(em);
    } else if (full.startsWith("[")) {
      const a = document.createElement("a");
      a.textContent = match[2];
      a.href = match[3];
      a.target = "_blank";
      a.rel = "noreferrer noopener";
      frag.append(a);
    }
    last = match.index + full.length;
  }
  if (last < text.length) frag.append(text.slice(last));
  return frag;
}

export function renderMarkdown(raw: string): DocumentFragment {
  const frag = document.createDocumentFragment();
  const normalized = raw.normalize("NFC").replace(/\r\n/g, "\n");
  if (!normalized) return frag;

  const lines = normalized.split("\n");
  let i = 0;
  while (i < lines.length) {
    const line = lines[i];

    // Fenced code block
    const fenceMatch = line.match(/^```([\w.+-]*)\s*$/);
    if (fenceMatch) {
      const lang = fenceMatch[1] || "code";
      const codeLines: string[] = [];
      i += 1;
      while (i < lines.length && !lines[i].startsWith("```")) {
        codeLines.push(lines[i]);
        i += 1;
      }
      if (i < lines.length) i += 1;
      const codeText = codeLines.join("\n");
      const wrap = document.createElement("div");
      wrap.className = "md-code-wrap";
      const head = document.createElement("div");
      head.className = "md-code-head";
      const langSpan = document.createElement("span");
      langSpan.textContent = lang;
      const copyBtn = document.createElement("button");
      copyBtn.type = "button";
      copyBtn.className = "md-code-copy";
      copyBtn.textContent = "Copy";
      copyBtn.onclick = () => copyTextFeedback(copyBtn, codeText, "Copy");
      head.append(langSpan, copyBtn);
      const pre = document.createElement("pre");
      const code = document.createElement("code");
      code.textContent = codeText;
      pre.append(code);
      wrap.append(head, pre);
      frag.append(wrap);
      continue;
    }

    // Blank line
    if (!line.trim()) {
      i += 1;
      continue;
    }

    // Headings
    const hMatch = line.match(/^(#{1,3})\s+(.+)$/);
    if (hMatch) {
      const tag = hMatch[1].length === 1 ? "h1" : hMatch[1].length === 2 ? "h2" : "h3";
      const h = document.createElement(tag);
      h.append(renderInlineMarkdown(hMatch[2].trim()));
      frag.append(h);
      i += 1;
      continue;
    }

    // Markdown table
    if (
      line.trim().startsWith("|") &&
      i + 1 < lines.length &&
      /^\s*\|?[\s:-]+\|[\s|:-]*$/.test(lines[i + 1])
    ) {
      const parseRow = (r: string) =>
        r.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map((c) => c.trim());
      const headers = parseRow(line);
      i += 2;
      const rows: string[][] = [];
      while (i < lines.length && lines[i].trim().startsWith("|")) {
        rows.push(parseRow(lines[i]));
        i += 1;
      }
      const wrap = document.createElement("div");
      wrap.className = "md-table-wrap";
      const table = document.createElement("table");
      table.className = "md-table";
      const thead = document.createElement("thead");
      const hr = document.createElement("tr");
      for (const h of headers) {
        const th = document.createElement("th");
        th.append(renderInlineMarkdown(h));
        hr.append(th);
      }
      thead.append(hr);
      const tbody = document.createElement("tbody");
      for (const row of rows) {
        const tr = document.createElement("tr");
        for (let c = 0; c < headers.length; c += 1) {
          const td = document.createElement("td");
          td.append(renderInlineMarkdown(row[c] ?? ""));
          tr.append(td);
        }
        tbody.append(tr);
      }
      table.append(thead, tbody);
      wrap.append(table);
      frag.append(wrap);
      continue;
    }

    // Blockquote
    if (line.trimStart().startsWith("> ")) {
      const quoteLines: string[] = [];
      while (i < lines.length && lines[i].trimStart().startsWith("> ")) {
        quoteLines.push(lines[i].trimStart().slice(2));
        i += 1;
      }
      const bq = document.createElement("blockquote");
      bq.append(renderInlineMarkdown(quoteLines.join("\n")));
      frag.append(bq);
      continue;
    }

    // Unordered list
    if (/^\s*[-*•]\s+/.test(line)) {
      const ul = document.createElement("ul");
      while (i < lines.length && /^\s*[-*•]\s+/.test(lines[i])) {
        const li = document.createElement("li");
        li.append(renderInlineMarkdown(lines[i].replace(/^\s*[-*•]\s+/, "")));
        ul.append(li);
        i += 1;
      }
      frag.append(ul);
      continue;
    }

    // Ordered list
    if (/^\s*\d+\.\s+/.test(line)) {
      const ol = document.createElement("ol");
      while (i < lines.length && /^\s*\d+\.\s+/.test(lines[i])) {
        const li = document.createElement("li");
        li.append(renderInlineMarkdown(lines[i].replace(/^\s*\d+\.\s+/, "")));
        ol.append(li);
        i += 1;
      }
      frag.append(ol);
      continue;
    }

    // Normal paragraph
    const paraLines: string[] = [];
    while (
      i < lines.length &&
      lines[i].trim() &&
      !lines[i].startsWith("```") &&
      !/^#{1,3}\s+/.test(lines[i]) &&
      !/^\s*[-*•]\s+/.test(lines[i]) &&
      !/^\s*\d+\.\s+/.test(lines[i]) &&
      !lines[i].trimStart().startsWith("> ")
    ) {
      paraLines.push(lines[i]);
      i += 1;
    }
    const p = document.createElement("p");
    p.append(renderInlineMarkdown(paraLines.join("\n")));
    frag.append(p);
  }
  return frag;
}
