#!/usr/bin/env python3
"""List an APK's asset inventory so you can tell what a screen is actually made of.

The single most useful question this answers: is that beautiful animated
background a video, a frame sequence, a Lottie file, or just a handful of JPEGs
being cross-faded? You cannot tell from the running app. You can tell instantly
from the asset list.

The second most useful thing it does is warn you about the trap that costs the
most rework: assets named `onboarding_*` belong to the ONBOARDING flow, not the
login screen. Attributing one to the other produces a confident, wrong
recommendation. This script separates them and says so out loud.

stdlib-only (uses `zipfile`). No APK is modified; nothing is extracted unless
you pass --extract.

Usage:
    apk_assets.py app.apk                      # inventory + screen grouping
    apk_assets.py app.apk --screen login       # focus one screen
    apk_assets.py app.apk --min-kb 100         # only the heavyweights
    apk_assets.py app.apk --extract login bg   # extract matching files to ./out
"""
import argparse
import json
import os
import re
import zipfile
from collections import defaultdict

REPO = os.path.realpath(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

VIDEO = {".mp4", ".webm", ".mov", ".mkv"}
IMAGE = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".avif"}
VECTOR = {".svg", ".xml"}
ANIM = {".json", ".riv", ".lottie", ".svga", ".pag"}
FONT = {".ttf", ".otf", ".woff", ".woff2"}

# Screen buckets. Order matters — first match wins, so the more specific
# patterns sit above the generic ones.
#
# Short tokens need boundaries. A bare `ble` matches `drawable`, `variable`,
# `double` and `cable` — measured across six shipping apps, every single one
# put junk in the `device` bucket that way, and on a native Android app the
# whole `res/drawable/` tree (1976 of 2886 assets in one case) qualifies.
# `(?<![a-z])` costs nothing and removes all of it.
SCREENS = [
    ("onboarding", r"onboard|intro|tutorial|walkthrough|guide|coach"),
    ("login",      r"login|signin|sign_in|sign-in|auth(?!or)|register|signup|sign_up"),
    ("paywall",    r"paywall|subscri|premium|upgrade|purchase|pricing|billing"),
    ("splash",     r"splash|launch|startup"),
    ("empty",      r"empty|placeholder|nodata|no_data"),
    ("device",     r"device|hardware|bluetooth|(?<![a-z])ble(?![a-z])|(?<![a-z])pair"),
]


def classify_ext(name):
    ext = os.path.splitext(name)[1].lower()
    if ext in VIDEO:
        return "video"
    if ext in IMAGE:
        return "image"
    if ext in ANIM:
        return "anim/json"
    if ext in VECTOR:
        return "vector"
    if ext in FONT:
        return "font"
    return None


def classify_screen(name, kind=None):
    # Fonts are app-wide, never screen-specific. They only ever land in a bucket
    # by accident (InterVariable.ttf -> `device`) and crowd out what you wanted.
    if kind == "font":
        return None
    low = name.lower()
    for screen, pat in SCREENS:
        if re.search(pat, low):
            return screen
    return None


def human(n):
    return f"{n/1024:.0f} KB" if n < 1024 * 1024 else f"{n/1024/1024:.1f} MB"


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("apks", nargs="+", help="one or more APK paths (base.apk plus splits)")
    ap.add_argument("--min-kb", type=float, default=20, help="ignore entries below this (default 20)")
    ap.add_argument("--screen", help="only show this screen bucket")
    ap.add_argument("--extract", nargs="+", metavar="TERM",
                    help="extract entries whose path contains ALL these terms")
    ap.add_argument("--out", help="extract destination (must be outside this repo)")
    ap.add_argument("--top", type=int, default=14, help="entries per bucket (default 14)")
    ap.add_argument("--json", action="store_true", help="print machine-readable JSON summary instead of text")
    a = ap.parse_args()

    for apk in a.apks:
        if not zipfile.is_zipfile(apk):
            raise SystemExit(f"{apk} is not a zip/apk")

    if a.extract:
        if not a.out:
            raise SystemExit("--extract requires --out <dir outside this repo>")
        out_real = os.path.realpath(a.out)
        if os.path.commonpath([out_real, REPO]) == REPO:
            raise SystemExit(f"refusing to extract competitor assets inside the repo ({REPO})")
        terms = [t.lower() for t in a.extract]
        os.makedirs(out_real, exist_ok=True)
        used = set()
        extracted = 0
        for apk in a.apks:
            with zipfile.ZipFile(apk) as z:
                hits = [i for i in z.infolist()
                        if all(t in i.filename.lower() for t in terms) and not i.is_dir()]
                for i in hits:
                    base = os.path.basename(i.filename) or "asset"
                    stem, ext = os.path.splitext(base)
                    name = base
                    seq = 2
                    while name in used:
                        name = f"{stem}-{seq}{ext}"
                        seq += 1
                    used.add(name)
                    dest = os.path.join(out_real, name)
                    with z.open(i) as src, open(dest, "wb") as dst:
                        dst.write(src.read())
                    extracted += 1
                    print(f"  extracted {dest}  ({human(i.file_size)})  <- {os.path.basename(apk)}:{i.filename}")
        if not extracted:
            raise SystemExit(f"nothing matched {terms}")
        print(f"\n{extracted} file(s) -> {out_real}")
        print("REMINDER: extracted competitor assets are for analysis only.")
        print("Do not ship them, and do not commit them to your repo.")
        return

    total_entries = 0
    total_bytes = 0
    by_screen = defaultdict(list)
    by_kind = defaultdict(int)
    floor = a.min_kb * 1024
    multi = len(a.apks) > 1
    for apk in a.apks:
        label = os.path.basename(apk)
        with zipfile.ZipFile(apk) as z:
            infos = z.infolist()
            total_entries += len(infos)
            total_bytes += sum(i.file_size for i in infos)
            for i in infos:
                if i.is_dir() or i.file_size < floor:
                    continue
                kind = classify_ext(i.filename)
                if not kind:
                    continue
                by_kind[kind] += i.file_size
                screen = classify_screen(i.filename, kind)
                if screen:
                    display = f"{label}:{i.filename}" if multi else i.filename
                    by_screen[screen].append((i.file_size, display, kind))

    buckets = [a.screen] if a.screen else [s for s, _ in SCREENS]

    def login_verdict(rows):
        kinds = {k for _, _, k in rows}
        if "video" in kinds:
            return "login carries VIDEO — check whether it plays on the login screen itself"
        if "anim/json" in kinds:
            return "login carries Lottie/JSON/vector animation"
        if "image" in kinds:
            loops = [n for _, n, k in rows if k == "image" and re.search(r"loop|bg_\d|slide|carousel", n.lower())]
            if len(loops) >= 2:
                return f"login is STATIC IMAGES ({len(loops)} loop-ish files) — almost certainly a crossfade, not a video. Measure the rhythm with frame_diff.py."
            return "login looks like static imagery only"
        return "login bucket has vector/config files only (no video/image assets over threshold)"

    if a.json:
        payload = {
            "tool": "apk_assets",
            "apks": [os.path.basename(p) for p in a.apks],
            "entries": total_entries,
            "uncompressed_bytes": total_bytes,
            "min_kb": a.min_kb,
            "by_kind_bytes": dict(sorted(by_kind.items(), key=lambda kv: -kv[1])),
            "screens": {
                screen: {
                    "count": len(rows),
                    "assets": [{"path": name, "kind": kind, "size_bytes": size} for size, name, kind in rows[:a.top]],
                    **({"verdict": login_verdict(rows)} if screen == "login" else {}),
                }
                for screen in buckets
                for rows in [sorted(by_screen.get(screen, []), reverse=True)]
                if rows
            },
            "onboarding_and_login_both_present": "onboarding" in by_screen and "login" in by_screen,
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return

    header = ", ".join(os.path.basename(p) for p in a.apks)
    print(f"# {header}")
    print(f"  {total_entries} entries, {human(total_bytes)} uncompressed\n")

    print("## Asset weight by type")
    for kind, size in sorted(by_kind.items(), key=lambda kv: -kv[1]):
        print(f"  {kind:<11} {human(size)}")

    for screen in buckets:
        rows = sorted(by_screen.get(screen, []), reverse=True)
        if not rows:
            continue
        print(f"\n## {screen}  ({len(rows)} assets over {a.min_kb:g} KB)")
        for size, name, kind in rows[:a.top]:
            print(f"  {human(size):>9}  {kind:<9}  {name}")
        if len(rows) > a.top:
            print(f"  ... {len(rows) - a.top} more")
        if screen == "login":
            v = login_verdict(rows)
            if "almost certainly a crossfade, not a video." in v:
                head, tail = v.split(" not a video. ", 1)
                print(f"  => {head}")
                print(f"     not a video. {tail}")
            else:
                print(f"  => {v}")

    if "onboarding" in by_screen and "login" in by_screen:
        print("\n" + "!" * 68)
        print("! Both `onboarding` and `login` assets exist.")
        print("! These are DIFFERENT SCREENS. Onboarding routinely ships video and")
        print("! heavy animation that the login screen never uses. Attributing an")
        print("! onboarding_*.mp4 to the login screen is the most common way to end")
        print("! up recommending a technique the competitor does not actually use")
        print("! on the screen you are studying.")
        print("! Confirm on a real device which screen each asset appears on.")
        print("!" * 68)


if __name__ == "__main__":
    main()
