<div align="center">

# how-they-built-it

**Measure how great apps, web and desktop products are built — benchmark any number of
competitors precisely, audit your own product through real user personas, and hand your
coding/design LLM an executable spec to build something even better.**

Claude Code and Codex plugin · `AGENTS.md` for any other agent · plain-Python scripts

[中文说明](README.zh-CN.md) · Android · iOS (via an Apple Silicon Mac) · Web · Desktop

![license](https://img.shields.io/badge/license-MIT-blue)
![version](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2FDEOWL-kan%2Fhow-they-built-it%2Fmain%2F.claude-plugin%2Fplugin.json&query=%24.version&label=version)
![python](https://img.shields.io/badge/python-3.8%2B%20stdlib%20only-informational)

</div>

---

## Why not just look at it?

Looking gets you "it uses a big photo and soft light" or "make the button clearer": nobody
can build from that, and it is **usually wrong**. A 2.7-second eased crossfade reads to the
eye as "changes every 2.5 seconds with a 0.6-second fade", a 4× error that reached a design
doc before anyone measured it.

| You want to know | How it gets answered |
|---|---|
| Is that background a video, a Lottie, or five JPEGs? | Multi-APK or Mac-iOS bundle inventory (`apk_assets.py`, `ios_bundle.py`) |
| How long is that transition, and what curve? | Integer-indexed per-frame diff (`frame_diff.py`, `--suggest-crop`, `--suggest-steps`) |
| Grain, or CSS gradient? Will text pass contrast? | Bidirectional RGB neighbour stats + cropped full-pixel contrast (`image_probe.py`) |
| What exact CSS changed on hover/focus/dark mode? | Two-state DOM/CSS snapshot diff (`web_probe.js` → `webProbeDiff`) |
| On-device or cloud? Which SDKs / Dart packages / H5? | `feature_probe.py` + optional REA 7.0 (`decode-interface-builder`, Electron ASAR, H5, SQLite) |
| How do 5 competitors compare, and where does OUR product lag? | Unlimited N-product decision matrix + self-audit & multi-persona walkthrough (`render_report.py`, `walkthrough.py`) |

Anything that cannot be measured is labelled honestly. **And findings turn directly into an
AI-Ready Elevation Spec (`references/ai-handoff-spec.md`) so an LLM builds something better,
then gets verified with the exact same scripts.**

## Install

**Claude Code**

```bash
claude plugin marketplace add DEOWL-kan/how-they-built-it
claude plugin install how-they-built-it@deowl-kan
```

**Codex**

```bash
codex plugin marketplace add DEOWL-kan/how-they-built-it
codex plugin add how-they-built-it@deowl-kan
```

Start a new session afterwards. **Other agents** (Cursor, Windsurf, Gemini CLI, opencode,
Amp…): clone the repo and tell the agent to read `AGENTS.md`. **No agent**: every script
takes `--help` and supports `--json`.

Requirements: Python 3.8+ (standard library only) and `ffmpeg`/`ffprobe`; `adb` for
Android devices. Nothing to `pip install`. Run `python3 scripts/preflight.py` (or `--ios`,
`--web`, `--android-static`) to check what is ready.

<details>
<summary>By hand (clone + symlink, for changing the code)</summary>

```bash
git clone https://github.com/DEOWL-kan/how-they-built-it.git
ln -s "$PWD/how-they-built-it" ~/.claude/skills/how-they-built-it
```

Use either the plugin or the symlink, not both: you would get two copies of the skill.
</details>

## Use it — four modes, Fast or Formal

You don't learn commands. Say what you want; it routes into four modes (default **Fast mode**
gives direct measured specs/matrices without form-filling; **Formal mode** validates
`report.json` and renders zero-drift Markdown + offline HTML):

| Mode | You say | You get |
|---|---|---|
| **A. Tear down a benchmark** | "tear down Linear's command palette / XYZ's login motion so our model can build a better one" | Measured tokens, state diffs, motion rhythm + **AI-Ready Rebuild & Elevation Spec** (`references/ai-handoff-spec.md`) |
| **B. Precision research & matrix** | "benchmark how shipping apps do voice export — compare all distinct approaches" | **No cap of 3**: broad scan → mechanism-saturated deep dive → N-product decision matrix (`render_report.py --compare`) |
| **C. Feature & tech teardown** | "research auto-chaptering: steps, limits, on-device vs cloud" | Requirements, numbered walkthrough with screenshots & **trimmed video clips**, feature & technical breakdown |
| **D. Self-audit & persona critique** | "audit our own onboarding and walk through it as different user types to find fixes" | Objective self-baseline vs benchmarks + **3–5 high-contrast user personas** walking real screens (`[persona-sim]`) + prioritized fix spec |

Before downloading a free package, driving a competitor app, or invoking `npx rea-agents`,
it asks **once up front** for clear scope and stop conditions.

## What you get

Every factual claim carries its evidence tag, and reports end with PASS / PLAUSIBLE / SKIP.
From [a real web case](examples/web/wikipedia-case.md):

| Claim | Result |
|---|---|
| Input size, and suggestions show and hide as typed | PASS (stated conditions) |
| The shipped script declares a 100 ms debounce | PASS (static scope) |
| The observed flow matches the full client chain | PLAUSIBLE (response-to-UI mapping gap) |
| Real debounce latency, caching, failures, server side | SKIP |

And measured answers for a screen. Asked what a login screen is made of:

<img src="docs/apk-assets.svg" alt="apk_assets.py output: five bg_loop JPEGs under login, concluding the background is a crossfade not a video, plus a warning that onboarding and login assets are different screens" width="100%">

It had been assumed to be video. It is five JPEGs and a crossfade, about 1.2 MB, which
changes the production plan. The warning at the bottom catches a mistake that happened twice:
crediting `onboarding_*.mp4` to the login screen.

<details>
<summary>Motion rhythm and pixel analysis</summary>

<img src="docs/frame-diff.svg" alt="frame_diff.py output: variable frame rate reported, isolated duplicate samples flagged, cycle 4.13s against a known 4.20s" width="100%">

Cycle 4.13 s against a known 4.20 s. It also reports what it cannot fix: the recording is
variable-rate, and 0.7% of samples look like duplicated frames, below the level that
distorts segmentation.

<img src="docs/image-probe.svg" alt="image_probe.py output: flat gradient with no grain, light source located, and minimum full-pixel contrast over the bright glow" width="100%">

Flat gradient, no grain, so CSS will do. Over all decoded pixels (pitfall 33), `#FFFFFF`
drops to **1.62** over the bright glow (`#86DAD3`) and `#8FA3A8` hits **1.00** (`#67ABA9`),
flagging exactly where text needs a scrim or a `--crop` check over the real text band.

</details>

> All figures are real output on synthetic inputs with known answers, so they can be checked
> and the repo holds no competitor pixels. Rebuild them with `./tools/make_figures.sh`.

## Evidence rules

| Tag | Means |
|---|---|
| `[device]` | Watched on a device (cite recording & time) |
| `[browser]` | Observed in a browser, page or network |
| `[package]` | Traced to a named file (proves *bytes shipped*, never that a feature is live) |
| `[public-source]` | Official statement with URL and date |
| `[user-report]` | User statement with author, URL and date; not reproduced here |
| `[persona-sim]` | Grounded friction hypothesis from walking real screenshots/timings as a specific user persona |
| `[inferred]` | Evidence does not carry the full claim (architecture conclusions stay `PLAUSIBLE`) |

```bash
python3 scripts/check_report.py report.json --walkthrough steps.json
python3 scripts/render_report.py report.json --out /tmp/delivery
python3 scripts/render_report.py --compare a.json b.json c.json d.json --self ours.json --out /tmp/matrix
```

## By hand

```bash
# Android / iOS / Desktop static inspection (all support --json)
adb shell pm path com.example.app && adb pull <each path> /tmp/target/
python3 scripts/apk_assets.py /tmp/target/*.apk --screen login
python3 scripts/feature_probe.py /tmp/target/*.apk --keyword transcri,导出
python3 scripts/ios_bundle.py "/Applications/XYZ.app"

# Motion, pixels, two-state web diff, walkthrough & matrix
python3 scripts/frame_diff.py rec.mp4 --suggest-crop
python3 scripts/frame_diff.py rec.mp4 --suggest-steps > /tmp/steps.json
python3 scripts/image_probe.py bg.png --crop 1080x320+0+1400 --contrast '#FFFFFF,#1E2C28'
python3 scripts/walkthrough.py /tmp/steps.json --report /tmp/report.json --out /tmp/walkthrough
python3 scripts/render_report.py --compare a.json b.json c.json --self ours.json --out /tmp/matrix
```

| Script | Settles |
|---|---|
| `preflight.py` | Environment check (`--ios`, `--web`, `--android-static`, default Android) |
| `apk_assets.py` | Multi-APK asset inventory, screen buckets, safe out-of-repo extraction (`--json`) |
| `apk_profile.py` | Package/split inventory & manifest declarations (optional `apkanalyzer`) |
| `feature_probe.py` | Native libs, SDKs, full Dart packages, hosts, API paths, keywords; APK, H5, iOS `.app` incl. RN `.jsbundle` (`--json`) |
| `ios_bundle.py` | iOS bundle composition, Info.plist, privacy manifests, thinning idiom, FairPlay ranges (`--json`) |
| `frame_diff.py` | Integer-indexed segments, loop rhythm, crop & draft walkthrough suggestions (`--json`) |
| `image_probe.py` | Bidirectional RGB grain, light geometry, cropped full-pixel contrast (`--json`) |
| `web_probe.js` | Resolved DOM, CSS, animations + **`webProbeDiff(before, after)`** two-state UI diff |
| `tools/web-capture` | Optional HTTP/WS/SSE capture (Node + Playwright); offline `--import-har` & `--export-walkthrough` need no browser |
| `walkthrough.py` | Numbered steps with screenshots, **trimmed video clips**, `[device]`/`[browser]`/`[self-audit]` tags & `[persona-sim]` notes |
| `check_report.py` | Validates evidence links, capture refs, and walkthrough citations |
| `render_report.py` | Zero-drift single report & unlimited N-product / `--self` comparison matrix (Markdown + offline HTML) |
| `test_regressions.py` | Regression samples, each verified to fail without its fix |

## Pairing with REA (7.0+)

[REA](https://github.com/morluto/rea) (`rea-agents` CLI / MCP / `reverse-engineer-anything`
skill) pairs cleanly with `how-they-built-it` without being required or auto-installed.
`how-they-built-it` owns product benchmarking, runtime/UI/motion measurement, self-audit,
and AI-ready specs; REA takes over at the static ceiling — **iOS Interface Builder nib UI
trees** (verified), **Electron `app.asar` module/IPC graphs**, **H5 graphs & version diffs**,
and **SQLite schemas / WASM / native xrefs**. See [`references/rea.md`](references/rea.md).
**Non-negotiable boundary**: no Frida injection, patching, or API replay on competitors.

## What it can't do

- **iOS** package reading works through an iPhone app the user installed on an Apple Silicon
  Mac (thinning may be iPhone or iPad). Device-side iPhone tooling (QuickTime FPS, XCUITest,
  `rvictl`) is still unverified. See [`references/ios.md`](references/ios.md).
- **A string is not a live feature.** Concatenated/minified API URLs and runtime-fetched H5
  remain invisible to static string scanning.
- **No app TLS interception.** Pinning bypass and client patching are out of bounds;
  cloud-vs-on-device stays `PLAUSIBLE` without direct proof.
- **Eased transition durations read slightly short** (cycle length is steadier); resampled
  duplicate frames are reported, not fabricated away.

Current status and gaps: [`ROADMAP.md`](ROADMAP.md).

## Boundaries

| | |
|---|---|
| Analysing timing, colour, layout, states, structure, and plain bundle files | ✅ |
| Producing AI-ready elevation specs, rebuilding, and self-auditing our own product | ✅ |
| Screenshots & trimmed clips for analysis (stored outside the repo) | ✅ label them |
| Reading a Mac-installed iPhone app or local desktop app | ✅ plain files only; never FairPlay ranges, `SC_Info`, or `iTunesMetadata.plist` |
| Downloading a free APK from a public source / first-time `npx rea-agents` | ⚠️ ask first, verify version |
| Signing into store accounts, paid/region-locked apps, shipping/committing competitor assets | ⛔ never |
| Bypassing paywalls, patching clients, Frida on competitors, replaying discovered APIs | ⛔ never |

## Why trust it

- **53 regression samples**, one per bug, verified to fail with fixes reverted: `python3 scripts/test_regressions.py` (guarded by GitHub Actions CI).
- **[44 pitfalls](references/pitfalls.md)** with a task-routed quick index at the top so agents only read what applies to their current job.
- **Triggering is tracked honestly**: historical 35/36 tuning + 10/12 holdout-1 + 76/76 post-adjustment regression across `trigger-eval` + `holdout` + `holdout-2` + `upgrade-trigger-cases` ([record](evals/validation-2026-10-08.md)); a fresh untouched 20-query `evals/trigger-eval-holdout-3.json` covers the new 1.3.0 modes and is ready for blind evaluation.

## Updating

| Installed as | Update with |
|---|---|
| Claude Code plugin | `claude plugin marketplace update deowl-kan`, then `claude plugin update how-they-built-it@deowl-kan` |
| Codex plugin | `codex plugin marketplace upgrade deowl-kan` |
| Clone + symlink | `git -C <clone> switch main && git -C <clone> pull --ff-only` |

Then start a new session. Changes: [`CHANGELOG.md`](CHANGELOG.md).

## Docs

[`SKILL.md`](SKILL.md) workflow · [`AGENTS.md`](AGENTS.md) rules for any agent ·
[`references/`](references/): `pitfalls`, `ai-handoff-spec`, `self-audit-personas`,
`feature-research`, `research-workflow`, `evidence-format`, `android`, `ios`, `web`,
`desktop`, `apk-analysis`, `code-tracing`, `web-code-tracing`, `rea` ·
[`examples/`](examples/) · [`CONTRIBUTING.md`](CONTRIBUTING.md) · [`CHANGELOG.md`](CHANGELOG.md)

## License

MIT, see [LICENSE](LICENSE).
