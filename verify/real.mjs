// Chạy mã TypeScript thật của app trên các ca do check.py gửi tới.
import { createInterface } from "node:readline";
import { attachStep, columnIndex, serialToText, truncate } from "../app/desktop/src/attach.ts";

const file = (s) => {
  const [images, text] = s.split(".").map(Number);
  return { images: Array(images).fill("x"), text: "a".repeat(text) };
};
const event = (s) => {
  const [kind, a, b] = s.split(":");
  if (kind === "f") return { type: "finish", file: file(a), since: Number(b) };
  if (kind === "r") return { type: "remove", index: Number(a) };
  if (kind === "b") return { type: "restore", files: a.split(",").map(file) };
  return { type: "clear" };
};
const out = [];
for await (const line of createInterface({ input: process.stdin })) {
  const [kind, a, b] = line.split(" ");
  if (kind === "A") {
    const end = a.split(";").map(event).reduce((s, e) => attachStep({ files: 2, images: 2, text: 3 }, s, e), { files: [], epoch: 0 });
    out.push(`${end.epoch}|${end.files.map((f) => `${f.images.length}.${f.text.length}`).join(",")}`);
  } else if (kind === "T") {
    const cut = truncate([...b].map((d) => (d === "1" ? "😀" : "ạ")).join(""), Number(a));
    out.push(cut.isWellFormed() ? String(cut.length) : "vỡ ký tự");
  } else if (kind === "C") {
    out.push(String(columnIndex(a, -1)));
  } else if (kind === "D") {
    out.push(serialToText(Number(a), b === "1") ?? "-");
  }
}
process.stdout.write(out.join("\n") + "\n");
