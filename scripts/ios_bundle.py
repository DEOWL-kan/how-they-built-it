#!/usr/bin/env python3
"""What an iOS app bundle is made of — the iOS counterpart of apk_assets.py plus
the manifest read, for the one legitimate place an iOS bundle is readable without
a jailbreak: an iPhone app the user installed on an Apple Silicon Mac.

    ios_bundle.py "/Applications/Some App.app"      # Mac copy of an iPhone app
    ios_bundle.py path/to/Payload/Y.app             # any .app directory

Reads plain files only: composition by type, Info.plist (URL schemes, queried
schemes, ATS, background modes, permission strings), privacy manifests, embedded
frameworks / bundles / extensions, and each Mach-O's FairPlay range. It never reads
Wrapper/iTunesMetadata.plist (purchaser details) and never touches encrypted bytes.

⚠️ The Mac copy is thinned by the store for ONE device class. Measured on two apps:
   one got iPad assets ("idiom 2"), the other iPhone ("idiom 1"). Read the thinning
   line before treating asset sizes or layout as the iPhone build's.
⚠️ A privacy manifest is the developer's declaration, not observed behaviour; a
   framework or .bundle name hints at a vendor, it does not prove which feature uses it.

stdlib only (plistlib reads binary plists). `xcrun assetutil` is used when present.
"""
import argparse
import collections
import json
import os
import plistlib
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from feature_probe import is_macho, macho_encryption_from_file, resolve_app  # noqa: E402

KINDS = [
    ("image", (".png", ".jpg", ".jpeg", ".webp", ".heic", ".gif", ".pdf", ".svg")),
    ("asset catalog", (".car",)),
    ("video", (".mp4", ".mov", ".m4v")),
    ("audio", (".mp3", ".wav", ".m4a", ".caf", ".aac")),
    ("font", (".ttf", ".otf", ".ttc")),
    ("interface (nib/storyboard)", (".nib", ".storyboardc")),
    ("ml model", (".mlmodelc", ".mnn", ".tnnmodel", ".tflite", ".onnx")),
    ("H5", (".js", ".mjs", ".html", ".htm", ".css")),
    ("json", (".json",)),
]


def kind_of(name, full):
    low = name.lower()
    for kind, exts in KINDS:
        if low.endswith(exts):
            if kind == "json" and _is_lottie(full):
                return "lottie (json)"
            return kind
    return "other"


def _is_lottie(path):
    try:
        with open(path, "rb") as f:
            head = f.read(4096)
        return b'"layers"' in head and b'"v"' in head
    except OSError:
        return False


def read_plist(path):
    try:
        with open(path, "rb") as f:
            return plistlib.load(f)
    except (OSError, plistlib.InvalidFileException, ValueError):
        return None


def inventory(app):
    kinds = collections.defaultdict(lambda: [0, 0])
    largest, machos, privacy = [], [], []
    for folder, dirs, files in os.walk(app):
        if "SC_Info" in dirs:
            dirs.remove("SC_Info")
        dirs.sort()
        # .storyboardc / .mlmodelc are directories; count them once as a unit.
        for d in list(dirs):
            if d.lower().endswith((".storyboardc", ".mlmodelc")):
                size = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(os.path.join(folder, d))
                           for f in fs if not os.path.islink(os.path.join(r, f)))
                k = kind_of(d, os.path.join(folder, d))
                kinds[k][0] += 1
                kinds[k][1] += size
                dirs.remove(d)
        for name in sorted(files):
            full = os.path.join(folder, name)
            if os.path.islink(full) or not os.path.isfile(full):
                continue
            rel = os.path.relpath(full, app)
            size = os.path.getsize(full)
            if name == "PrivacyInfo.xcprivacy":
                privacy.append(rel)
            with open(full, "rb") as f:
                head = f.read(8)
            if is_macho(head):
                machos.append((rel, size, macho_encryption_from_file(full)))
                continue
            k = kind_of(name, full)
            kinds[k][0] += 1
            kinds[k][1] += size
            largest.append((size, rel))
    return kinds, sorted(largest, reverse=True)[:10], machos, privacy


def assetutil_names(car):
    tool = shutil.which("xcrun") and "xcrun"
    if not tool:
        return None
    try:
        out = subprocess.run(["xcrun", "assetutil", "--info", car], capture_output=True, timeout=60)
        if out.returncode != 0 or not out.stdout:
            return None
        rows = json.loads(out.stdout)
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return None
    names = [r.get("Name") for r in rows if isinstance(r, dict) and r.get("Name")]
    thinning = next((r.get("ThinningParameters") for r in rows if isinstance(r, dict)
                     and r.get("ThinningParameters")), None)
    return len(set(names)), thinning


def parse_idiom(thin):
    m = re.search(r"<idiom\s+(\d+)>", thin or "")
    return {"1": "iPhone", "2": "iPad"}.get(m.group(1), "unknown") if m else "unknown"


def inspect(path):
    app, wrapped = resolve_app(path)
    info = read_plist(os.path.join(app, "Info.plist"))
    if not isinstance(info, dict) or not info.get("CFBundleExecutable"):
        raise ValueError(f"{app}: no Info.plist with CFBundleExecutable — not an iOS app bundle")
    exe = os.path.join(app, info["CFBundleExecutable"])
    with open(exe, "rb") as f:
        if not is_macho(f.read(8)):
            raise ValueError(f"{exe}: not a Mach-O — not an iOS app bundle")

    kinds, largest, machos, privacy = inventory(app)
    cars = [os.path.join(r, f) for r, _, fs in os.walk(app) for f in fs if f.endswith(".car")]
    car_total, car_thin = (0, None) if cars else (None, None)
    if cars:
        for car in cars:
            got = assetutil_names(car)
            if got is None:
                car_total = None
                break
            car_total += got[0]
            car_thin = car_thin or got[1]
    bundles = sorted({os.path.relpath(os.path.join(r, d), app) for r, ds, _ in os.walk(app) for d in ds
                      if d.endswith(".bundle")})
    appex = sorted(d for d in os.listdir(os.path.join(app, "PlugIns"))) if os.path.isdir(
        os.path.join(app, "PlugIns")) else []
    schemes = [s for t in info.get("CFBundleURLTypes", []) if isinstance(t, dict)
               for s in t.get("CFBundleURLSchemes", [])]
    queried = info.get("LSApplicationQueriesSchemes", [])
    usage = sorted(k for k in info if k.startswith("NS") and k.endswith("UsageDescription"))
    privacy_rows = []
    for rel in privacy:
        p = read_plist(os.path.join(app, rel)) or {}
        privacy_rows.append({
            "file": rel,
            "tracking": p.get("NSPrivacyTracking"),
            "tracking_domains": p.get("NSPrivacyTrackingDomains") or [],
            "collected_types": [t.get("NSPrivacyCollectedDataType", "?").replace("NSPrivacyCollectedDataType", "")
                                for t in p.get("NSPrivacyCollectedDataTypes", []) if isinstance(t, dict)],
            "required_reason_apis": [t.get("NSPrivacyAccessedAPIType", "?").replace("NSPrivacyAccessedAPICategory", "")
                                     for t in p.get("NSPrivacyAccessedAPITypes", []) if isinstance(t, dict)],
        })
    return {
        "tool": "ios_bundle",
        "bundle_id": info.get("CFBundleIdentifier"),
        "version": info.get("CFBundleShortVersionString"),
        "build": info.get("CFBundleVersion"),
        "min_ios": info.get("MinimumOSVersion"),
        "bundle": app,
        "mac_wrapped": wrapped,
        "composition": {k: {"count": n, "size_bytes": s}
                        for k, (n, s) in sorted(kinds.items(), key=lambda kv: -kv[1][1])},
        "largest": [{"path": rel, "size_bytes": s} for s, rel in largest],
        "asset_catalogs": {"count": len(cars), "asset_names": car_total,
                           "thinned_idiom": parse_idiom(car_thin) if car_thin else None,
                           "thinning_raw": car_thin},
        "machos": [{"path": rel, "size_bytes": size,
                    "encryption": [{"offset": o, "size": n, "cryptid": cid} for o, n, cid in enc]}
                   for rel, size, enc in sorted(machos)],
        "resource_bundles": [os.path.basename(b) for b in bundles],
        "extensions": appex,
        "url_schemes": schemes,
        "queried_schemes": queried,
        "background_modes": info.get("UIBackgroundModes") or [],
        "ats": info.get("NSAppTransportSecurity"),
        "permissions": [k[2:-16] for k in usage],
        "privacy_manifests": privacy_rows,
    }


def report(path, as_json=False):
    data = inspect(path)
    if as_json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return

    print(f"# {data['bundle_id']}  {data['version']} "
          f"({data['build']})  min iOS {data['min_ios']}")
    print(f"  bundle: {data['bundle']}")
    if data["mac_wrapped"]:
        print("  ⚠️  Mac copy of an iPhone app: thinned for one device class — see the thinning line")
        print("      (idiom 1 = iPhone, 2 = iPad) before calling sizes or layout the iPhone build's.")

    print("\n## Composition")
    for kind, row in data["composition"].items():
        print(f"  {row['size_bytes'] / 1048576:8.1f} MB  {row['count']:6d}  {kind}")
    print("  largest:")
    for row in data["largest"]:
        print(f"  {row['size_bytes'] / 1048576:8.1f} MB  {row['path']}")

    ac = data["asset_catalogs"]
    if ac["count"]:
        if ac["asset_names"] is None:
            print(f"  {ac['count']} Assets.car — not read (needs `xcrun assetutil`, macOS with Xcode tools)")
        else:
            print(f"  {ac['count']} Assets.car, {ac['asset_names']} asset names (xcrun assetutil --info)")
            if ac["thinning_raw"]:
                print(f"  thinned for: {ac['thinned_idiom']}  ({ac['thinning_raw'][:90]}…)")

    print("\n## Code and frameworks")
    for m in data["machos"]:
        state = ", ".join(f"cryptid {e['cryptid']} ({e['size']} bytes @ {e['offset']})"
                          for e in m["encryption"]) or "no encryption info"
        print(f"  {m['size_bytes'] / 1048576:8.1f} MB  {m['path']}   [{state}]")
    print("  ⛔ Encrypted ranges are never read. feature_probe.py skips those ranges on disk")
    print("     when scanning libraries, hosts and keywords.")
    if data["resource_bundles"]:
        print(f"  {len(data['resource_bundles'])} resource bundles (SDK names are hints, not proof):")
        print("    " + ", ".join(data["resource_bundles"][:40])
              + (" …" if len(data["resource_bundles"]) > 40 else ""))
    if data["extensions"]:
        print(f"  extensions: {', '.join(data['extensions'])}")

    print("\n## Info.plist — declared capabilities")
    print(f"  URL schemes ({len(data['url_schemes'])}): {', '.join(data['url_schemes'][:20])}")
    print(f"  queries other apps ({len(data['queried_schemes'])}): {', '.join(data['queried_schemes'][:30])}")
    print(f"  background modes: {', '.join(data['background_modes']) or 'none'}")
    print(f"  ATS: {json.dumps(data['ats'], ensure_ascii=False) if data['ats'] else 'default'}")
    print(f"  permission strings ({len(data['permissions'])}): {', '.join(data['permissions'])}")

    print("\n## Privacy manifests — the developer's declarations, not observed behaviour")
    if not data["privacy_manifests"]:
        print("  none found")
    for p in data["privacy_manifests"]:
        print(f"  {p['file']}: tracking={p['tracking']}")
        if p["tracking_domains"]:
            print(f"    tracking domains: {', '.join(p['tracking_domains'])}")
        if p["collected_types"]:
            print(f"    collects: {', '.join(p['collected_types'])}")
        if p["required_reason_apis"]:
            print(f"    required-reason APIs: {', '.join(p['required_reason_apis'])}")

    print("\n## Before any of this becomes a claim")
    print("  All of it is [package]: it proves what shipped in this bundle, not what runs.")
    print("  Screen recording: QuickTime over USB or the app running on this Mac, then frame_diff.py.")
    print("  UI built with nibs/storyboards: REA decode-interface-builder (references/rea.md).")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("app", help="/Applications/X.app (iPhone app on a Mac) or a .app directory")
    ap.add_argument("--json", action="store_true", help="print machine-readable JSON summary instead of text")
    a = ap.parse_args()
    try:
        report(a.app, as_json=a.json)
    except (OSError, ValueError) as e:
        sys.exit(f"ios_bundle failed: {e}")


if __name__ == "__main__":
    main()
