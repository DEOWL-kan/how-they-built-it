<div align="center">

# how-they-built-it

**把好产品的 UI、动效与功能真正是怎么做的测出来——不限数量精准对标竞品、
反过来体检我方产品并用多用户群体视角找优化点，再给大模型一份能做出更好效果的规格包。**

Claude Code 与 Codex 插件 · 其他 Agent 读 `AGENTS.md` · 脚本是纯 Python

[English](README.md) · Android · iOS（通过 Apple Silicon Mac）· Web · Desktop

![license](https://img.shields.io/badge/license-MIT-blue)
![version](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2FDEOWL-kan%2Fhow-they-built-it%2Fmain%2F.claude-plugin%2Fplugin.json&query=%24.version&label=version)
![python](https://img.shields.io/badge/python-3.8%2B%20stdlib%20only-informational)

</div>

---

## 为什么不能只靠看

靠看只能得出「它用了大图和柔和的光」「按钮可以再明显点」——没人能照着做，而且**大概率是错的**。一段 2.7 秒的缓动交叉溶解，肉眼会读成「每 2.5 秒换一张、淡入淡出 0.6 秒」，差了 4 倍。

| 你想知道 | 怎么回答 |
|---|---|
| 那个背景是视频、Lottie，还是五张 JPEG？ | 多 APK 或 Mac 版 iOS 安装包清单（`apk_assets.py`、`ios_bundle.py`） |
| 那个转场多长、什么曲线？ | 整数帧索引逐帧差分（`frame_diff.py`、`--suggest-crop`、`--suggest-steps`） |
| 有颗粒还是 CSS 渐变？文字对比度够不够？ | 横纵双向 RGB 邻域统计 + 区域裁剪全像素对比度（`image_probe.py`） |
| hover / focus / 深色模式到底改了哪几个 CSS？ | 双态 DOM/CSS 快照 Diff（`web_probe.js` → `webProbeDiff`） |
| 端侧还是云端？用了哪些 SDK / Dart 包 / H5？ | `feature_probe.py` + 可选 REA 7.0（iOS nib 控件树、Electron ASAR、H5、SQLite） |
| 5 家竞品怎么横评？我们自己的产品差在哪？ | 不限数量决策矩阵 + 我方反向体检与多群体走查（`render_report.py`、`walkthrough.py`） |

测不了的一律如实标注。**拆完直接落成「AI-Ready 超越重构规格包」（`references/ai-handoff-spec.md`），让下游大模型做出比标杆更好的成品，并用同一把尺子反向验收。**

## 安装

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

装完新开一个会话。**其他 Agent**（Cursor、Windsurf、Gemini CLI、opencode、Amp 等）：clone 下来，让它读 `AGENTS.md`。**不用 Agent**：每个脚本都有 `--help` 且支持 `--json`。

依赖：Python 3.8+（只用标准库）和 `ffmpeg`/`ffprobe`；Android 真机还要 `adb`。没有要 `pip install` 的东西。跑 `python3 scripts/preflight.py`（或 `--ios` / `--web` / `--android-static`）看当前环境缺什么。

<details>
<summary>手动安装（clone + 软链，适合要改代码的人）</summary>

```bash
git clone https://github.com/DEOWL-kan/how-they-built-it.git
ln -s "$PWD/how-they-built-it" ~/.claude/skills/how-they-built-it
```

插件和软链二选一，别都装：会出现两份同样的 skill。
</details>

## 怎么用——四种模式，快拆与严谨双轨

不用记命令。直接说你要什么，自动进入四种模式（日常默认**快拆模式**，直出实测结论/规格/矩阵不强制填表；团队评审用**严谨模式**，`report.json` 过校验后一键渲染，零双写漂移）：

| 模式 | 你说 | 你得到 |
|---|---|---|
| **A. 拆标杆** | 「把 Linear 命令面板 / XYZ 登录页动效拆透，让模型做出更好的」 | 实测 Token、双态 Diff、动效曲线 + **AI-Ready 超越重构规格包**（`references/ai-handoff-spec.md`） |
| **B. 精准调研 & 横向矩阵** | 「系统调研市面上语音笔记的导出和分享，把不同流派对比清楚」 | **不限数量（不再写死 3 个）**：广度快筛 → 机制饱和深拆 → N 产品决策矩阵（`render_report.py --compare`） |
| **C. 功能与技术剖析** | 「调研自动分章节：操作路径、边界、端侧还是云端」 | 需求、带截图与**独立裁剪短视频片段**的操作路径、功能与技术剖解 |
| **D. 我方体检 & 多群体走查** | 「反过来体检我们的新手流程，站不同用户群体角度找优化点」 | 我方实测基线与标杆差距 + **3–5 个高张力用户群体逐屏走查**（`[persona-sim]`）+ 可执行改版清单 |

涉及下免费包、操作竞品 App 或首次跑 `npx rea-agents` 时，任务开头**一次性确认范围和停止条件**，范围内流畅执行不反复打断。

## 产出长什么样

每条结论带证据标签，结尾附 PASS / PLAUSIBLE / SKIP。摘自[真实网页案例](examples/web/wikipedia-case.md)：

| 结论 | 结果 |
|---|---|
| 输入框尺寸，以及输入时建议出现、清空后隐藏 | PASS（指定条件） |
| 上线脚本里声明了 100 ms 防抖 | PASS（静态范围） |
| 观测到的流程与完整客户端处理链一致 | PLAUSIBLE（响应到界面的映射有缺口） |
| 实际防抖时延、缓存、异常、服务端实现 | SKIP |

拆一屏时给的是实测值。问一个登录页是什么做的：

<img src="docs/apk-assets.svg" alt="apk_assets.py 输出：login 下五张 bg_loop JPEG，判定为交叉溶解而非视频，并警告 onboarding 与 login 是不同的屏" width="100%">

一直被当成视频，实际是五张 JPEG 加交叉溶解，约 1.2 MB，制作方案完全变了。底部的警告专门防犯过两次的错：把 `onboarding_*.mp4` 算到登录页头上。

<details>
<summary>动效节奏与像素分析</summary>

<img src="docs/frame-diff.svg" alt="frame_diff.py 输出：报告变帧率、标出零星重复帧样本，测得周期 4.13 秒，真值 4.20 秒" width="100%">

测得周期 4.13 秒，真值 4.20 秒。同时也报出自己修不了的事实：变帧率录屏，0.7% 样本像重复帧，低于干扰分段的水平。

<img src="docs/image-probe.svg" alt="image_probe.py 输出：平坦渐变无颗粒、定位出光源位置、全像素最小对比度在亮斑区暴露风险" width="100%">

平坦渐变、无颗粒，用 CSS 画就行。按全解码像素扫描（pitfall 33），白字 `#FFFFFF` 在最亮光斑处（`#86DAD3`）对比度跌到 **1.62**，`#8FA3A8` 跌到 **1.00**（`#67ABA9`），直接指出文字区必须加压暗层或用 `--crop` 测真实文字带。

</details>

> 图都是脚本对真值已知合成样本的真实输出，仓库不含任何竞品素材。重建用 `./tools/make_figures.sh`。

## 证据规则

| 标签 | 含义 |
|---|---|
| `[device]` | 真机亲眼看到，附录屏和时间点 |
| `[browser]` | 浏览器实测页面或网络 |
| `[package]` | 追溯到具体文件（只证明**字节在包里**，不证明功能已上线） |
| `[public-source]` | 官方声明，附链接和日期 |
| `[user-report]` | 用户陈述，附作者、链接和日期；未复现 |
| `[persona-sim]` | 基于真实截图与耗时，代入特定用户群体走查出的体验摩擦假设 |
| `[inferred]` | 证据撑不住完整结论（端云架构默认 `PLAUSIBLE`） |

```bash
python3 scripts/check_report.py report.json --walkthrough steps.json
python3 scripts/render_report.py report.json --out /tmp/delivery
python3 scripts/render_report.py --compare a.json b.json c.json d.json --self ours.json --out /tmp/matrix
```

## 手工跑

```bash
# Android / iOS / Desktop 静态检查（均支持 --json）
adb shell pm path com.example.app && adb pull <每个路径> /tmp/target/
python3 scripts/apk_assets.py /tmp/target/*.apk --screen login
python3 scripts/feature_probe.py /tmp/target/*.apk --keyword transcri,导出
python3 scripts/ios_bundle.py "/Applications/XYZ.app"

# 动效、像素、双态 Diff、操作路径与多竞品矩阵
python3 scripts/frame_diff.py rec.mp4 --suggest-crop
python3 scripts/frame_diff.py rec.mp4 --suggest-steps > /tmp/steps.json
python3 scripts/image_probe.py bg.png --crop 1080x320+0+1400 --contrast '#FFFFFF,#1E2C28'
python3 scripts/walkthrough.py /tmp/steps.json --report /tmp/report.json --out /tmp/walkthrough
python3 scripts/render_report.py --compare a.json b.json c.json --self ours.json --out /tmp/matrix
```

| 脚本 | 回答 |
|---|---|
| `preflight.py` | 环境检查（`--ios` / `--web` / `--android-static` / 默认 Android） |
| `apk_assets.py` | 多 APK 资源清单、按屏分组、安全仓库外提取（`--json`） |
| `apk_profile.py` | 包与 split 清单、Manifest 声明（可选 `apkanalyzer`） |
| `feature_probe.py` | 原生库、SDK、完整 Dart 包、域名、接口路径、中英文关键词；APK、H5、iOS `.app` 含 RN `.jsbundle`（`--json`） |
| `ios_bundle.py` | iOS 包构成、Info.plist、隐私清单、瘦身设备、FairPlay 加密范围（`--json`） |
| `frame_diff.py` | 整数帧索引分段、循环周期、裁剪与草稿步骤建议（`--json`） |
| `image_probe.py` | 横纵双向 RGB 颗粒、光斑几何、区域裁剪全像素对比度（`--json`） |
| `web_probe.js` | 网页实效 DOM、CSS、动画 + **`webProbeDiff(before, after)`** 双态 UI Diff |
| `tools/web-capture` | 可选 HTTP/WS/SSE 采集（Node + Playwright）；离线 `--import-har` 与 `--export-walkthrough` 无需浏览器 |
| `walkthrough.py` | 编号步骤、截图、**独立裁剪短视频片段**、`[device]`/`[browser]`/`[self-audit]` 标签与 `[persona-sim]` 批注 |
| `check_report.py` | 核对证据链接、抓包引用与操作路径挂接 |
| `render_report.py` | 零漂移单报告 & 任意 N 竞品 / `--self` 我方差距矩阵（Markdown + 离线 HTML） |
| `test_regressions.py` | 回归样本套件，每条验证过删修复必红 |

## 配合 REA（7.0+）

[REA](https://github.com/morluto/rea)（`rea-agents` CLI / MCP / `reverse-engineer-anything` skill）与本技能形成双引擎互补，不强制依赖、不自动安装。`how-they-built-it` 主控产品对标、运行态/UI/动效实测、我方体检与超越规格；静态脚本到上限时移交 REA 深潜——**iOS nib 控件树**（已实测质变）、**Electron `app.asar` 模块与 IPC 图**、**H5 模块图与版本对比**、**SQLite 表结构 / WASM / 原生 xrefs**。见 [`references/rea.md`](references/rea.md)。**唯一硬红线**：分析竞品严禁使用 Frida 动态注入、改包或接口重放。

## 做不到的

- **iOS** 读包限 Apple Silicon Mac 上用户自装的 iPhone App（瘦身目标可能是 iPhone 或 iPad）；iPhone 设备侧（QuickTime 帧率、XCUITest、`rvictl`）未实测。见 [`references/ios.md`](references/ios.md)。
- **字符串不等于上线功能。** 拼接/压缩 URL、运行时下发 H5 静态不可见。
- **不拦截 App TLS。** 证书锁定与改客户端在边界外；无直证时端云结论停在 `PLAUSIBLE`。
- **缓动转场时长读数略偏短**（周期更稳）；重复帧只报警不强修。

现状与缺口见 [`ROADMAP.md`](ROADMAP.md)。

## 边界

| | |
|---|---|
| 分析时长、颜色、布局、状态、结构与包内明文文件 | ✅ |
| 产出 AI-Ready 超越规格、自己重建、反向体检我方产品 | ✅ |
| 截图与裁剪片段用于分析（存仓库外） | ✅ 标注来源 |
| 读 Mac 上用户自装的 iPhone App 或本机桌面 App | ✅ 只读明文；不碰 FairPlay 加密段、`SC_Info` 与 `iTunesMetadata.plist` |
| 从公开渠道下免费 APK / 首次运行 `npx rea-agents` | ⚠️ 先征求同意，核对版本 |
| 登录商店账号、付费/锁区 App、竞品素材进我方产品或仓库 | ⛔ 绝不 |
| 绕付费墙、改客户端、对竞品用 Frida、重放发现的接口 | ⛔ 绝不 |

## 凭什么信它

- **52 个回归样本**，每个 bug 一条并做过反向变异验证：`python3 scripts/test_regressions.py`（已接 GitHub Actions CI）。
- **[43 条踩坑](references/pitfalls.md)**，顶部配按任务路由速查表，只读当前任务相关条目。
- **触发评测如实记录**：历史调参集 35/36、留出集 10/12，2026-10-08 跨三份旧集加新题回归 76/76（见[记录](evals/validation-2026-10-08.md)）；另已起草全新未触碰的 20 题盲测集 `evals/trigger-eval-holdout-3.json`，覆盖 1.3.0 新模式。

## 更新

| 安装方式 | 更新命令 |
|---|---|
| Claude Code 插件 | `claude plugin marketplace update deowl-kan`，再 `claude plugin update how-they-built-it@deowl-kan` |
| Codex 插件 | `codex plugin marketplace upgrade deowl-kan` |
| clone + 软链 | `git -C <clone 目录> switch main && git -C <clone 目录> pull --ff-only` |

更新后新开会话。变更见 [`CHANGELOG.md`](CHANGELOG.md)。

## 文档

[`SKILL.md`](SKILL.md) 流程 · [`AGENTS.md`](AGENTS.md) 给任何 Agent 的规则 ·
[`references/`](references/)：`pitfalls`、`ai-handoff-spec`、`self-audit-personas`、
`feature-research`、`research-workflow`、`evidence-format`、`android`、`ios`、`web`、
`desktop`、`apk-analysis`、`code-tracing`、`web-code-tracing`、`rea` ·
[`examples/`](examples/) · [`CONTRIBUTING.md`](CONTRIBUTING.md) · [`CHANGELOG.md`](CHANGELOG.md)

## 许可

MIT，见 [LICENSE](LICENSE)。
