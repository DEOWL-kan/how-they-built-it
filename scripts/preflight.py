#!/usr/bin/env python3
"""Say up front what is missing, instead of failing at step four.

Checks the three external tools this skill needs and whether a device is attached.
Exit code 0 = everything needed for an App teardown is present; 1 = something is
missing (the printed lines say what and how to install it).

    python3 scripts/preflight.py
"""
import platform
import argparse
import os
import shutil
import subprocess
import sys

HINTS = {
    "Darwin":  {"ffmpeg": "brew install ffmpeg",
                "adb":    "brew install --cask android-platform-tools",
                "aapt":   "brew install --cask android-commandlinetools"},
    "Linux":   {"ffmpeg": "sudo apt install ffmpeg",
                "adb":    "sudo apt install adb",
                "aapt":   "sdkmanager 'build-tools;34.0.0'"},
    "Windows": {"ffmpeg": "winget install Gyan.FFmpeg",
                "adb":    "winget install Google.PlatformTools",
                "aapt":   "Android SDK build-tools"},
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--web", action="store_true", help="Check optional Chromium backend without touching adb")
    mode.add_argument("--android-static", action="store_true", help="Check optional static tools without a device")
    mode.add_argument("--ios", action="store_true", help="Check Mac iOS bundle inspection tools without adb")
    args = parser.parse_args()
    if args.ios:
        os_name, arch = platform.system(), platform.machine()
        print(f"# preflight --ios ({os_name} {arch}, python {platform.python_version()})")
        if os_name != "Darwin":
            print("  note     Mac-installed iPhone app route requires Apple Silicon macOS;")
            print("           recording/pixel analysis (frame_diff.py / image_probe.py) still works with ffmpeg.")
        elif arch != "arm64":
            print("  note     Intel Mac cannot install iPhone apps from the Mac App Store.")
        else:
            print("  ok       host     Apple Silicon macOS (Mac-installed iPhone apps readable)")
        for tool in ("ffmpeg", "ffprobe", "xcrun", "rea"):
            p = shutil.which(tool)
            print(f"  {'ok      ' if p else 'optional'} {tool:<8} {p or 'unavailable'}")
        return 0
    if args.android_static:
        for tool in ("apkanalyzer", "jadx", "java", "rea"):
            print("{}: {}".format(tool, shutil.which(tool) or "unavailable (optional)"))
        print("Core ZIP inventory remains available; no device was contacted.")
        return 0
    if args.web:
        node = shutil.which("node")
        if not node:
            print("MISSING node; install optional Web runtime explicitly (references/web.md)")
            return 1
        capture = os.path.join(os.path.dirname(__file__), "..", "tools", "web-capture", "capture.mjs")
        try:
            result = subprocess.run([node, capture, "--check"], timeout=45)
            return result.returncode
        except (OSError, subprocess.TimeoutExpired) as exc:
            print("Web backend unavailable: " + type(exc).__name__)
            return 1
    os_name = platform.system()
    hints = HINTS.get(os_name, {})
    missing = []

    print(f"# preflight ({os_name}, python {platform.python_version()})")
    for tool, key in (("ffmpeg", "ffmpeg"), ("ffprobe", "ffmpeg"), ("adb", "adb")):
        path = shutil.which(tool)
        if path:
            print(f"  ok       {tool:<8} {path}")
        else:
            missing.append(tool)
            print(f"  MISSING  {tool:<8} -> {hints.get(key, 'install ' + tool + ' and put it on PATH')}")

    # Optional: only needed to check that a downloaded package is the version the
    # store actually ships. Not required for a teardown of an installed app.
    aapt = shutil.which("aapt") or shutil.which("aapt2")
    if aapt:
        print(f"  ok       aapt     {aapt}  (version check for downloaded packages)")
    else:
        print(f"  absent   aapt     {hints.get('aapt', 'part of Android SDK build-tools')}")
        print("                    only needed to verify a DOWNLOADED package's versionCode;")
        print("                    pulling from the device does not need it")

    device_attached = False
    if "adb" not in missing:
        proc = subprocess.run(["adb", "devices"], capture_output=True, text=True)
        if proc.returncode != 0:
            print(f"  error    adb      `adb devices` exited {proc.returncode}: {proc.stderr.strip()}")
        else:
            devices = [l.split()[0] for l in proc.stdout.splitlines()[1:] if l.strip().endswith("device")]
            if devices:
                device_attached = True
                print(f"  ok       device   {len(devices)} attached")
            else:
                print("  none     device   no Android device in `adb devices` — recording, screenshots")
                print("                    and package pulls need one; image_probe.py still works without")

    if missing:
        print("\n  Not ready for an App teardown. Web teardowns only need a browser tool")
        print("  (see references/web.md); image_probe.py needs ffmpeg only.")
        sys.exit(1)
    if device_attached:
        print("\n  ready (tools + Android device).")
    else:
        print("\n  tools ready, no Android device attached — static, web, and recording analysis work;")
        print("  connect a device for live Android capture.")


if __name__ == "__main__":
    sys.exit(main())
