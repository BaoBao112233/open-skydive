// Chép dữ liệu pdf.js cần lúc chạy (bảng mã chữ Á Đông, phông chuẩn, bộ giải mã ảnh scan) vào public/.
import { cpSync, rmSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const target = join(root, "public/pdfjs");
rmSync(target, { recursive: true, force: true });
for (const name of ["cmaps", "standard_fonts", "wasm"]) {
  cpSync(join(root, "node_modules/pdfjs-dist", name), join(target, name), {
    recursive: true,
    filter: (path) => !path.endsWith(".wasm") && !path.includes("quickjs-eval"),
  });
}
