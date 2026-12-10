"""
$G Launcher (webview edition)
Renders ui.html (the exact design) in a borderless WebView2 window, with this
Python backend doing the license check and launching your bundled apps.

Deps: pywebview  (Windows uses the built-in Edge WebView2 runtime)

Recovered + extended build. Adds:
  - a silent background auto-updater (checks UPDATE_ENDPOINT, self-replaces
    the running .exe, relaunches) so people who already have this .exe
    downloaded pick up new builds without redownloading manually.
  - a cleanup pass for the ".old" file a previous self-update leaves behind.

Bump __version__ on every build you intend to ship as an update, then publish
a GitHub Release on UPDATE_REPO (below) tagged to match (see README.md). The
app checks that repo's latest release directly on GitHub and compares it
against __version__ — no server in the loop. UPDATE_REPO must be PUBLIC so the
unauthenticated check works on end-user machines.
"""
import os
import sys
import json
import time
import ctypes
import hashlib
import threading
import subprocess
import urllib.request
import urllib.error

import webview

__version__ = "2.1.0"

DEV_KEY_HASH = "ade91c60911e9162704edaf07f678c8a82803be5edbb4231461001966f047888"
LOCKED_FILES = {"WhitelistDiscordClient.exe"}

LICENSE_ENDPOINT = "https://gmt-license-api-1.onrender.com/v1/validate"
KEY_FIELD = "license_key"
OK_JSON_KEYS = ("valid", "ok", "success", "active")
REJECT_MARKERS = ("reject", "invalid", "not found", "expired", "denied", "false")
REQUEST_TIMEOUT = 12

# PUBLIC GitHub repo whose latest Release is the source of truth for updates.
UPDATE_REPO = "bestpatcher/g-launcher"
UPDATE_ENDPOINT = "https://api.github.com/repos/%s/releases/latest" % UPDATE_REPO
UPDATE_CHECK_TIMEOUT = 8


def _is_dev_key(key):
    return hashlib.sha256((key or "").strip().encode()).hexdigest() == DEV_KEY_HASH


def res(name):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


def machine_guid():
    try:
        import winreg
        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            "SOFTWARE\\Microsoft\\Cryptography",
            0,
            winreg.KEY_READ | winreg.KEY_WOW64_64KEY,
        ) as k:
            return str(winreg.QueryValueEx(k, "MachineGuid")[0])
    except Exception:
        return "unknown-machine"


def validate_key(key):
    key = (key or "").strip()
    if not key:
        return {"ok": False, "message": "Enter your license key."}

    guid = machine_guid()
    payload = json.dumps(
        {
            KEY_FIELD: key,
            "device_id": guid,
            "deviceId": guid,
            "device": guid,
            "device_guid": guid,
            "machine_guid": guid,
            "machine_id": guid,
            "hwid": guid,
        }
    ).encode()
    req = urllib.request.Request(
        LICENSE_ENDPOINT,
        data=payload,
        method="POST",
        headers={"Content-Type": "application/json", "User-Agent": "GLauncher/2.0"},
    )

    status, body = 0, ""
    try:
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as r:
            status, body = r.getcode(), r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        status = e.code
        try:
            body = e.read().decode("utf-8", "replace")
        except Exception:
            body = ""
    except urllib.error.URLError:
        return {"ok": False, "message": "Can't reach the license server (are you online?)."}
    except Exception:
        return {"ok": False, "message": "Validation failed. Try again."}

    data = {}
    try:
        parsed = json.loads(body)
        if isinstance(parsed, dict):
            data = parsed
    except Exception:
        pass

    def is_true(v):
        return v is True or (
            isinstance(v, str) and v.strip().lower() in ("true", "valid", "active", "ok", "success", "1")
        )

    if status == 200:
        ok = (
            any(is_true(data.get(k)) for k in OK_JSON_KEYS)
            or (not data)
            or (not any(m in body.lower() for m in REJECT_MARKERS))
        )
    else:
        ok = False

    if ok:
        return {"ok": True, "message": "Key accepted."}

    reason = ""
    for k in ("message", "error", "msg", "detail", "reason", "status"):
        v = data.get(k)
        if isinstance(v, str) and v.strip():
            reason = v.strip()
            break
    if not reason:
        reason = body.strip()[:150] or f"HTTP {status}"
    return {"ok": False, "message": "Rejected — server: " + reason}


def launch_app(file, admin):
    path = res(file)
    if not os.path.exists(path):
        return {"ok": False, "message": file + " not found in bundle."}

    if admin and os.name == "nt":
        rc = ctypes.windll.shell32.ShellExecuteW(None, "runas", path, None, os.path.dirname(path), 1)
        if rc > 32:
            return {"ok": True, "message": "Opening…"}
        return {"ok": False, "message": "Launch cancelled."}

    try:
        if os.name == "nt":
            os.startfile(path)
        else:
            subprocess.Popen([path], cwd=os.path.dirname(path))
        return {"ok": True, "message": "Opening…"}
    except Exception:
        return {"ok": False, "message": "Couldn't open it."}


# --- auto-updater ------------------------------------------------------
def _parse_version(v):
    parts = []
    for p in str(v).strip().lstrip("vV").split("."):
        digits = "".join(ch for ch in p if ch.isdigit())
        parts.append(int(digits) if digits else 0)
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts)


def check_for_update():
    """Reads UPDATE_REPO's latest GitHub Release directly (no auth; repo must be public)."""
    try:
        req = urllib.request.Request(
            UPDATE_ENDPOINT,
            headers={
                "User-Agent": "GLauncher/" + __version__,
                "Accept": "application/vnd.github+json",
            },
        )
        with urllib.request.urlopen(req, timeout=UPDATE_CHECK_TIMEOUT) as r:
            rel = json.loads(r.read().decode("utf-8", "replace"))

        remote_v = str(rel.get("tag_name", "")).strip().lstrip("vV")
        url = ""
        for asset in rel.get("assets", []) or []:
            name = str(asset.get("name", ""))
            if name.lower().endswith(".exe"):
                url = str(asset.get("browser_download_url", "")).strip()
                break

        if remote_v and url and _parse_version(remote_v) > _parse_version(__version__):
            return {"version": remote_v, "url": url, "notes": rel.get("body", "")}
    except Exception:
        pass
    return None


def cleanup_old_exe():
    """Removes a leftover .old file from a previous self-update."""
    if not getattr(sys, "frozen", False):
        return
    old_path = os.path.abspath(sys.executable) + ".old"
    for _ in range(10):
        try:
            os.remove(old_path)
            return
        except FileNotFoundError:
            return
        except Exception:
            time.sleep(1)


def apply_update(url):
    """Downloads the new build and swaps it in for the running exe, then relaunches."""
    if not getattr(sys, "frozen", False):
        return False  # only self-update the packaged exe, never a dev run

    own_path = os.path.abspath(sys.executable)
    own_dir = os.path.dirname(own_path)
    tmp_path = os.path.join(own_dir, ".g_launcher_update.tmp")

    req = urllib.request.Request(url, headers={"User-Agent": "GLauncher/" + __version__})
    with urllib.request.urlopen(req, timeout=180) as r, open(tmp_path, "wb") as f:
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            f.write(chunk)

    try:
        os.remove(own_path)  # usually blocked while running; falls through to rename
    except Exception:
        try:
            os.rename(own_path, own_path + ".old")
        except Exception:
            try:
                os.remove(tmp_path)
            except Exception:
                pass
            return False

    os.rename(tmp_path, own_path)
    try:
        subprocess.Popen([own_path], cwd=own_dir)
    except Exception:
        return False
    return True


def _update_worker():
    info = check_for_update()
    if not info:
        return
    try:
        if window:
            safe_msg = ("Updating to v" + info["version"]).replace("'", "")
            window.evaluate_js("window.__showToast && window.__showToast('%s')" % safe_msg)
    except Exception:
        pass
    time.sleep(1.2)
    if apply_update(info["url"]):
        os._exit(0)


# --- webview app ---------------------------------------------------------
window = None


class Api:
    def __init__(self):
        self.user_key = ""

    def validate(self, key):
        r = validate_key(key)
        if r.get("ok"):
            self.user_key = (key or "").strip()
            r["dev"] = _is_dev_key(self.user_key)
        return r

    def launch(self, file, admin, locked=False):
        if (locked or file in LOCKED_FILES) and not _is_dev_key(self.user_key):
            return {"ok": False, "message": "Only the developer license can launch this."}
        return launch_app(file, admin)

    def minimize(self):
        try:
            window.minimize()
        except Exception:
            pass

    def close(self):
        try:
            window.destroy()
        except Exception:
            pass


def main():
    global window
    cleanup_old_exe()

    window = webview.create_window(
        "$G Launcher",
        res("ui.html"),
        js_api=Api(),
        width=1000,
        height=640,
        frameless=True,
        easy_drag=True,
        resizable=False,
        background_color="#0b0b0d",
    )
    threading.Thread(target=_update_worker, daemon=True).start()
    webview.start()


if __name__ == "__main__":
    main()
