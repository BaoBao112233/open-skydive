from __future__ import annotations

import argparse
import json
import sys


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="jarvis-hub", description="Lớp nối của Jarvis One")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("serve", help="chạy gateway AI trên loopback")
    s.add_argument("--port", type=int, default=8799)
    sub.add_parser("mcp", help="chạy máy chủ MCP qua stdio")
    sub.add_parser("providers", help="xem nhà cung cấp nào dùng được")
    k = sub.add_parser("keys", help="lưu khóa API, mã hóa theo tài khoản Windows")
    k.add_argument("action", choices=["set", "remove", "list"])
    k.add_argument("vendor", nargs="?")
    r = sub.add_parser("run", help="chạy việc trên nhiều cửa sổ cùng lúc")
    r.add_argument("tasks", nargs="+", metavar="CỬA_SỔ=VIỆC", help='ví dụ "notepad.exe=gõ \'xin chào\'" hoặc "=mở notepad"')
    r.add_argument("--provider", default="")
    r.add_argument("--live", action="store_true", help="thao tác thật; mặc định chỉ chạy thử")
    t = sub.add_parser("team", help="một agent quản lý chia mục tiêu cho nhiều agent, mỗi agent một cửa sổ")
    t.add_argument("goal")
    t.add_argument("windows", nargs="+", metavar="CỬA_SỔ", help="tên, số hoặc .exe của cửa sổ")
    t.add_argument("--provider", required=True)
    t.add_argument("--live", action="store_true", help="thao tác thật; mặc định chỉ chạy thử")
    sub.add_parser("overlay")
    sub.add_parser("ask")
    a = p.parse_args(argv)

    if a.cmd == "serve":
        from .gateway import serve

        serve(a.port)
    elif a.cmd == "overlay":
        from .overlay import main as overlay

        overlay()
    elif a.cmd == "ask":
        from .confirm import main as ask

        return ask()
    elif a.cmd == "mcp":
        from .mcp_server import build

        build().run()
    elif a.cmd == "providers":
        import asyncio

        from openskydive.config import load_config

        from .gateway import Gateway
        from .store import export_keys

        config = load_config()
        export_keys(config)
        for item in asyncio.run(Gateway("", config).providers()):
            print(f"{'OK ' if item['ready'] else '-- '} {item['id']:<20} {item['label']}: {item['hint']}")
    elif a.cmd == "keys":
        from openskydive.config import DEFAULT_KEY_ENVS

        from .store import SecretJson

        file = SecretJson("keys.bin")
        if a.action == "list":
            print("\n".join(sorted(file.load())) or "Chưa lưu khóa nào.")
            return 0
        if a.vendor not in DEFAULT_KEY_ENVS:
            p.error("nhà cung cấp phải là: " + ", ".join(sorted(DEFAULT_KEY_ENVS)))
        if a.action == "remove":
            file.update(lambda data: data.pop(a.vendor, None))
        else:
            import getpass

            value = getpass.getpass(f"Khóa {a.vendor} (không hiện khi gõ): ").strip()
            if not value:
                return 1
            file.update(lambda data: data.update({a.vendor: value}))
        print("Đã lưu. Khởi động lại hub để áp dụng.")
    elif a.cmd == "team":
        from .lanes import Engine
        from .manager import run_team
        from .win import find_window

        engine = Engine()
        try:
            summary, results = run_team(engine, a.goal, [find_window(w) for w in a.windows], a.provider, dry_run=not a.live)
        finally:
            engine.close()
        for r in results:
            print(json.dumps(r.compact(), ensure_ascii=False))
        print(summary)
        return 0 if all(r.ok for r in results) else 1
    elif a.cmd == "run":
        from .lanes import Engine, Task

        tasks = []
        for item in a.tasks:
            window, sep, do = item.partition("=")
            if not sep:
                p.error(f"thiếu dấu = trong {item!r}")
            tasks.append(Task(do.strip(), window.strip() or None))
        engine = Engine()
        try:
            results = engine.run(tasks, a.provider, dry_run=not a.live)
        finally:
            engine.close()
        for r in results:
            print(json.dumps(r.compact(), ensure_ascii=False))
        return 0 if all(r.ok for r in results) else 1
    return 0


def entry() -> None:
    """Chạy rồi thoát thẳng.

    Đã dùng UI Automation thì đường thoát bình thường của Windows đôi khi quay vô hạn
    khi gỡ DLL (đo được khoảng 1 trên 40 lần), để lại tiến trình ăn hết một nhân CPU.
    """
    code: object = 1
    try:
        code = main()
    except SystemExit as exc:
        code = exc.code
    except KeyboardInterrupt:
        code = 130
    except BaseException:
        import traceback

        traceback.print_exc()
    if isinstance(code, str):
        print(code, file=sys.stderr)
        code = 1
    quit_now(int(code or 0))


def quit_now(code: int) -> None:
    import atexit
    import logging

    atexit._run_exitfuncs()
    logging.shutdown()
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.flush()
        except (OSError, ValueError, AttributeError):
            pass
    if sys.platform == "win32":
        import ctypes

        ctypes.windll.kernel32.TerminateProcess(ctypes.c_void_p(-1), code)
    raise SystemExit(code)


if __name__ == "__main__":
    entry()
