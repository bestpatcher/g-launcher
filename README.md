# $G Launcher

Recovered source for the launcher (your original project folder was gone —
this was rebuilt by extracting `_G_Launcher.exe` with PyInstaller's own
unpacker and reconstructing `app.py` from its bytecode, byte for byte in
logic). `ui.html` is untouched except for the new toast popup.

## What's in this build

1. **`$GMT.exe` swapped.** `bundled/$GMT.exe` ("$G Discord Client" in the
   menu) is the file from `Updated_G_Launcher.exe` you uploaded, not the
   stale one baked into the old `_G_Launcher.exe`.
2. **Auto-updater (direct from GitHub).** On launch, the app quietly checks
   the latest GitHub Release on `UPDATE_REPO` (default `bestpatcher/g-launcher`,
   set near the top of `app.py`). If its tag is a newer version than
   `__version__`, it downloads the attached `.exe`, swaps it in for the
   running one (same rename-then-replace trick your dc-client/Equilotl
   installer uses on itself) and relaunches — so anyone who already has
   `G_Launcher.exe` gets the update automatically next time they open it, no
   redownload link to hand out. **`UPDATE_REPO` must be a PUBLIC repo** so the
   unauthenticated check works on end-user machines. No server involved.
3. **Contact popup.** Right after a key is accepted, a toast fades in at the
   bottom: *"Questions or anything business-related? Contact @adzjhf"* — 5
   seconds, then fades out. (`showToast(msg, ms)` in `ui.html`; the updater
   reuses it for "Updating to vX…" too.)
4. **App icon.** `app.ico` (your `$G` logo, pulled from `ui.html`) is now
   embedded via `--icon` in `build.bat`, so the exe shows the logo in
   Explorer instead of the generic icon.

## Building

On Windows, with **python.org** Python 3.12 on PATH (NOT Microsoft Store
Python — that causes a launch-time "ordinal could not be located" crash):

```
build.bat
```

Output: `dist\G_Launcher.exe`.

### If the exe crashes on launch ("ordinal … not found")

That's a native DLL-load failure before Python even starts — usually Store
Python, or a stale DLL on your system PATH shadowing a bundled one. Run
`diagnose.bat` once: it prints which Python you're using and builds a *folder*
version that names the actual DLL in the error, instead of blaming the exe.

## Shipping an update (so existing installs auto-update)

Driven entirely by GitHub Releases — nothing else to host:

1. **One-time:** create a **public** repo `bestpatcher/g-launcher` on GitHub
   and push this folder to it. (If you name it something else, change
   `UPDATE_REPO` at the top of `app.py` to match.)
2. Bump `__version__` in `app.py` (e.g. `"2.1.0"` → `"2.2.0"`).
3. Run `build.bat`.
4. Create a GitHub **Release** on that repo, tagged to match (`v2.2.0`), and
   attach `dist\G_Launcher.exe` as a release asset.
5. Done. Every launcher already out there sees the newer release on its next
   launch, downloads it, swaps itself out, and relaunches.

> Note: there's also an open PR on `gmt-license-api`
> ([#1](https://github.com/bestpatcher/gmt-license-api/pull/1)) that added a
> server-side `/v1/launcher-version` endpoint — that was for the *other*
> approach (private repo through your server). Since this build checks GitHub
> directly, you don't need that endpoint; you can close the PR, or merge it
> and ignore it. It's harmless either way.

## Files

- `app.py` — backend: license validation (unchanged), app launching
  (unchanged), auto-updater (new, checks GitHub directly).
- `ui.html` — the UI (unchanged except the toast popup).
- `app.ico` — the `$G` logo as a multi-size icon.
- `bundled/` — the 5 apps the menu opens. `$GMT.exe` is the one you updated;
  the other 4 are carried over from the last known build.
- `build.bat` — normal onefile build.
- `diagnose.bat` — one-time troubleshooting build (folder, verbose error).
- `requirements.txt` — pywebview / pythonnet / pyinstaller.
