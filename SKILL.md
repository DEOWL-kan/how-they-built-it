---
name: how-they-built-it
description: 拆解已发行 App、网页或桌面产品的 UI、动效、交互与功能实现，不限数量精准调研与横向对比竞品，并反向体检我方产品、结合多用户群体视角找出优化点，产出带证据的规格包（可直接交给大模型做出更好效果）、操作路径与决策矩阵。适用于：「拆一下 XX 的登录页/动效」「找这类页面/功能的标杆和竞品对比」「他们怎么实现的 / 端侧还是云端」「拿这套标准体检我们产品、从不同用户角度找体验问题」。深水区静态结构按需协同 REA（只读、禁 Frida）。⛔ 不用于：读我方或开源项目源码、纯从零设计/修我方代码 bug、商业定价与投放策略、纯发布说明摘要、抓竞品接口对接我方系统。
---

# how-they-built-it · 竞品拆解、精准调研与体验优化闭环

## 这个技能解决什么问题

肉眼看界面和拍脑袋做调研，得到的都是“用了大图和柔和的光”“建议优化按钮体验”这种无法落地、且大概率错误的形容词（一段 2.7s 缓动交叉溶解，肉眼常读成 0.6s 淡入淡出）。

本技能把调研做成四步闭环：**能测的一律测，不能测的标明推断 → 拆完直接产出大模型能做出更好效果的超越规格 → 拿同一把尺子反向体检我方产品与多群体体验 → 改完再实测验收**。

> ⚠️ 文中的 `scripts/…`、`references/…` 都相对**本技能所在目录**（加载时给出的 base directory），不是用户当前项目目录；运行脚本要写完整路径。

---

## 四种入口（先分清活，再选模式）

| 入口 | 用户的话长什么样 | 核心产出 |
|---|---|---|
| **A. 拆标杆（UI / 动效 / 单屏或连续流）** | 「XX 的登录页/命令面板怎么做的」「那个转场多长、什么曲线」「拆完让模型做出更好的」 | 实测数值 + 机制分析 + **AI-Ready 超越重构规格包**（`references/ai-handoff-spec.md`） |
| **B. 精准找参考 & 横向竞品对标** | 「我要做空状态/搜索/付费墙，先调研大家怎么做」「对比这 5 家竞品的导出与协作」 | **不限数量、按机制饱和筛选**的横向决策矩阵 + 差异取舍 + 我方推荐（`render_report.py --compare`） |
| **C. 功能与技术剖析** | 「我们要做自动分章节，拆透竞品怎么运转」「他们转写是端侧还是云端」 | 需求 + 带截图/裁剪片段的操作路径 + 功能分析 + 技术剖解（`references/feature-research.md`） |
| **D. 我方产品反向体检 & 多群体走查** | 「反过来体检我们产品的不足」「站不同用户群体的角度走一遍找优化点」 | 我方实测基线（可选对标标杆）+ **3–5 个差异化用户群体逐屏走查** + 跨群体冲突平衡与改版规格（`references/self-audit-personas.md`） |

### 快拆模式 vs 严谨存档模式（拒绝过度填表）
- **快拆模式（日常默认）**：直接跑脚本出测量值、规格包、竞品对比或优化单，保留清晰证据标签与三态摘要，**不强制手写完整 `report.json`**。
- **严谨存档模式（团队评审 / 立项背书 / 多竞品正式矩阵）**：按 `references/evidence-format.md` 落 `report.json` → 过 `scripts/check_report.py` → 用 `scripts/render_report.py` 直接生成决策前置的 Markdown 与离线 HTML，消灭双写漂移。

### 一次性范围确认（减少反复打断）
动手涉及竞品下包、操作真机/账号或首次运行外部工具（如 `npx rea-agents`）时，在**任务开头一次确认清楚边界**：目标范围、是否动个人账号、免费额度上限、是否允许公开渠道下免费包、是否允许只读 REA。确认后在范围内流畅执行，不反复打断；超出范围时再停下汇报。

---

## 核心工作流

### 1. 精准选目标（B / C 模式：不限数量，机制饱和即停）

⛔ **不要硬凑或硬砍到“3 个”**，也不要在用户找方向时逮到第一个就猛拆。采用**两层漏斗**：
1. **广度快筛（L-Scan，数量按问题定）**：同时覆盖**直接竞品**与**跨品类体验标杆**，混合 Web / 移动端 / 桌面端。优先从一手来源起步：设备已装同类 App（`adb shell pm list packages -3`）→ 公开 Web 版与桌面端 → 应用商店截图（`itunes.apple.com/search`）→ 真实上线产品奖项站/截图库（仅作筛人，截图库结论标 SKIP；Dribbble/Behance 概念稿不当规格来源）。**机制完全雷同的候选直接合并去重，不凑数。**
2. **代表深拆（L-Deep，按流派数定）**：每种不同的交互机制或技术流派，只挑 1 个最强代表进深拆。
3. **机制饱和停机**：新看 1–2 个产品不再出现新流派或新决策变量即停（垂类可能 2 个就够，大场景可能需要 5–8 个；用户指定名单则全覆盖）。

### 2. 按平台采证（手头有什么就先用什么）

按平台选最省力的路径，不必强求 Android 真机：

- **Android（`references/android.md`）**：
  - `python3 scripts/preflight.py` 查环境；
  - 有动效必录屏，**入场动效必须冷启动且先起录再启动**（`am force-stop` → `screenrecord &` → `monkey`）；冷启动 + 稳态各录一段；
  - 取包顺序：① 设备已装 `adb shell pm path <pkg>` + `adb pull`（首选，免下载）→ ② 经授权从公开镜像下免费包（**必须 `aapt dump badging` 核版本**，核不了标 `PLAUSIBLE(包来源未核)`）→ ③ ⛔ 绝不登录用户商店账号、绝不下付费/锁区包。
  - 视觉拆解可用 `apk_assets.py base.apk [split.apk ...]`；功能/技术调研必须传入 `pm path` 返回的**全部 APK**，未取的 split 标「未覆盖」。
- **iOS（`references/ios.md`）**：
  - `python3 scripts/preflight.py --ios`；Apple Silicon Mac 上用户自装的 iPhone 版 App（`/Applications/X.app/Wrapper/Y.app`）明文可读：`ios_bundle.py` + `feature_probe.py`。
  - ⚠️ 看 `thinned for`（iPhone vs iPad），⛔ 永不读 `Wrapper/iTunesMetadata.plist`，不碰 FairPlay 加密段与 `SC_Info/`。
  - 界面若为 nib/storyboard，交给 REA `decode-interface-builder` 直接解控件树（质变）。
- **Web（`references/web.md`、`references/web-code-tracing.md`）**：
  - 样式与动画明文直读：`scripts/web_probe.js` 拍快照，**用 `webProbeDiff(before, after)` 直接测双态（hover/focus/loading/dark/窄视口）变更的精确 CSS 属性**；
  - 需要实时 HTTP/WS/SSE 或操作截图时用隔离的 `tools/web-capture`（`--export-walkthrough` 可直出步骤草稿）；离线 HAR 导入无需安装 Playwright。
- **桌面端（`references/desktop.md`）**：
  - 先判形态（Electron ASAR / Web 套壳 / macOS 原生 / Canvas 画布）：Electron 拆包交 REA `analyze_javascript_application`，Web 套壳走 `web_probe.js`，原生动效走高帧率录屏 + `frame_diff.py`。

### 3. 量化测量与深度取证

核心脚本均支持 `--json` 结构化输出，方便零转录进入报告与矩阵：

- **动效节奏**：`python3 scripts/frame_diff.py rec.mp4 --suggest-crop` / `--crop WxH+X+Y` / `--suggest-steps`（自动生成 `walkthrough.py` 草稿时间戳）。
  - 优先报 **cycle length**（缓动转场时长受阈值截尾影响略偏短）；若重复帧告警 >= 2%，重录源片而不强修参数。
- **图像与对比度**：`python3 scripts/image_probe.py bg.png --crop WxH+X+Y --grid 9x20 --contrast '#1E2C28,#FFFFFF'`。
  - `--contrast` 喂背景图或文字带裁片（不要直接喂带文字的整张截图）。
- **资源构成**：`python3 scripts/apk_assets.py base.apk [split.apk ...] --screen login`（屏幕桶是线索不是全量清单；`--extract` 必须 `--out` 到仓库外目录）。
- **功能/技术成分**：`python3 scripts/feature_probe.py <所有 APK 或 .app> --keyword 词干1,词干2`（支持 2 字中文词与 `--whole-word`，支持 `--section dart` 拿 Flutter 完整 Dart 包清单，抬头报 H5 文件数）。
- **操作路径交付**：`python3 scripts/walkthrough.py steps.json --out <仓库外目录> [--report report.json]`——默认按 `clip` 真正裁出独立短视频片段（不泄露前后无关画面）、按来源自动标 `[device]` / `[browser]` / `[self-audit]`、支持渲染每步 `[persona-sim]` 群体批注。
- **深水区协同 REA（`references/rea.md`）**：静态脚本到上限（iOS nib UI 树、Electron ASAR、H5 模块图、版本对比、SQLite Schema、原生/WASM 追踪）时直接移交 REA 只读能力；⛔ 竞品禁用 Frida 注入与改包。

### 4. 证据纪律（防编造底线，不搞免责废话）

进入 C 档先读 `references/feature-research.md`。以下四条随时生效：
- **结论带来源标签**：`[device]` 真机实测 / `[browser]` 浏览器实测 / `[package]` 包内文件 / `[public-source]` 官方资料 / `[user-report]` 用户说法 / `[persona-sim]` 基于真实界面的多群体视角推演 / `[inferred]` 推断。
- **`[package]` ≠ 功能已上线**：包内字符串或代码只证明字节存在，断言功能对当前用户可用需 `[device]` 或 `[browser]` 兜底。
- **架构类结论（端侧/云端）默认 `[inferred]` / `PLAUSIBLE`**，除非有直接运行证据或官方文档明确证实；离线测试前确认 Wi-Fi 与移动数据均已断开（`pitfalls` 第 37 条）。
- **敢给清晰判断，同时写清前提**：输出结论前置、证据可追溯，报告结尾附 **PASS / PLAUSIBLE / SKIP** 三态表，不把推断升格成 PASS，也不把明确结论稀释成空话。

### 5. 交付与闭环（让大模型做出更好成品 + 反向体检自己）

- **A 档（拆标杆）**：先给实测结论与机制拆解，再按 `references/ai-handoff-spec.md` 输出 **AI-Ready 超越重构规格包**（Token/材质 + 动效物理参数 + 完整状态机 + 保留/剔除/超越指令 + 拿本工具反验我方成品的命令）。
- **B 档（精准对标）**：输出任意 N 产品的**横向决策矩阵**（共同基线 / 核心分歧 / 结合约束的推荐路线；严谨模式用 `render_report.py --compare ... --out <目录>` 直接出 Markdown + 离线 HTML）。
- **C 档（功能调研）**：按 `references/feature-research.md` C.4 输出需求、带图/片段操作路径、功能分析、技术剖解与我方落地建议。
- **D 档（我方产品体检 & 多群体优化）**：按 `references/self-audit-personas.md` 先跑客观基线与标杆差距表，再以 3–5 个高张力用户群体锚定真实每步画面走查，输出**共性硬伤 P0 / 群体冲突平衡 P1 / Quick Wins** 并直接转成 AI-Ready 改版规格。

---

## 合规边界（不可逾越）

| 行为 | 规则 |
|---|---|
| 分析机制、时长、色值、结构、包内明文文件 | ✅ 核心用途 |
| 沉淀机制与超越规格，自己重新实现并验收 | ✅ |
| 截图 / 裁剪片段用于分析、对照与我方体检 | ✅ 标注来源，存仓库外 |
| 读用户自装在 Apple Silicon Mac 上的 iPhone App / 本机已装桌面 App | ✅ 明文只读；不碰 FairPlay 加密段、`SC_Info` 与 `iTunesMetadata.plist` |
| 从公开渠道下载免费 APK / 首次运行 `npx rea-agents` | ⚠️ 先征求同意，下载后核版本 |
| 替用户登录商店账号、下付费/锁区包、绕过付费墙 | ⛔ 绝不 |
| 把竞品素材或原始日志搬进我方产品或提交进仓库 | ⛔ 绝不 |
| 对竞品使用 Frida 动态注入、改包、破 DRM 或探测/重放发现的接口 | ⛔ 绝不 |

---

## 参考文件（按需加载，不必全读）

- `references/pitfalls.md` — 踩坑清单（**顶部有按任务路由的 20 行速查表**，只读当前任务对应的几条）
- `references/ai-handoff-spec.md` — **AI-Ready 超越重构规格包**与下游 Skill 衔接、反验闭环
- `references/self-audit-personas.md` — **D 档：我方产品反向体检 + 多用户群体视角走查协议**
- `references/feature-research.md` — **C 档：功能调研全流程**（证据纪律、可达性、真机日志与操作路径）
- `references/research-workflow.md` — L1–L5 深度、机制饱和选目标、快拆 vs 严谨模式
- `references/rea.md` — **REA 7.0 深度协同**（双 Skill 路由、iOS nib / Electron / H5 / SQLite 四大场景、禁 Frida 边界）
- `references/android.md` / `references/ios.md` / `references/web.md` / `references/desktop.md` — 四端采集与操作手册
- `references/apk-analysis.md` / `references/code-tracing.md` / `references/web-code-tracing.md` — 静态画像与定向代码追踪
- `references/evidence-format.md` — `report.json` 格式、`check_report.py` 与 `render_report.py`
