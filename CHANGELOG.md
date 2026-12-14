# CHANGELOG

更新方法见 README「更新」一节。只记对使用者有影响的变化；完整历史看 `git log`。
标题里的版本号必须等于 `.claude-plugin/plugin.json` 的 `version`（回归测试会检查），插件靠它判断有没有更新。

## 1.3.1 · 2026-12-14

- 首次实跑 5 款线上搜索弹窗 + 交付页暗黑截屏验收后立刻修复（pitfall 44）：
  - `render_report.py` / `walkthrough.py` 暗黑 `@media` 规则移至样式表末尾，修复深色模式下表头、`.self-col` 与 `.persona` 出现白字浅底的问题，并去掉 `PROPOSAL (proposal)` 冗余后缀。
  - `web_probe.js` 的 `webProbeDiff` 在任一快照 `truncated: true` 时显式输出警告，防止 `body` 截断漂移误读成新增弹窗节点。

## 1.3.0 · 2026-12-14

- **不限数量精准调研与多竞品决策矩阵**：取消「3 个参考」写死，改为两层漏斗 + 机制饱和停机；新增 `scripts/render_report.py`，直接从校验后的 `report.json` 渲染单报告或任意 N 产品横向对比 / `--self` 我方差距矩阵（Markdown + 单文件离线 HTML）。
- **AI-Ready 超越重构规格包**：新增 `references/ai-handoff-spec.md`，拆完 UI/动效/功能直接产出 Token/材质、动效物理编排、完整状态机、保留/剔除/超越指令与反验命令；`web_probe.js` 新增 `webProbeDiff(before, after)` 双态 CSS Diff，`image_probe.py` 新增 `--crop` 与横纵双向 RGB 颗粒检测，`frame_diff.py` 新增 `--suggest-steps`。
- **D 档我方产品反向体检 & 多用户群体走查**：新增 `references/self-audit-personas.md`；`walkthrough.py` 默认按 `clip` 真正裁出独立短视频片段（不再整段复制原片）、自动解析 `[device]`/`[browser]`/`[self-audit]` 标签并支持每步 `[persona-sim]` 批注。
- **REA 7.0 深度协同 & 桌面端指南**：重写 `references/rea.md`（双 Skill 主从路由、iOS nib / Electron ASAR / H5 与版本对比 / SQLite Schema 四大场景、清晰禁 Frida 红线）；新增 `references/desktop.md` 与 `preflight.py --ios`。
- **结构化 `--json`、真 Bug 修复与减负**：五大核心脚本补 `--json`；修复帧差分段浮点漂移（pitfall 41）、`--crop`+`--suggest-crop` 坐标错位、短中文关键词过滤与 88 字截断、`libdriver.so` 误判 Rive、iOS 漏扫 RN `.jsbundle` 与 `.bin` 误标 ML 模型、`read_macho_plain` 磁盘跳过加密段、`apk_assets` 多包与仓库外保护、`web-capture` 离线 HAR 免 Playwright 与 `waitForState`；瘦身 `SKILL.md` description、为 `pitfalls.md` 加按任务速查索引、补齐 `.github/workflows/ci.yml` 与盲测集 `evals/trigger-eval-holdout-3.json`。

## 1.2.0 · 2026-10-20

- **iOS 能读包了**（限 Apple Silicon Mac 上用户自装的 iPhone App）：新增 `scripts/ios_bundle.py`；`feature_probe.py` 接受 `.app` 目录，
  加密段置空后才读，永不读 `iTunesMetadata.plist`。见 `references/ios.md`。
- `feature_probe.py --section dart`：Flutter 的 Dart 包完整清单（Android `libapp.so` 与 iOS `App.framework/App`）。
- `walkthrough.py` 每一步可以用自己的录屏；`check_report.py --walkthrough steps.json` 核对每步挂的证据。
- `references/rea.md` 新增「配合 REA 有没有质的提升」；README 重写。

## 1.1.0 · 2026-10-20

- 可以作为 **Claude Code 插件**和 **Codex 插件**安装与更新（README「安装」「更新」）。两个平台共用 `.claude-plugin/plugin.json`。
- SKILL.md 写明脚本路径相对技能目录，不是用户的项目目录。

## 1.0.0 · 2026-10-20（插件化之前的基线）

- 「现状与不足」整理进 `ROADMAP.md` 顶部。
- `feature_probe.py` 读到 H5 或 Flutter 时，提示下一步可以怎么用 REA（`references/rea.md` 新增「怎么搭配」一节）。
- README 新增「更新」一节；新增本文件。

## 2026-10-15 · PR #10

- 功能调研报告**必须有操作路径**：1、2、3、4 编号步骤，每步截图 + 录屏片段。新增 `scripts/walkthrough.py`，
  生成 `walkthrough.html`（可播放片段）和 `walkthrough.md`。
- 撤回 #8 对 `frame_diff.py` 时间轴的改动：ffmpeg 自己的 `-ss`/`select`/`showinfo` 都从首帧算，旧版本来就对（pitfalls 第 36 条）。
- 截帧不要用 `ffmpeg -ss T -frames:v 1`：变帧率录屏会给出 T 之后的下一次变化。

## 2026-10-15 · PR #9

- 接入 [REA](https://github.com/morluto/rea) 作为可选深挖工具，附实测限制（`references/rea.md`）。
- `preflight.py --android-static` 检查 `rea`。

## 2026-10-14 · PR #8

- `feature_probe.py` 读随包 H5（`.js/.mjs/.html/.htm`）和 assets 里的离线包 zip，抬头报告读到的 H5 文件数。
- 文档补上：飞行模式不等于离线（pitfalls 第 37 条）、logcat 环形缓冲会覆盖（第 38 条）。
