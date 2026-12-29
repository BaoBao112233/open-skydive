// Đọc tệp người dùng đính kèm ngay trong giao diện: ảnh thành JPEG nhỏ, tài liệu thành chữ.
// Nhờ vậy mọi nhà cung cấp AI đều nhận được, kể cả nơi không hỗ trợ gửi tệp.
import { strFromU8, unzipSync } from "fflate";
import pdfWorker from "pdfjs-dist/build/pdf.worker.min.mjs?url";
import { t } from "./i18n";

export interface Attachment { name: string; text?: string; images: string[]; note?: string }
/** Phần còn trống của tin nhắn: số ký tự chữ và số ảnh. */
export interface Room { text: number; images: number }

export const MAX_FILES = 10;
export const MAX_IMAGES = 10;
export const MAX_TEXT = 100_000;
export const MAX_TEXT_LOCAL = 20_000;
const MAX_FILE_BYTES = 30 * 1024 * 1024;
const MAX_UNZIPPED = 80 * 1024 * 1024;
const IMAGE_EDGE = 1280;
const SCANNED_PAGE_CHARS = 20;

const extension = (name: string) => /\.([^.]+)$/.exec(name)?.[1].toLowerCase() ?? "";

function jpeg(source: CanvasImageSource, width: number, height: number): string {
  const scale = Math.min(1, IMAGE_EDGE / Math.max(width, height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.max(1, Math.round(width * scale));
  canvas.height = Math.max(1, Math.round(height * scale));
  const context = canvas.getContext("2d");
  if (!context) throw new Error("canvas");
  context.fillStyle = "#fff"; // JPEG không có nền trong suốt
  context.fillRect(0, 0, canvas.width, canvas.height);
  context.imageSmoothingQuality = "high";
  context.drawImage(source, 0, 0, canvas.width, canvas.height);
  return canvas.toDataURL("image/jpeg", 0.9);
}

async function readImage(file: File): Promise<string> {
  let bitmap: ImageBitmap;
  try {
    bitmap = await createImageBitmap(file);
  } catch {
    throw t("Không mở được ảnh này.");
  }
  try {
    return jpeg(bitmap, bitmap.width, bitmap.height);
  } finally {
    bitmap.close();
  }
}

/** Đọc PDF. Trang không có lớp chữ (bản scan) được gửi thành ảnh. */
async function readPdf(bytes: Uint8Array, room: Room): Promise<Omit<Attachment, "name">> {
  const pdfjs = await import("pdfjs-dist");
  pdfjs.GlobalWorkerOptions.workerSrc = pdfWorker;
  const base = new URL("/pdfjs/", location.href).href;
  const task = pdfjs.getDocument({
    data: bytes,
    cMapUrl: `${base}cmaps/`,
    cMapPacked: true,
    standardFontDataUrl: `${base}standard_fonts/`,
    wasmUrl: `${base}wasm/`,
    useWasm: false, // CSP của app không cho chạy WebAssembly; thư viện có sẵn bản JavaScript
    disableFontFace: true,
  });
  try {
    const pdf = await task.promise;
    const pages: string[] = [];
    const images: string[] = [];
    let length = 0;
    let missed = 0;
    let read = 0;
    for (; read < pdf.numPages && length < room.text; read += 1) {
      const page = await pdf.getPage(read + 1);
      const content = await page.getTextContent();
      const text = content.items.map((item) => ("str" in item ? item.str + (item.hasEOL ? "\n" : "") : "")).join("").trim();
      if (text.length >= SCANNED_PAGE_CHARS) {
        pages.push(`[${read + 1}]\n${text}`);
        length += text.length;
      } else if (images.length < room.images) {
        const size = page.getViewport({ scale: 1 });
        const viewport = page.getViewport({ scale: IMAGE_EDGE / Math.max(size.width, size.height) });
        const canvas = document.createElement("canvas");
        canvas.width = Math.ceil(viewport.width);
        canvas.height = Math.ceil(viewport.height);
        await page.render({ canvas, viewport }).promise;
        images.push(jpeg(canvas, canvas.width, canvas.height));
      } else {
        missed += 1;
      }
      page.cleanup();
    }
    missed += pdf.numPages - read;
    const note = missed ? t("Thiếu {0}/{1} trang vì quá dài", [missed, pdf.numPages]) : undefined;
    return { text: pages.join("\n\n") || undefined, images, note };
  } catch (error) {
    if ((error as Error)?.name === "PasswordException") throw t("PDF có mật khẩu, hãy bỏ mật khẩu rồi thử lại.");
    throw error;
  } finally {
    await task.destroy();
  }
}

type Parts = Record<string, Uint8Array>;

function unzip(bytes: Uint8Array): Parts {
  let total = 0;
  return unzipSync(bytes, {
    filter: (entry) => {
      if (!/\.(xml|rels)$/.test(entry.name)) return false;
      total += entry.originalSize;
      if (total > MAX_UNZIPPED) throw t("Tệp quá lớn.");
      return true;
    },
  });
}

function xml(parts: Parts, path: string): Document | undefined {
  return parts[path] && new DOMParser().parseFromString(strFromU8(parts[path]), "application/xml");
}
const all = (node: Document | Element | undefined, tag: string): Element[] =>
  node ? Array.from(node.getElementsByTagNameNS("*", tag)) : [];

/** Chữ trong một đoạn văn Word hoặc PowerPoint. */
function inline(node: Element): string {
  return Array.from(node.children).map((child) => {
    if (child.localName === "t") return child.textContent ?? "";
    if (child.localName === "tab") return "\t";
    if (child.localName === "br" || child.localName === "cr") return "\n";
    if (child.localName === "Fallback" || child.localName === "pPr") return "";
    return inline(child);
  }).join("");
}

function blocks(node: Element): string[] {
  return Array.from(node.children).flatMap((child) => {
    if (child.localName === "p") return [inline(child)];
    if (child.localName === "tr") {
      const cells = Array.from(child.children).filter((cell) => cell.localName === "tc");
      return [cells.map((cell) => blocks(cell).join(" ").trim()).join(" | ")];
    }
    if (child.localName === "Fallback") return [];
    return blocks(child);
  });
}

function readWord(parts: Parts): string {
  const body = all(xml(parts, "word/document.xml"), "body")[0];
  if (!body) throw t("Không đọc được tệp này.");
  return blocks(body).join("\n");
}

function readSlides(parts: Parts): string {
  const order = (path: string) => Number(/(\d+)\.xml$/.exec(path)?.[1]);
  const slides = Object.keys(parts).filter((path) => /^ppt\/slides\/slide\d+\.xml$/.test(path));
  if (!slides.length) throw t("Không đọc được tệp này.");
  return slides.sort((a, b) => order(a) - order(b)).map((path, index) => {
    const root = xml(parts, path)?.documentElement;
    return `[Slide ${index + 1}]\n${root ? blocks(root).filter((line) => line.trim()).join("\n") : ""}`;
  }).join("\n\n");
}

function readSheets(parts: Parts, limit: number): string {
  const book = xml(parts, "xl/workbook.xml");
  if (!book) throw t("Không đọc được tệp này.");
  const targets = new Map(all(xml(parts, "xl/_rels/workbook.xml.rels"), "Relationship")
    .map((rel) => [rel.getAttribute("Id"), rel.getAttribute("Target") ?? ""]));
  // Bỏ <rPh> (phiên âm tiếng Nhật) để không lặp chữ.
  const plain = (node: Element) => all(node, "t").filter((part) => part.parentElement?.localName !== "rPh")
    .map((part) => part.textContent).join("");
  const strings = all(xml(parts, "xl/sharedStrings.xml"), "si").map(plain);
  const styles = xml(parts, "xl/styles.xml");
  const formats = new Map(all(styles, "numFmt").map((f) => [f.getAttribute("numFmtId"), f.getAttribute("formatCode") ?? ""]));
  const dates = all(all(styles, "cellXfs")[0], "xf").map((style) => {
    const id = Number(style.getAttribute("numFmtId"));
    const code = (formats.get(String(id)) ?? "").replace(/"[^"]*"|\[[^\]]*\]|\\./g, "");
    return (id >= 14 && id <= 22) || (id >= 45 && id <= 47) || /[dyhs]/i.test(code);
  });
  const epoch = /^(1|true)$/.test(all(book, "workbookPr")[0]?.getAttribute("date1904") ?? "") ? 24107 : 25569;
  const asDate = (serial: number) => {
    const iso = new Date(Math.round((serial - epoch) * 86400) * 1000).toISOString();
    if (serial < 1) return iso.slice(11, 19);
    return serial % 1 ? iso.slice(0, 19).replace("T", " ") : iso.slice(0, 10);
  };
  const value = (cell: Element): string => {
    const type = cell.getAttribute("t");
    if (type === "inlineStr") return plain(cell);
    const raw = all(cell, "v")[0]?.textContent ?? "";
    if (type === "s") return strings[Number(raw)] ?? "";
    if (type === "b") return raw === "1" ? "TRUE" : "FALSE";
    if (raw && (!type || type === "n") && dates[Number(cell.getAttribute("s") ?? 0)] && Number.isFinite(Number(raw))) {
      try { return asDate(Number(raw)); } catch { return raw; }
    }
    return raw;
  };
  const column = (cell: Element, fallback: number) => {
    const letters = /^[A-Z]+/.exec(cell.getAttribute("r") ?? "")?.[0];
    return letters ? [...letters].reduce((sum, c) => sum * 26 + c.charCodeAt(0) - 64, 0) - 1 : fallback;
  };
  let out = "";
  for (const sheet of all(book, "sheet")) {
    const id = Array.from(sheet.attributes).find((a) => a.localName === "id")?.value ?? "";
    const target = targets.get(id) ?? "";
    const data = xml(parts, target.startsWith("/") ? target.slice(1) : `xl/${target}`);
    out += `${out ? "\n\n" : ""}[${sheet.getAttribute("name")}]`;
    for (const row of all(data, "row")) {
      const cells: string[] = [];
      for (const cell of all(row, "c")) cells[column(cell, cells.length)] = value(cell).replace(/\s+/g, " ");
      const line = Array.from(cells, (cell) => cell ?? "").join("\t").trimEnd();
      if (line) out += `\n${row.getAttribute("r") ?? ""}\t${line}`;
      if (out.length > limit) return out; // nơi gọi sẽ cắt và báo cho người dùng
    }
  }
  return out;
}

function readPlain(bytes: Uint8Array): string {
  if (bytes[0] === 0xff && bytes[1] === 0xfe) return new TextDecoder("utf-16le").decode(bytes);
  if (bytes[0] === 0xfe && bytes[1] === 0xff) return new TextDecoder("utf-16be").decode(bytes);
  if (bytes.includes(0)) throw t("Chưa hỗ trợ định dạng này. Hãy dùng ảnh, PDF, Word, Excel, PowerPoint hoặc tệp văn bản.");
  try {
    return new TextDecoder("utf-8", { fatal: true }).decode(bytes);
  } catch {
    return new TextDecoder("windows-1258").decode(bytes);
  }
}

/** Đọc một tệp. Lỗi ném ra là chuỗi đã dịch, hiển thị được ngay. */
export async function readAttachment(file: File, room: Room): Promise<Attachment> {
  const kind = extension(file.name);
  if (file.size > MAX_FILE_BYTES) throw t("Tệp lớn hơn 30 MB.");
  if (file.type.startsWith("image/") && kind !== "svg") {
    if (room.images < 1) throw t("Mỗi tin nhắn gửi được tối đa {0} ảnh.", [MAX_IMAGES]);
    return { name: file.name, images: [await readImage(file)] };
  }
  if (["doc", "xls", "ppt", "rtf"].includes(kind)) {
    throw t("Định dạng cũ. Hãy lưu lại thành .docx, .xlsx, .pptx hoặc PDF.");
  }
  if (room.text < 1) throw t("Các tệp đã quá dài cho một tin nhắn.");
  let result: Omit<Attachment, "name">;
  try {
    const bytes = new Uint8Array(await file.arrayBuffer());
    if (kind === "pdf") result = await readPdf(bytes, room);
    else if (kind === "docx" || kind === "docm") result = { text: readWord(unzip(bytes)), images: [] };
    else if (kind === "xlsx" || kind === "xlsm") result = { text: readSheets(unzip(bytes), room.text), images: [] };
    else if (kind === "pptx" || kind === "pptm") result = { text: readSlides(unzip(bytes)), images: [] };
    else result = { text: readPlain(bytes), images: [] };
  } catch (error) {
    if (typeof error === "string") throw error;
    console.error(error);
    throw t("Không đọc được tệp này.");
  }
  let text = result.text?.replace(/\r\n?/g, "\n").replace(/\n{3,}/g, "\n\n").trim().normalize("NFC");
  if (!text && !result.images.length) throw t("Tệp trống hoặc không có chữ đọc được.");
  if (text && text.length > room.text) {
    text = text.slice(0, room.text);
    result.note ??= t("Quá dài, chỉ gửi phần đầu");
  }
  return { ...result, name: file.name, text };
}
