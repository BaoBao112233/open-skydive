"""So mã thật (Python và TypeScript) với mô hình Lean đã chứng minh, trên mọi tổ hợp nhỏ.

Chạy: python verify/check.py   (cần `lake` trong PATH, hoặc biến LEAN_BIN trỏ tới thư mục bin của Lean)
"""

import datetime as dt
import itertools
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from jarvis_hub import gateway, manager, toolproto
from jarvis_hub.lanes import Result

HERE = Path(__file__).parent
ENV = {**os.environ, "PATH": os.environ.get("LEAN_BIN", "") + os.pathsep + os.environ["PATH"]}


def ask(command: list[str], lines: list[str]) -> list[str]:
    run = subprocess.run(command, input="\n".join(lines) + "\n", cwd=HERE, env=ENV, capture_output=True, encoding="utf-8", shell=False)
    out = run.stdout.splitlines()
    if run.returncode or len(out) != len(lines):
        sys.exit(f"{command[0]} hỏng ({len(out)}/{len(lines)} dòng): {run.stderr[-800:]}")
    return out


def lean(lines: list[str]) -> list[str]:
    parts = [lines[i::4] for i in range(4)]
    exe = "lake.exe" if os.name == "nt" else "lake"
    with ThreadPoolExecutor(4) as pool:
        found = list(pool.map(lambda p: ask([_which(exe), "env", "lean", "--run", "Oracle.lean"], p) if p else [], parts))
    out = [""] * len(lines)
    for i, part in enumerate(found):
        out[i::4] = part
    return out


def _which(name: str) -> str:
    import shutil

    return shutil.which(name, path=ENV["PATH"]) or sys.exit(f"không thấy {name}; hãy đặt LEAN_BIN")


def node(lines: list[str]) -> list[str]:
    return ask([_which("node"), "--no-warnings", "real.mjs"], lines)


def compare(name: str, cases: list[str], want: list[str], got: list[str]) -> bool:
    wrong = [(c, w, g) for c, w, g in zip(cases, want, got, strict=True) if w != g]
    print(f"{'ĐẠT ' if not wrong else 'LỆCH'} {name}: {len(cases):,} ca" + (f", sai {len(wrong)}: {wrong[:3]}" if wrong else ""))
    return not wrong


def chunkings(text: str):
    for cuts in itertools.product((0, 1), repeat=max(len(text) - 1, 0)):
        out = text[:1]
        for cut, ch in zip(cuts, text[1:]):
            out += ("/" if cut else "") + ch
        yield out


def stream_real(case: str) -> str:
    _, toolproto.OPEN, chunks = case.split(" ")
    s = toolproto.TextStream()
    return "".join(s.feed(c) for c in chunks.split("/")) + "|" + s.held


def images_real(case: str) -> str:
    _, k, ms = case.split(" ")
    gateway.KEEP_IMAGES = int(k)
    part = {"i": {"type": "image_url"}, "t": {"type": "text", "text": "t"}}
    out = gateway.drop_old_images([{"role": "user", "content": [part[c] for c in m]} for m in ms.split("/")])
    letter = lambda p: "i" if p["type"] == "image_url" else "t" if p["text"] == "t" else "n"  # noqa: E731
    return "/".join("".join(map(letter, m["content"])) for m in out)


def dates() -> tuple[list[str], list[str]]:
    cases, want = [], []
    base, base04 = dt.datetime(1899, 12, 30), dt.datetime(1904, 1, 1)
    for n in range(1, 2_958_466):  # mọi ngày Excel biểu diễn được, tới 31/12/9999
        cases.append(f"D {n} 0")
        want.append("1900-02-29" if n == 60 else (base + dt.timedelta(n + (n < 60))).date().isoformat())
    for n in range(0, 2_957_003, 7):
        cases.append(f"D {n} 1")
        want.append((base04 + dt.timedelta(n)).date().isoformat())
    for s in range(1, 86400, 7):  # giờ trong ngày
        cases.append(f"D {45000 + s / 86400!r} 0")
        want.append((base + dt.timedelta(45000, s)).isoformat(" "))
    for bad in ("-1", "NaN", "1e300", "2958466"):
        cases.append(f"D {bad} 0")
        want.append("-")
    return cases, want


def main() -> None:
    started = time.time()
    streams = [
        f"S {tag} {c}"
        for tag in ("112", "121", "11", "1212")
        for n in range(1, 9)
        for text in map("".join, itertools.product("12", repeat=n))
        for c in chunkings(text)
        if n < 8 or c.count("/") in (0, 1, 7)
    ]
    images = [
        f"I {k} {'/'.join(ms)}" for k in range(4) for n in range(1, 6) for ms in itertools.product(("t", "i", "iti", "ti"), repeat=n)
    ]
    events = ["f:0.1:0", "f:1.0:0", "f:0.3:0", "f:1.1:1", "r:0", "r:1", "c", "b:0.1", "b:1.0,1.0", "b:0.1,0.1,0.1"]
    attach = [f"A {';'.join(es)}" for n in range(1, 6) for es in itertools.product(events, repeat=n)]
    texts = [f"T {k} {''.join(s)}" for n in range(1, 9) for s in itertools.product("01", repeat=n) for k in range(0, 2 * n + 2)]
    columns = [f"C {n}" for n in range(1, 16385)]
    retries = [f"R {o} {a}" for o in ("ok", "refused", "failed") for a in (0, 1)]
    cases = streams + images + attach + texts + columns + retries
    dcases, dwant = dates()
    with ThreadPoolExecutor(3) as pool:
        job, real, days = pool.submit(lean, cases), pool.submit(node, attach + texts), pool.submit(node, dcases)
        model, ts, got_days = iter(job.result()), iter(real.result()), days.result()
    take = lambda it, part: list(itertools.islice(it, len(part)))  # noqa: E731
    ok = [
        compare("chữ hiện dần, không lộ thẻ công cụ", streams, take(model, streams), list(map(stream_real, streams))),
        compare("giữ ảnh của tin nhắn mới", images, take(model, images), list(map(images_real, images))),
        compare("thêm, bỏ, gửi, trả lại tệp", attach, take(model, attach), take(ts, attach)),
        compare("cắt chữ dài", texts, take(model, texts), take(ts, texts)),
    ]
    letters = take(model, columns)
    ok.append(compare("tên cột Excel", columns, [str(n) for n in range(16384)], node([f"C {name}1" for name in letters])))
    result = {"ok": Result(0, "", ok=True), "refused": Result(0, "", refused=True), "failed": Result(0, "")}
    runs = [str(1 + (c.split()[2] == "1" and manager._may_retry(result[c.split()[1]]))) for c in retries]
    ok.append(compare("giao lại việc cho agent", retries, take(model, retries), runs))
    ok.append(compare("ngày giờ Excel (so với lịch của Python)", dcases, dwant, got_days))
    print(f"{time.time() - started:.0f} giây")
    sys.exit(not all(ok))


if __name__ == "__main__":
    main()
