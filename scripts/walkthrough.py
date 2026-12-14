#!/usr/bin/env python3
"""Turn a feature run into numbered steps the user can follow: 1, 2, 3, 4 —
each with what you did, what appeared, a screenshot and the recording segment.

A teardown that ends in prose ("tap the menu, then Ask") makes the reader replay
it in their head. This puts the picture and the clip next to every step.

steps.json (paths relative to the file):
    {
      "title": "Ask: from a recording to a streamed answer",
      "video": "rec.mp4",
      "steps": [
        {"action": "Tap Ask on the recording page", "result": "Panel slides up",
         "at": 2.4, "clip": [1.5, 4.0], "evidence": "e3"},
        {"action": "Send a question", "result": "Answer streams in", "image": "shot2.png"}
      ]
    }
Every step needs `action`, and a picture: `at` (seconds into the video) or `image`.
`clip` is optional. A step may name its own `video` (screenrecord caps one recording,
often at 180s); otherwise the top-level one is used. `evidence` is the id of the
report.json evidence that records this observation — `check_report.py
--walkthrough steps.json` checks it exists, is a device/browser observation, and
cites the same recording. Times count from the first frame, the way ffmpeg and
frame_diff.py count (pitfall 36).

Output goes OUTSIDE this repo: walkthrough.html (plays the clips),
walkthrough.md (paste into the report), stepNN.png, and a copy of the video.
Requires ffmpeg only when `at` is used. stdlib otherwise.

    walkthrough.py steps.json --out /tmp/ask-walkthrough
"""
import argparse
import html
import json
import math
import os
import shutil
import subprocess
import sys

REPO = os.path.realpath(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SOURCES = {"device", "browser", "self-audit"}


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def frame_at(video, t, dest):
    """What was ON SCREEN at t — not the next frame after t.

    `ffmpeg -ss t -frames:v 1` is the obvious command and it is wrong here:
    screenrecord emits no frames while the screen is still, accurate seeking
    drops the frame that was showing, and you get the NEXT change. Measured: on
    a clip that turns white at 3.00, `-ss 2.9` returned the white frame. Keep the
    last frame at or before t instead.
    """
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", video,
                    "-vf", f"select='lte(t\\,{t})'", "-fps_mode", "passthrough",
                    "-update", "1", dest], check=True)
    if not os.path.exists(dest):
        raise ValueError(f"no frame at or before {t}s")


def trim_clip(video, start, end, dest):
    """Trim [start, end] into a standalone MP4 so full raw recordings (and any
    unrelated notifications before/after the step) are never shipped by default.

    Normalises VFR onto a 30 fps grid before trimming so held frames that began
    before `start` still render accurately for the full clip window.
    """
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", video,
                    "-vf", f"fps=30,trim=start={start}:end={end},setpts=PTS-STARTPTS",
                    "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart", dest], check=True)
    if not os.path.exists(dest):
        raise ValueError(f"failed to trim clip [{start}, {end}] from {video}")


def clock(t):
    return f"{int(t // 60):02d}:{t % 60:04.1f}"


def check(spec):
    errors = []
    if not isinstance(spec, dict):
        return ["spec: expected a JSON object"]
    top_source = spec.get("source")
    if top_source is not None and top_source not in SOURCES:
        errors.append(f"source: expected one of {', '.join(sorted(SOURCES))}")
    steps = spec.get("steps")
    if not isinstance(steps, list) or not steps:
        return errors + ["steps: expected a non-empty list"]
    for n, s in enumerate(steps, 1):
        where = f"step {n}"
        if not isinstance(s, dict) or not str(s.get("action", "")).strip():
            errors.append(f"{where}: needs an action")
            continue
        if s.get("source") is not None and s.get("source") not in SOURCES:
            errors.append(f"{where}: source must be one of {', '.join(sorted(SOURCES))}")
        if "at" not in s and "image" not in s:
            errors.append(f"{where}: needs a picture — `at` (seconds into the video) or `image`")
        video = s.get("video") or spec.get("video")
        if "at" in s and not video:
            errors.append(f"{where}: `at` needs a video (top-level or on the step)")
        if "at" in s and (not _num(s["at"]) or s["at"] < 0):
            errors.append(f"{where}: `at` must be finite seconds >= 0")
        clip = s.get("clip")
        if clip is not None:
            if not video:
                errors.append(f"{where}: `clip` needs a video (top-level or on the step)")
            elif (not isinstance(clip, list) or len(clip) != 2
                  or not all(_num(v) for v in clip) or not 0 <= clip[0] < clip[1]):
                errors.append(f"{where}: `clip` must be [start, end] with finite 0 <= start < end")
        personas = s.get("personas")
        if personas is not None:
            if not isinstance(personas, list) or any(not isinstance(p, dict) or not str(p.get("persona", "")).strip()
                                                     or not str(p.get("note", "")).strip() for p in personas):
                errors.append(f"{where}: `personas` must be a list of {{persona, note[, severity]}} objects")
    return errors


def _evidence_sources(report_path):
    if not report_path:
        return {}
    with open(report_path, encoding="utf-8") as f:
        rep = json.load(f)
    return {e.get("id"): e.get("source") for e in rep.get("evidence", [])
            if isinstance(e, dict) and e.get("id")}


def build(spec_path, out, report_path=None, keep_full_video=False):
    out = os.path.realpath(out)
    # Screens of someone else's product are analysis scratch: never let them
    # land in a repo where `git add -A` will pick them up.
    if os.path.commonpath([out, REPO]) == REPO:
        raise SystemExit(f"refusing to write inside the repo ({REPO}) — pick a directory outside it")
    with open(spec_path, encoding="utf-8") as f:
        spec = json.load(f)
    errors = check(spec)
    if errors:
        raise SystemExit("\n".join(errors))
    ev_sources = _evidence_sources(report_path)
    base = os.path.dirname(os.path.abspath(spec_path))
    os.makedirs(out, exist_ok=True)

    copied = {}

    def local_video(name):
        src = os.path.abspath(os.path.join(base, name))
        if src not in copied:
            stem, ext = os.path.splitext(os.path.basename(src))
            dest = os.path.basename(src)
            seq = 2
            while dest in copied.values():
                dest = f"{stem}-{seq}{ext}"
                seq += 1
            shutil.copy2(src, os.path.join(out, dest))
            copied[src] = dest
        return copied[src]

    rows = []
    sources_used = set()
    for n, s in enumerate(spec["steps"], 1):
        name = s.get("video") or spec.get("video")
        src_video = os.path.abspath(os.path.join(base, name)) if name else None
        img = f"step{n:02d}.png"
        if "image" in s:
            shutil.copy2(os.path.join(base, s["image"]), os.path.join(out, img))
            source_desc = os.path.basename(s["image"])
        else:
            frame_at(src_video, s["at"], os.path.join(out, img))
            source_desc = f"{os.path.basename(name)} @ {clock(s['at'])}"

        clip = s.get("clip")
        clip_ref = None
        if clip:
            if keep_full_video:
                vid = local_video(name)
                clip_ref = f"{vid}#t={clip[0]},{clip[1]}"
            else:
                clip_file = f"step{n:02d}-clip.mp4"
                trim_clip(src_video, clip[0], clip[1], os.path.join(out, clip_file))
                clip_ref = clip_file

        ev_id = s.get("evidence")
        step_src = s.get("source") or ev_sources.get(ev_id) or spec.get("source") or "device"
        sources_used.add(step_src)
        rows.append((n, s, img, source_desc, clip_ref, step_src))

    title = spec.get("title") or "Walkthrough"
    if sources_used == {"browser"}:
        provenance = "竞品分析用。截图与片段来自浏览器实测，仅用于分析。"
    elif sources_used == {"self-audit"}:
        provenance = "我方产品自检记录。截图与片段来自自有环境实测，用于体验优化。"
    elif len(sources_used) > 1:
        provenance = "竞品分析用。截图与片段来自实测（来源按步骤标注），仅用于分析。"
    else:
        provenance = "竞品分析用。截图与片段来自真机实测，仅用于分析。"

    md = [f"## 操作路径：{title}", "", f"> {provenance}", ""]
    page = []
    for n, s, img, source_desc, clip_ref, step_src in rows:
        tag = f"[{step_src}]" + (f" {s['evidence']}" if s.get("evidence") else "")
        clip = s.get("clip")
        md.append(f"{n}. **{s['action']}**")
        if s.get("result"):
            md.append(f"   → {s['result']}")
        md.append(f"   `{tag}` 截图：{source_desc}")
        md.append(f"   ![步骤 {n}]({img})")
        if clip and clip_ref:
            md.append(f"   [录屏片段 {clock(clip[0])}–{clock(clip[1])}]({clip_ref})")
        personas_html = []
        for p in s.get("personas") or []:
            sev = p.get("severity", "")
            sev_txt = f"[{sev}] " if sev else ""
            md.append(f"   - `[persona-sim]` **{p['persona']}** {sev_txt}{p['note']}")
            cls = "sev-" + sev.lower() if sev in ("P0", "P1", "P2") else "sev-note"
            personas_html.append(
                f'<div class="persona {cls}"><strong>{html.escape(str(p["persona"]))}</strong>'
                + (f' <span class="badge">{html.escape(str(sev))}</span>' if sev else "")
                + f' <span>{html.escape(str(p["note"]))}</span> <em class="tag">[persona-sim]</em></div>'
            )
        md.append("")
        e = html.escape
        clip_html = (f'<div class="clip"><video controls preload="metadata" src="{e(clip_ref)}"></video>'
                     f'<p class="m">片段 {clock(clip[0])}–{clock(clip[1])}</p></div>') if clip and clip_ref else ""
        persona_block = f'<div class="personas">{"".join(personas_html)}</div>' if personas_html else ""
        page.append(f'<li><h2>{e(str(s["action"]))}</h2>'
                    + (f'<p>→ {e(str(s["result"]))}</p>' if s.get("result") else "")
                    + f'<p class="m">{e(tag)} · 截图：{e(source_desc)}</p>'
                    f'<div class="media"><img src="{e(img)}" alt="步骤 {n}">{clip_html}</div>'
                    f'{persona_block}</li>')

    with open(os.path.join(out, "walkthrough.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md))
    with open(os.path.join(out, "walkthrough.html"), "w", encoding="utf-8") as f:
        f.write(f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title>
<style>
body{{font:16px/1.5 system-ui,sans-serif;max-width:980px;margin:0 auto;padding:16px;background:#fff;color:#1b1b1b}}
ol{{padding-left:1.4em}} li{{margin:0 0 32px}} h2{{font-size:1.1em;margin:0 0 4px}}
.m{{opacity:.65;font-size:.9em;margin:4px 0}}
.media{{display:flex;gap:12px;flex-wrap:wrap;align-items:flex-start}}
.media img,.media video{{max-height:560px;max-width:100%;border:1px solid #8884;border-radius:6px}}
.personas{{margin-top:10px;display:flex;flex-direction:column;gap:6px}}
.persona{{padding:8px 10px;border-left:3px solid #6b7280;background:#f6f7f9;border-radius:4px;font-size:.92em}}
.sev-p0{{border-left-color:#dc2626}} .sev-p1{{border-left-color:#d97706}} .sev-p2{{border-left-color:#2563eb}}
.badge{{font-size:.78em;font-weight:700;padding:1px 5px;border-radius:3px;background:#0001;margin:0 4px}}
.tag{{opacity:.6;font-size:.82em}}
@media (prefers-color-scheme:dark){{body{{background:#161616;color:#e8e8e8}}.persona{{background:#222429;color:#e8e8e8}}.badge{{background:#fff2}}}}
</style>
<h1>{html.escape(title)}</h1>
<p class="m">{html.escape(provenance)}</p>
<ol>{"".join(page)}</ol>
""")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("steps", help="steps.json")
    ap.add_argument("--out", required=True, help="output directory, outside this repo")
    ap.add_argument("--report", help="optional report.json to auto-resolve [device]/[browser] tags per step")
    ap.add_argument("--keep-full-video", action="store_true",
                    help="copy full source video with #t= fragments instead of trimming standalone step clips")
    a = ap.parse_args()
    try:
        out = build(a.steps, a.out, report_path=a.report, keep_full_video=a.keep_full_video)
    except (OSError, ValueError, subprocess.CalledProcessError) as e:
        sys.exit(f"walkthrough failed: {e}")
    print(f"{out}/walkthrough.html  (open in a browser: steps, screenshots, clips)")
    print(f"{out}/walkthrough.md    (paste into the report)")


if __name__ == "__main__":
    main()
