# ROADMAP

## 2026-12-14 现状与下一步（1.3.0）

### 已具备能力

- **四种模式（快拆 + 严谨双轨）**：
  - **A. 拆标杆（UI / 动效 / 单屏或连续流）**：实测数值 + 机制分析 + **AI-Ready 超越重构规格包**（`references/ai-handoff-spec.md`），可直接喂给下游设计/开发大模型做出更好成品，并用同一套脚本反向验收。
  - **B. 精准找参考 & 横向竞品对标**：取消「3 个参考」写死，采用**广度快筛 + 代表深拆 + 机制饱和停机**，支持任意 N 款产品横向对比矩阵（`scripts/render_report.py --compare`）。
  - **C. 功能与技术剖析**：需求、操作路径（`walkthrough.py` 真正按 `clip` 裁剪独立短视频片段，按来源自动标 `[device]`/`[browser]`）、功能状态与技术剖解。
  - **D. 我方产品反向体检 & 多用户群体走查**：拿同一套测量尺子体检我方产品 + 对标标杆差距（`render_report.py --self`）+ 3–5 个高张力用户群体锚定真实画面的逐屏走查与冲突平衡（`references/self-audit-personas.md`，`walkthrough.py` 原生渲染每步 `[persona-sim]` 批注）。
- **四端覆盖与深度协同**：
  - Android（`apk_assets` 支持多 APK / `apk_profile` / `feature_probe` / 真机）
  - iOS（Mac 上自装 iPhone App；`read_macho_plain` 磁盘跳过加密段；补齐 RN `.jsbundle`；`preflight --ios`）
  - Web（`web_probe.js` 含 **`webProbeDiff` 双态 CSS Diff**；`tools/web-capture` 离线 HAR 免 Playwright、`waitForState`、`--export-walkthrough`、WS/SSE 候选动作关联）
  - 桌面端（`references/desktop.md`：Electron ASAR / Web 套壳 / macOS 原生 / Canvas 分流）
  - **REA 7.0 深度协同**（`references/rea.md`：双 Skill 主从路由、iOS nib / Electron / H5+版本对比 / SQLite Schema 四大场景、竞品禁用 Frida 清晰边界）。
- **结构化闭环与质量**：
  - 五大核心分析脚本均支持 `--json`；`render_report.py` 直接由校验后的 `report.json` 渲染决策前置 Markdown 与离线 HTML，消除双写漂移；
  - GitHub Actions 核心 CI（Python 3.8 语法 + 回归套件 + 示例渲染 + JS 语法）；
  - 52 个变异验证回归样本、43 条带按任务速查索引的 `pitfalls.md`、全新盲测留出集 `evals/trigger-eval-holdout-3.json`。

### 仍存在的真实缺口

**真实设备与端到端实跑**
- [ ] iOS 设备侧（QuickTime 录屏帧率、XCUITest 无障碍树、`rvictl` 抓包）仍缺真实 iPhone 实测。
- [ ] 鸿蒙暂未覆盖（待有真实目标产品和设备样本后再做）。
- [ ] 新留出集 `evals/trigger-eval-holdout-3.json`（20 条，含多竞品矩阵 / AI-Ready 重构 / 我方体检+群体走查 / 桌面端 / REA 边界）待跑真实宿主路由评测。
- [ ] REA 7.0 的 Electron ASAR、`compare-application-versions`、`inspect-sqlite-database` 与 Ghidra 原生 xrefs 待在本机升级 Node ≥ 26.12.1 或对应环境后实跑验证。

**测量与静态分析边界（刻意不靠猜测硬修）**
- [ ] 缓动转场时长读数受尾部慢变化影响仍略偏短（周期更稳）；重复帧只报警不强修。
- [ ] API 路径只认完整字符串，拼接 URL、运行时下发 H5、加密离线包仍不可见；App 端不拦截 TLS/不绕证书锁定，端云架构无直证时保持 `PLAUSIBLE`。
- [ ] Flutter iOS 上架包 `package:` URI 可能被剥离/混淆，需结合 `.bundle` 与框架名交叉核对。

**分发**
- [ ] Codex 识别根目录 skill 依赖 `.claude-plugin/plugin.json` 的 `"skills": "./."`，每次 Codex 大版本升级后需隔离复测（`pitfalls` 第 39 条）。

### 建议优先做

1. 拿你正在做的真实产品页面/功能，实跑一次完整 **B+D+A 闭环**（多竞品矩阵 → 我方体检与群体走查 → AI-Ready 规格交模型改版 → 实测反验）。
2. 在升级 Node 后实测 REA 7.0 的 Electron ASAR 与版本对比流，把真实限制回写 `references/rea.md`。
3. 跑一轮 `evals/trigger-eval-holdout-3.json` 盲测精简后的 `SKILL.md` description。

> 历史演进记录（2026-09 至 2026-10-20 的早期调研与九轮评审详情）保存在 `git log` 与 `CHANGELOG.md`，不再堆叠在本文件以免与当前状态冲突。
