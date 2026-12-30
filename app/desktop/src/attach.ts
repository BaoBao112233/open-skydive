// Logic thuần của tệp đính kèm, không đụng tới giao diện.
// Mô hình và chứng minh nằm ở verify/Jarvis/{Attach,Text,Sheet}.lean; sửa ở đây thì sửa cả ở đó.

export interface Sized { text?: string; images: string[] }
export interface Limits { files: number; images: number; text: number }
/** `epoch` tăng mỗi khi gửi tin hoặc đổi cuộc trò chuyện, để bỏ tệp đọc xong muộn. */
export interface AttachState<F extends Sized> { files: F[]; epoch: number }
export type AttachEvent<F> =
  | { type: "finish"; file: F; since: number }
  | { type: "remove"; index: number }
  | { type: "clear" }
  | { type: "restore"; files: F[] };

export const imageCount = (files: Sized[]) => files.reduce((sum, file) => sum + file.images.length, 0);
export const textLength = (files: Sized[]) => files.reduce((sum, file) => sum + (file.text?.length ?? 0), 0);
export const fits = (limits: Limits, files: Sized[]) =>
  files.length <= limits.files && imageCount(files) <= limits.images && textLength(files) <= limits.text;

/** Trả về chính `state` khi sự kiện không được nhận. */
export function attachStep<F extends Sized>(limits: Limits, state: AttachState<F>, event: AttachEvent<F>): AttachState<F> {
  if (event.type === "clear") return { files: [], epoch: state.epoch + 1 };
  if (event.type === "remove") return { ...state, files: state.files.filter((_, index) => index !== event.index) };
  if (event.type === "restore") {
    return !state.files.length && fits(limits, event.files) ? { ...state, files: event.files } : state;
  }
  const files = [...state.files, event.file];
  return event.since === state.epoch && fits(limits, files) ? { ...state, files } : state;
}

/** Cắt còn tối đa `limit` đơn vị mà không cắt đôi ký tự như 😀; nửa ký tự làm hỏng cả tin nhắn. */
export function truncate(text: string, limit: number): string {
  const cut = text.slice(0, limit);
  const last = cut.charCodeAt(cut.length - 1);
  return last >= 0xd800 && last <= 0xdbff ? cut.slice(0, -1) : cut;
}

const LAST_COLUMN = 16384; // XFD

/** "AB12" -> 27 (tính từ 0). Tên cột sai hoặc quá lớn thì dùng `fallback`. */
export function columnIndex(reference: string, fallback: number): number {
  const letters = /^[A-Z]{1,3}(?=\d|$)/.exec(reference)?.[0];
  if (!letters) return fallback;
  const column = [...letters].reduce((sum, letter) => sum * 26 + letter.charCodeAt(0) - 64, 0);
  return column <= LAST_COLUMN ? column - 1 : fallback;
}

/** Số ngày của Excel -> chữ. Trả về undefined khi không phải ngày hợp lệ. */
export function serialToText(serial: number, date1904 = false): string | undefined {
  const seconds = Math.round(serial * 86400);
  if (!Number.isFinite(seconds) || seconds < 0) return undefined;
  const days = Math.floor(seconds / 86400);
  const time = new Date((seconds % 86400) * 1000).toISOString().slice(11, 19);
  if (!days && !date1904) return time;
  if (days === 60 && !date1904) return seconds % 86400 ? `1900-02-29 ${time}` : "1900-02-29"; // Excel coi 1900 là năm nhuận
  const epoch = date1904 ? 24107 : days < 60 ? 25568 : 25569;
  const date = new Date((days - epoch) * 86_400_000);
  if (Number.isNaN(date.getTime()) || date.getUTCFullYear() > 9999) return undefined;
  const day = date.toISOString().slice(0, 10);
  return seconds % 86400 ? `${day} ${time}` : day;
}
