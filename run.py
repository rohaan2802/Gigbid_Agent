#!/usr/bin/env python3
"""One-click GigBid launcher.

Run this file (Cursor / VS Code / double-click start.bat / `python run.py`):
  - frees preferred ports (kill without asking)
  - starts GigSim + API + Web
  - opens the browser automatically
"""

from __future__ import annotations

import os
import signal
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "apps" / "web"

# Preferred ports — if busy, we kill then reuse
GIGSIM_PORT = 8081
API_PORT = 8000
WEB_PORT = 5173


def _python_exe() -> str:
    """Real interpreter (not a debugpy shim), prefer project .venv when present."""
    venv_py = ROOT / ".venv" / "Scripts" / "python.exe"
    if not venv_py.exists():
        venv_py = ROOT / ".venv" / "bin" / "python"
    if venv_py.exists():
        return str(venv_py)
    base = getattr(sys, "_base_executable", None)
    if base and Path(base).exists():
        return str(base)
    return sys.executable


def _child_env(base: dict[str, str]) -> dict[str, str]:
    """Env for child servers — project on PYTHONPATH, strip debugger hooks."""
    env = dict(base)
    env["PYTHONPATH"] = str(ROOT) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    env["PYTHONUNBUFFERED"] = "1"
    for key in list(env):
        if key.startswith(("DEBUGPY_", "PYDEVD_", "VSCODE_")):
            env.pop(key, None)
    return env


def _ensure_python_deps(py: str, env: dict[str, str]) -> None:
    """Install package into *this* interpreter if uvicorn/gigsim missing."""
    probe = [
        py,
        "-c",
        "import uvicorn, gigsim, gigsim.seed, apps.api.main; print('deps-ok')",
    ]
    check = subprocess.run(probe, cwd=ROOT, env=env, capture_output=True, text=True)
    if check.returncode == 0 and "deps-ok" in (check.stdout or ""):
        print("[run] Python deps OK")
        return
    print("[run] installing into interpreter:", py)
    print((check.stderr or check.stdout or "").strip()[:400])
    inst = subprocess.run(
        [py, "-m", "pip", "install", "-e", ".[dev]"],
        cwd=ROOT,
        env=env,
        check=False,
    )
    check2 = subprocess.run(probe, cwd=ROOT, env=env, capture_output=True, text=True)
    if check2.returncode != 0 or "deps-ok" not in (check2.stdout or ""):
        print("[run] FATAL: still missing uvicorn/gigsim after pip install.")
        print((check2.stderr or check2.stdout or "").strip())
        raise SystemExit(1)
    if inst.returncode != 0:
        print("[run] pip reported non-zero but imports OK — continuing")


def _port_in_use(port: int, host: str = "127.0.0.1") -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.4)
        return s.connect_ex((host, port)) == 0


def _find_free_port(start: int, host: str = "127.0.0.1") -> int:
    for port in range(start, start + 80):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind((host, port))
                return port
            except OSError:
                continue
    # last resort: OS-assigned
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((host, 0))
        return int(s.getsockname()[1])


def _pids_on_port(port: int) -> list[int]:
    pids: set[int] = set()
    if sys.platform.startswith("win"):
        try:
            out = subprocess.check_output(
                ["netstat", "-ano", "-p", "tcp"],
                text=True,
                errors="ignore",
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except Exception:
            return []
        needle = f":{port} "
        for line in out.splitlines():
            if needle not in line or "LISTENING" not in line.upper():
                continue
            parts = line.split()
            if not parts:
                continue
            try:
                pids.add(int(parts[-1]))
            except ValueError:
                pass
    else:
        try:
            out = subprocess.check_output(["lsof", "-ti", f"tcp:{port}"], text=True, errors="ignore")
            for part in out.split():
                try:
                    pids.add(int(part))
                except ValueError:
                    pass
        except Exception:
            pass
    return [p for p in pids if p > 0]


def _kill_port(port: int) -> None:
    for pid in _pids_on_port(port):
        if pid == os.getpid():
            continue
        try:
            if sys.platform.startswith("win"):
                subprocess.run(
                    ["taskkill", "/F", "/T", "/PID", str(pid)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
            else:
                os.kill(pid, signal.SIGKILL)
        except Exception:
            pass
    # brief settle
    for _ in range(20):
        if not _port_in_use(port):
            return
        time.sleep(0.15)


def _ensure_port(preferred: int) -> int:
    """Kill whoever holds preferred; if still stuck, pick another free port."""
    if _port_in_use(preferred):
        print(f"[run] port {preferred} busy → killing…")
        _kill_port(preferred)
    if _port_in_use(preferred):
        alt = _find_free_port(preferred + 1)
        print(f"[run] port {preferred} still busy → using {alt}")
        return alt
    return preferred


def _pipe(prefix: str, proc: subprocess.Popen[str]) -> None:
    assert proc.stdout is not None
    for line in proc.stdout:
        sys.stdout.write(f"{prefix}{line}")
        sys.stdout.flush()


def _wait_http(url: str, timeout: float = 90.0) -> bool:
    import urllib.request

    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=1.5) as resp:
                if 200 <= resp.status < 500:
                    return True
        except Exception:
            time.sleep(0.4)
    return False


def _open_default_browser(url: str) -> None:
    """Open URL in the OS default browser (Chrome if user set Chrome as default)."""
    try:
        if sys.platform.startswith("win"):
            # Respects Windows default HTTP handler (Chrome / Edge / etc.)
            subprocess.run(
                ["cmd", "/c", "start", "", url],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            return
        if sys.platform == "darwin":
            subprocess.run(["open", url], check=False)
            return
        subprocess.run(["xdg-open", url], check=False)
    except Exception:
        webbrowser.open(url)


def main() -> int:
    os.chdir(ROOT)
    # load .env if present (for child processes)
    env = os.environ.copy()
    env_path = ROOT / ".env"
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            env.setdefault(k.strip(), v.strip())

    gigsim_port = _ensure_port(GIGSIM_PORT)
    api_port = _ensure_port(API_PORT)
    web_port = _ensure_port(WEB_PORT)

    env["GIGSIM_BASE_URL"] = f"http://127.0.0.1:{gigsim_port}"
    env["GIGSIM_API_TOKEN"] = env.get("GIGSIM_API_TOKEN", "gigsim-demo-token")
    env["APP_PORT"] = str(api_port)
    env["VITE_API_URL"] = f"http://127.0.0.1:{api_port}"
    env["BROWSER"] = "none"  # we open ourselves once ready

    py = _python_exe()
    env = _child_env(env)
    print(f"[run] interpreter → {py}")
    _ensure_python_deps(py, env)

    print("[run] seeding GigSim (if needed)…")
    seed = subprocess.run(
        [py, "-c", "from gigsim.seed import run_seed; print(run_seed())"],
        cwd=ROOT,
        env=env,
        check=False,
        capture_output=True,
        text=True,
    )
    if seed.returncode != 0:
        print("[run] seed warning:", (seed.stderr or seed.stdout or "")[:300])
    else:
        print("[run] seed:", (seed.stdout or "").strip()[:200])

    # Ensure SQLite users table exists
    try:
        sys.path.insert(0, str(ROOT))
        from apps.api.auth import ensure_auth_ready

        ensure_auth_ready()
        print("[run] auth DB ready → data/gigbid.db")
    except Exception as exc:  # noqa: BLE001
        print(f"[run] auth DB init warning: {exc}")

    procs: list[subprocess.Popen[str]] = []

    def start(cmd: list[str], cwd: Path, prefix: str) -> subprocess.Popen[str]:
        # Do not use CREATE_NO_WINDOW for Python — it broke module resolution under debugpy
        p = subprocess.Popen(
            cmd,
            cwd=str(cwd),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        threading.Thread(target=_pipe, args=(prefix, p), daemon=True).start()
        procs.append(p)
        return p

    print(f"[run] GigSim → http://127.0.0.1:{gigsim_port}")
    start(
        [py, "-m", "uvicorn", "gigsim.app:app", "--host", "127.0.0.1", "--port", str(gigsim_port)],
        ROOT,
        "[gigsim] ",
    )

    print(f"[run] API    → http://127.0.0.1:{api_port}")
    start(
        [py, "-m", "uvicorn", "apps.api.main:app", "--host", "127.0.0.1", "--port", str(api_port)],
        ROOT,
        "[api] ",
    )

    # Fail fast if API never binds (avoids UI mock / empty-DB confusion)
    api_url = f"http://127.0.0.1:{api_port}/api/health"
    print("[run] waiting for API…")
    if not _wait_http(api_url, timeout=45.0):
        print("[run] FATAL: API did not start. See [api]/[gigsim] logs above.")
        for p in procs:
            try:
                p.kill()
            except Exception:
                pass
        raise SystemExit(1)
    print("[run] API healthy")

    # ensure web deps once
    if not (WEB / "node_modules").exists():
        print("[run] npm install (first time)…")
        subprocess.run(["npm", "install"], cwd=WEB, env=env, check=False, shell=sys.platform.startswith("win"))

    print(f"[run] Web    → http://127.0.0.1:{web_port}")
    npm = "npm.cmd" if sys.platform.startswith("win") else "npm"
    start(
        [npm, "run", "dev", "--", "--host", "127.0.0.1", "--port", str(web_port), "--strictPort"],
        WEB,
        "[web] ",
    )

    # Always open login first (never marketplace / deep links)
    web_url = f"http://127.0.0.1:{web_port}/"
    print("[run] waiting for web server…")
    if _wait_http(f"http://127.0.0.1:{web_port}"):
        print(f"[run] opening login page → {web_url}")
        _open_default_browser(web_url)
    else:
        print("[run] web did not respond in time; open manually:", web_url)

    print()
    print("GigBid is running. Login: reviewer@gigbid.local / GigBidReviewer2026!")
    print("Press Ctrl+C to stop all services.")
    print()

    try:
        while True:
            for p in procs:
                code = p.poll()
                if code is not None:
                    print(f"[run] a process exited (code={code}); shutting down…")
                    raise KeyboardInterrupt
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\n[run] stopping…")
        for p in procs:
            try:
                if sys.platform.startswith("win"):
                    subprocess.run(
                        ["taskkill", "/F", "/T", "/PID", str(p.pid)],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                else:
                    p.send_signal(signal.SIGTERM)
            except Exception:
                pass
        for port in (gigsim_port, api_port, web_port):
            _kill_port(port)
        print("[run] done.")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
