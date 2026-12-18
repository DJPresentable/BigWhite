"""Automatic GitHub Releases self-updater for BigWhite.exe (Windows stdlib-only)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
from typing import Callable, Optional, Sequence, Tuple
from urllib.parse import urlparse
import urllib.request

from . import __version__


GITHUB_REPO = "DJPresentable/BigWhite"
RELEASES_API_URL = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
EXE_ASSET_NAME = "BigWhite.exe"
SKIP_UPDATE_ENV = "BIGWHITE_SKIP_UPDATE"
UPDATER_LOG_FILENAME = "bigwhite_updater.log"
ALLOWED_DOWNLOAD_HOSTS: Tuple[str, ...] = (
    "github.com",
    "objects.githubusercontent.com",
    "release-assets.githubusercontent.com",
)


def _log_updater(msg: str) -> None:
    """Append a timestamped diagnostic line to %TEMP%\\bigwhite_updater.log."""
    try:
        log_path = os.path.join(tempfile.gettempdir(), UPDATER_LOG_FILENAME)
        stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(f"[{stamp}] {msg}\n")
    except OSError:
        pass


def build_clean_relaunch_env(base_env: Optional[dict[str, str]] = None) -> dict[str, str]:
    """Return an environment dict scrubbed of PyInstaller --onefile bootloader state."""
    src = dict(os.environ if base_env is None else base_env)
    meipass = getattr(sys, "_MEIPASS", "") or ""
    meipass_norm = os.path.normcase(os.path.normpath(meipass)) if meipass else ""
    cleaned: dict[str, str] = {}
    for k, v in src.items():
        ku = k.upper()
        if ku.startswith(("_PYI_", "_MEIPASS")) or ku in (
            "TCL_LIBRARY",
            "TK_LIBRARY",
            "PYTHONHOME",
            "PYTHONPATH",
        ):
            continue
        if ku == "PATH" and v:
            kept: list[str] = []
            for entry in v.split(os.pathsep):
                norm_entry = os.path.normcase(os.path.normpath(entry.strip())) if entry.strip() else ""
                base = os.path.basename(norm_entry)
                if base.startswith("_mei"):
                    continue
                if meipass_norm and norm_entry == meipass_norm:
                    continue
                kept.append(entry)
            cleaned[k] = os.pathsep.join(kept)
            continue
        cleaned[k] = v
    return cleaned


def _batch_escape(text: str) -> str:
    """Escape literal percent signs for safe embedding inside a Windows .cmd script."""
    return text.replace("%", "%%")


@dataclass(frozen=True)
class UpdateInfo:
    """Metadata describing an available GitHub release newer than current_version."""

    current_version: str
    latest_version: str
    tag_name: str
    download_url: str
    asset_size: int
    release_url: str
    release_notes: str = ""


def parse_version(text: str) -> Tuple[int, int, int]:
    """Parse semantic version strings like 'v4.1.0' or '4.0.0-studio' into (major, minor, patch)."""
    m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?", (text or "").strip())
    if not m:
        return (0, 0, 0)
    return (int(m.group(1)), int(m.group(2)), int(m.group(3) or 0))


def is_newer_version(latest: str, current: str) -> bool:
    """Return True strictly when parsed latest > parsed current."""
    return parse_version(latest) > parse_version(current)


def _is_allowed_download_url(url: str, allow_local_host: bool = False) -> bool:
    parsed = urlparse((url or "").strip())
    host = (parsed.hostname or "").lower()
    if allow_local_host and parsed.scheme in ("http", "https") and host in ("127.0.0.1", "localhost"):
        return True
    if parsed.scheme != "https":
        return False
    return any(host == h or host.endswith("." + h) for h in ALLOWED_DOWNLOAD_HOSTS)


def cleanup_stale_staged_exe(current_exe: Optional[str] = None) -> None:
    """Remove leftover '<exe>.new', '<exe>.old', and '<exe>.old.<pid>' files from prior updates."""
    exe = current_exe or (sys.executable if getattr(sys, "frozen", False) else "")
    if not exe:
        return
    abs_exe = os.path.abspath(exe)
    for candidate in (f"{abs_exe}.new", f"{abs_exe}.old"):
        try:
            if os.path.isfile(candidate):
                os.remove(candidate)
        except OSError:
            pass
    parent_dir = os.path.dirname(abs_exe) or "."
    old_prefix = f"{os.path.basename(abs_exe)}.old.".lower()
    try:
        for entry in os.listdir(parent_dir):
            if entry.lower().startswith(old_prefix):
                p = os.path.join(parent_dir, entry)
                if os.path.isfile(p):
                    try:
                        os.remove(p)
                    except OSError:
                        pass
    except OSError:
        pass


def check_for_update(
    current_version: str = __version__,
    timeout: float = 5.0,
    api_url: str = RELEASES_API_URL,
    allow_local_host: bool = False,
) -> Optional[UpdateInfo]:
    """Query GitHub Releases latest endpoint and return UpdateInfo if a newer BigWhite.exe exists."""
    try:
        req = urllib.request.Request(
            api_url,
            headers={
                "User-Agent": f"BigWhite/{current_version}",
                "Accept": "application/vnd.github+json",
            },
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if not isinstance(data, dict) or data.get("draft") or data.get("prerelease"):
            return None

        tag = str(data.get("tag_name") or "").strip()
        if not tag or not is_newer_version(tag, current_version):
            return None

        assets = data.get("assets") or []
        chosen = None
        for asset in assets:
            if str(asset.get("name") or "").strip().lower() == EXE_ASSET_NAME.lower():
                chosen = asset
                break
        if chosen is None:
            return None

        dl_url = str(chosen.get("browser_download_url") or "").strip()
        if not _is_allowed_download_url(dl_url, allow_local_host=allow_local_host):
            return None

        return UpdateInfo(
            current_version=current_version,
            latest_version=".".join(str(x) for x in parse_version(tag)),
            tag_name=tag,
            download_url=dl_url,
            asset_size=int(chosen.get("size") or 0),
            release_url=str(data.get("html_url") or f"https://github.com/{GITHUB_REPO}/releases/latest"),
            release_notes=str(data.get("body") or ""),
        )
    except Exception as exc:
        _log_updater(f"check_for_update error ({api_url}): {type(exc).__name__}: {exc}")
        return None


def download_update_binary(
    info: UpdateInfo,
    target_exe: str,
    progress_cb: Optional[Callable[[int, int], None]] = None,
    cancel_event: Optional[threading.Event] = None,
    timeout: float = 45.0,
    allow_local_host: bool = False,
) -> str:
    """Download update binary to '<target_exe>.new', verify PE MZ header & size, and return path."""
    if not _is_allowed_download_url(info.download_url, allow_local_host=allow_local_host):
        raise ValueError(f"Blocked untrusted download host: {info.download_url}")

    staged = f"{os.path.abspath(target_exe)}.new"
    os.makedirs(os.path.dirname(staged) or ".", exist_ok=True)
    req = urllib.request.Request(
        info.download_url,
        headers={"User-Agent": f"BigWhite/{info.current_version}"},
    )
    downloaded = 0
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp, open(staged, "wb") as fout:
            total = info.asset_size or int(resp.headers.get("Content-Length") or 0)
            while True:
                if cancel_event is not None and cancel_event.is_set():
                    raise InterruptedError("Update cancelled by user")
                chunk = resp.read(65536)
                if not chunk:
                    break
                fout.write(chunk)
                downloaded += len(chunk)
                if progress_cb is not None:
                    progress_cb(downloaded, total)

        if info.asset_size > 0 and downloaded != info.asset_size:
            raise ValueError(f"Incomplete update download ({downloaded} of {info.asset_size} bytes)")
        with open(staged, "rb") as fchk:
            magic = fchk.read(2)
        if magic != b"MZ":
            raise ValueError("Downloaded update binary is not a valid Windows executable (missing MZ header)")
        return staged
    except Exception:
        try:
            if os.path.isfile(staged):
                os.remove(staged)
        except OSError:
            pass
        raise


def build_windows_swap_script(
    pid: int,
    current_exe: str,
    staged_exe: str,
    extra_args: Sequence[str] = (),
) -> str:
    """Generate a self-deleting .cmd script that safely swaps a running/locked EXE and relaunches."""
    cur = os.path.abspath(current_exe)
    stg = os.path.abspath(staged_exe)
    cur_dir = os.path.dirname(cur) or "."
    old_exe = f"{cur}.old.{pid}"
    log_path = os.path.join(tempfile.gettempdir(), UPDATER_LOG_FILENAME)

    cur_b = _batch_escape(cur)
    stg_b = _batch_escape(stg)
    cur_dir_b = _batch_escape(cur_dir)
    old_b = _batch_escape(old_exe)
    log_b = _batch_escape(log_path)
    arg_str = _batch_escape(" ".join(subprocess.list2cmdline([str(a)]) for a in extra_args))
    launch_line = f'start "" /D "{cur_dir_b}" "{cur_b}" {arg_str}'.rstrip()

    return "\r\n".join([
        "@echo off",
        "chcp 65001 >nul",
        "setlocal",
        'set "_PYI_APPLICATION_HOME_DIR="',
        'set "_PYI_ARCHIVE_FILE="',
        'set "_PYI_PARENT_PROCESS_LEVEL="',
        'set "_PYI_SPLASH_IPC="',
        'set "_MEIPASS="',
        'set "_MEIPASS2="',
        'set "TCL_LIBRARY="',
        'set "TK_LIBRARY="',
        f"set {SKIP_UPDATE_ENV}=1",
        "ping -n 2 127.0.0.1 >nul",
        "set /a TRIES=0",
        ":direct_retry",
        f'move /Y "{stg_b}" "{cur_b}" >nul 2>&1',
        "if not errorlevel 1 goto relaunch",
        "set /a TRIES+=1",
        "if %TRIES% GEQ 4 goto aside_start",
        "ping -n 2 127.0.0.1 >nul",
        "goto direct_retry",
        ":aside_start",
        "set /a ATRIES=0",
        ":aside_retry",
        f'move /Y "{cur_b}" "{old_b}" >nul 2>&1',
        "if errorlevel 1 goto aside_wait",
        f'move /Y "{stg_b}" "{cur_b}" >nul 2>&1',
        "if not errorlevel 1 goto relaunch",
        f'move /Y "{old_b}" "{cur_b}" >nul 2>&1',
        ":aside_wait",
        "set /a ATRIES+=1",
        "if %ATRIES% GEQ 15 goto fail",
        "ping -n 2 127.0.0.1 >nul",
        "goto aside_retry",
        ":relaunch",
        f'del /F /Q "{old_b}" >nul 2>&1',
        f'>>"{log_b}" echo [%DATE% %TIME%] Swap succeeded for "{cur_b}"; relaunching.',
        launch_line,
        "goto cleanup",
        ":fail",
        f'>>"{log_b}" echo [%DATE% %TIME%] ERROR: Swap failed after retries for "{cur_b}" (staged="{stg_b}").',
        ":cleanup",
        'del /F /Q "%~f0" >nul 2>&1',
        "",
    ])


def launch_windows_swap_and_restart(
    staged_exe: str,
    current_exe: Optional[str] = None,
    extra_args: Sequence[str] = (),
) -> str:
    """Write swap .cmd to %TEMP% and launch detached with scrubbed env so current EXE can restart cleanly."""
    cur = os.path.abspath(current_exe or sys.executable)
    pid = os.getpid()
    cmd_path = os.path.join(tempfile.gettempdir(), f"bigwhite_update_{pid}.cmd")
    with open(cmd_path, "w", encoding="utf-8") as f:
        f.write(build_windows_swap_script(pid, cur, staged_exe, extra_args=extra_args))

    clean_env = build_clean_relaunch_env()
    cur_dir = os.path.dirname(cur) or None
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    subprocess.Popen(
        ["cmd.exe", "/c", cmd_path],
        env=clean_env,
        cwd=cur_dir,
        creationflags=flags,
        close_fds=True,
    )
    _log_updater(f"Launched swap script pid={pid} cur={cur} staged={staged_exe} cmd={cmd_path}")
    return cmd_path


def auto_update_on_startup(extra_args: Sequence[str] = ()) -> bool:
    """Check GitHub Releases when launched as a Windows frozen EXE; return True if restarting into update."""
    if sys.platform != "win32" or not getattr(sys, "frozen", False):
        return False

    cleanup_stale_staged_exe(sys.executable)
    if os.environ.get(SKIP_UPDATE_ENV) == "1":
        return False

    info = check_for_update(current_version=__version__, timeout=6.0)
    if info is None:
        return False

    # Quick permissions probe before spawning UI so read-only folders don't trap the user.
    probe = f"{sys.executable}.write_probe"
    try:
        with open(probe, "wb") as fp:
            fp.write(b"1")
        os.remove(probe)
    except OSError as exc:
        _log_updater(f"Startup update skipped (folder not writable for {sys.executable}): {exc}")
        return False

    import tkinter as tk
    from tkinter import ttk

    cancel_event = threading.Event()
    result: dict[str, object] = {"staged": "", "error": None}
    progress_state = {"done": 0, "total": info.asset_size}

    root = tk.Tk()
    root.title(f"BigWhite Updater — {info.tag_name}")
    root.configure(bg="#0b0f17")
    root.resizable(False, False)
    w, h = 420, 145
    sx = max(0, (root.winfo_screenwidth() - w) // 2)
    sy = max(0, (root.winfo_screenheight() - h) // 2)
    root.geometry(f"{w}x{h}+{sx}+{sy}")

    style = ttk.Style()
    try:
        style.theme_use("clam")
    except Exception:
        pass
    style.configure("BW.Horizontal.TProgressbar", troughcolor="#161e2e", background="#58a6ff", bordercolor="#2a354d")

    lbl = tk.Label(
        root,
        text=f"Updating BigWhite v{info.current_version} -> {info.tag_name}...",
        bg="#0b0f17",
        fg="#e6edf7",
        font=("Segoe UI", 10, "bold"),
    )
    lbl.pack(pady=(16, 8), padx=16, anchor="w")

    pbar = ttk.Progressbar(root, style="BW.Horizontal.TProgressbar", maximum=100.0, length=388)
    pbar.pack(padx=16)

    sub_lbl = tk.Label(
        root,
        text="Connecting to GitHub Releases...",
        bg="#0b0f17",
        fg="#8f9bb3",
        font=("Segoe UI", 9),
    )
    sub_lbl.pack(pady=(6, 8), padx=16, anchor="w")

    def on_skip() -> None:
        cancel_event.set()
        root.destroy()

    skip_btn = tk.Button(
        root,
        text="Skip Update",
        command=on_skip,
        bg="#212b40",
        fg="#e6edf7",
        relief="flat",
        padx=12,
        pady=3,
    )
    skip_btn.pack(padx=16, anchor="e")
    root.protocol("WM_DELETE_WINDOW", on_skip)

    done_flag = threading.Event()

    def _on_prog(done_b: int, tot_b: int) -> None:
        progress_state["done"] = done_b
        progress_state["total"] = tot_b

    def _worker() -> None:
        try:
            result["staged"] = download_update_binary(
                info,
                sys.executable,
                progress_cb=_on_prog,
                cancel_event=cancel_event,
            )
        except Exception as exc:
            result["error"] = exc
        finally:
            done_flag.set()

    def _poll() -> None:
        d = progress_state["done"]
        t = progress_state["total"]
        if t > 0:
            pct = min(100.0, 100.0 * d / t)
            pbar["value"] = pct
            sub_lbl.config(text=f"Downloading {d / (1024*1024):.1f} / {t / (1024*1024):.1f} MB ({pct:.0f}%)")
        if done_flag.is_set():
            root.destroy()
            return
        root.after(60, _poll)

    threading.Thread(target=_worker, daemon=True).start()
    root.after(60, _poll)
    root.mainloop()

    staged = str(result.get("staged") or "")
    if cancel_event.is_set() or result.get("error") is not None or not staged or not os.path.isfile(staged):
        if result.get("error") is not None:
            _log_updater(f"Startup download failed for {info.tag_name}: {result.get('error')}")
        cleanup_stale_staged_exe(sys.executable)
        return False

    try:
        launch_windows_swap_and_restart(staged, current_exe=sys.executable, extra_args=extra_args)
        return True
    except Exception as exc:
        _log_updater(f"Startup swap launch failed: {type(exc).__name__}: {exc}")
        cleanup_stale_staged_exe(sys.executable)
        return False
