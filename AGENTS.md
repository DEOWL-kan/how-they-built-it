# AGENTS.md

Instructions for any coding agent working in — or with — this repository.
Follows the [agents.md](https://agents.md) convention, so Codex, Cursor, Windsurf,
Gemini CLI, opencode, Amp and friends pick it up automatically.

Claude Code users: `SKILL.md` is the same workflow in skill form (in Chinese). Everything
below still applies.

## What this repo is

Stdlib-only Python scripts plus a written workflow for **reverse-engineering how shipping
products are built, benchmarking any number of competitors precisely, auditing your own
product through real measurements and multi-persona walkthroughs, and handing downstream
LLMs an executable spec to build something even better**.

The governing rule: **measure what can be measured, label the rest honestly, and turn
findings into buildable, verifiable decisions** — not adjectives and not defensive
disclaimers that hide the answer.

## Four modes (and Fast vs Formal output)

- **A. Tear down a benchmark (UI / Motion / Screen or Flow)** — measure mechanism, timing,
  colour, layout, and states; deliver an **AI-Ready Rebuild & Elevation Spec**
  (`references/ai-handoff-spec.md`) so a downstream design/coding LLM can outperform the
  reference and then be verified with the exact same scripts.
- **B. Precision research & multi-competitor benchmarking** — **no hardcoded limit of 3**.
  Use a two-tier funnel (broad scan across direct competitors + cross-category benchmarks →
  deep-measure one strong representative per distinct mechanism) and stop at **mechanism
  saturation** (when new products stop revealing new patterns). Render any N-product matrix
  with `scripts/render_report.py --compare ...`.
- **C. Feature & technical teardown** — requirements, numbered walkthrough with screenshots
  and **trimmed clips** (`scripts/walkthrough.py`), feature states/limits/failure handling,
  and technical breakdown (`scripts/feature_probe.py` over every APK returned by `pm path`
  or Mac-installed iOS `.app`). See `references/feature-research.md`.
- **D. Self-audit & multi-persona critique** — point the exact same measurement tools at
  **our own product** (no competitor access limits!), compare against benchmarks
  (`render_report.py --compare ... --self ours.json`), and walk real step screenshots/timings
  through **3–5 high-contrast user personas** (`[persona-sim]`) to surface P0 friction,
  cross-persona trade-offs, and concrete elevation specs (`references/self-audit-personas.md`).

**Fast vs Formal mode**: everyday UI/product teardowns use **Fast mode** (direct measured
specs/matrices + clear evidence tags + PASS/PLAUSIBLE/SKIP, no mandatory hand-authored
`report.json`). Team reviews and formal comparisons use **Formal mode** (`report.json` →
`scripts/check_report.py` → `scripts/render_report.py` for zero double-entry drift).

**One-shot scope confirmation**: before downloading a free APK, driving a competitor app
(real data/quota/account), or running an optional external tool (`npx rea-agents`), ask once
up front with clear scope and stop conditions rather than interrupting repeatedly.

## Evidence tags & depth

Every factual claim carries its source: `[device]`, `[browser]`, `[package]`,
`[public-source]`, `[user-report]`, `[persona-sim]` (grounded persona critique on real UI),
or `[inferred]`. `[package]` proves bytes shipped, never that a feature is live; architecture
conclusions stay `[inferred]` / `PLAUSIBLE` without direct runtime or official confirmation.

Read `references/research-workflow.md` for L1–L5 depth, `references/evidence-format.md` for
`report.json` validation, and the **task-routed quick index at the top of
`references/pitfalls.md`** before you start (read only the entries for your task).

## Core scripts & optional deeper analysis

- **Core (Python 3.8+ stdlib + ffmpeg/adb)**: `preflight.py` (incl. `--ios`, `--web`,
  `--android-static`), `apk_assets.py` (multi-APK, `--json`), `apk_profile.py`,
  `feature_probe.py` (Android APKs + bundled H5 + Mac iOS `.app` incl. RN `.jsbundle`,
  `--section dart`, `--json`), `ios_bundle.py` (`--json`), `frame_diff.py` (`--suggest-crop`,
  `--suggest-steps`, `--json`), `image_probe.py` (`--crop`, bidirectional RGB grain,
  `--json`), `web_probe.js` (DOM/CSS/animations + `webProbeDiff(before, after)`),
  `walkthrough.py` (real trimmed clips, `[device]`/`[browser]`/`[self-audit]`, per-step
  `personas`), `check_report.py`, `render_report.py` (single report & unlimited `--compare` /
  `--self` Markdown + offline HTML).
- **Web capture**: `tools/web-capture` (optional Node/Playwright; `--import-har` and
  `--export-walkthrough` work without Playwright installed). Follow `references/web.md`.
- **Desktop apps**: see `references/desktop.md` (Electron ASAR / Web wrapper / macOS native /
  Canvas).
- **REA synergy**: [REA](https://github.com/morluto/rea) (7.0+) pairs with this skill when
  static scripts hit their ceiling (iOS Interface Builder nib UI trees, Electron ASAR module
  graphs, H5 graphs & version diffs, SQLite schemas, WASM/Ghidra xrefs); see
  `references/rea.md`. Never installed automatically; **Frida injection, patching, and
  endpoint replay on competitors are strictly out of bounds**.

## Boundaries — non-negotiable

| Action | |
|---|---|
| Analysing mechanism, timing, colour, structure, states, and plain package files | ✅ |
| Turning findings into our own elevation spec, rebuilding, and self-auditing our product | ✅ |
| Screenshots and trimmed clips for analysis, kept outside the repo | ✅ label them |
| Reading an iPhone app the user installed on Apple Silicon Mac / local desktop app | ✅ plain files only; never FairPlay ranges, `SC_Info`, or `iTunesMetadata.plist` |
| Downloading a free package from a public source / first-time `npx rea-agents` | ⚠️ ask first, verify version |
| Signing into the user's store account, paid/region-locked apps | ⛔ never |
| Shipping or committing competitor assets or raw personal logs | ⛔ never |
| Bypassing paywalls, patching clients, Frida on competitors, replaying discovered APIs | ⛔ never |

## Changing this repo

- **Core Python 3.8+, standard library only.** Optional tools (`tools/web-capture`,
  `apkanalyzer`, `jadx`, `rea`) stay isolated and never break core scripts when absent.
- **Run checks:** `python3 scripts/test_regressions.py` (~1s, no framework) and
  `node --check scripts/web_probe.js tools/web-capture/*.mjs`.
- **Every bug fix includes:** a regression sample in `scripts/test_regressions.py` verified
  to fail when the fix is reverted (confirm the mutation hits the target line), plus the
  story and numbers in `references/pitfalls.md`.
- Keep `README.md` and `README.zh-CN.md` mirrored, and keep `.claude-plugin/plugin.json`
  (`"skills": "./."`) in sync with `CHANGELOG.md`.
