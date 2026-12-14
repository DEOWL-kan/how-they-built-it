# REA：与 `how-they-built-it` 的深度协同指南

[REA（Reverse Engineer Anything）](https://github.com/morluto/rea)（MIT，npm `rea-agents`，上游已演进至 7.0+，同时提供 `reverse-engineer-anything` Skill、MCP Server 和 CLI）是一套面向 Agent 的深水区逆向取证引擎。

本技能**不强制依赖、不自动安装** REA：核心脚本始终保持 Python 3.8+ 纯标准库。但当用户同时安装了 REA（MCP 或 CLI）时，两者形成 **1+1>2 的双引擎协同**。

---

## 1. 双 Skill 共存时的主从关系（防触发打架）

| 用户的真实目标 | 主控 Skill | REA 的角色 |
|---|---|---|
| **竞品对比、找标杆、产品调研、UI/动效拆解、我方产品体验体检、产出重构规格** | **`how-they-built-it`** | 作为深水区取证子引擎，只在静态脚本碰到天花板时介入回答具体技术问题 |
| **已经拿到 APK/ASAR/二进制，单纯要反编译、追调用链、做协议/格式逆向** | **`reverse-engineer-anything` (REA)** | 直接完成技术逆向任务 |
| **读我方自己的源码** | 普通代码阅读 | 两者都不用 |

> **分工一句话**：`how-they-built-it` 管 **产品问题、横向对比、运行态实测（视觉/动效/录屏/Web 交互）、AI-Ready 重构规格与我方体检**；`REA` 管 **把黑盒安装包/桌面包/数据库拆成白盒结构**。

---

## 2. 四大真正带来质变的协同场景

基于实测（REA 6.5.0，2026-10-14 / 10-20）与上游 7.0 能力清单（未在本机实跑的标注「按需实测」）：

| 场景 | 本仓库核心脚本的天花板 | 交给 REA 带来的质变 | 典型命令 / MCP 能力 |
|---|---|---|---|
| **① iOS UI 拆解（Interface Builder）** | `ios_bundle.py` 看不到 nib 内部控件树 | ⭐ **已实测质变**：把编译后 `.nib`/`.storyboardc` 解成控件树（类名、文案、字体、颜色、约束、outlet、按钮方法名），直接补全 iOS UI 重构规格 | `rea decode-interface-builder "/Applications/X.app/Wrapper/Y.app"`（默认 64 文件封顶，可用 `--max-documents` 调大；SwiftUI/Flutter/纯代码界面无 nib） |
| **② 桌面端 Electron / ASAR** | 核心脚本无专用桌面 JS 打包解析 | ⭐ **直接解锁桌面端**（按需实测）：解析 Electron `app.asar` 模块图、前端路由、preload/IPC 通道与功能种子追踪 | `analyze_javascript_application` + `trace_application_feature`（见 `references/desktop.md`） |
| **③ 混合 App（随包 H5）+ 版本演进对比** | `feature_probe.py` 扫 H5 文本但刻意不从压缩 JS 抠路径 | H5 模块图 + 字面量 `fetch`/`EventSource`/`WebSocket` 识别（已实测）；同产品新旧版静态改动对比（按需实测） | `analyze_javascript_application` / `compare_application_versions`（⚠️ 拼接 URL 同样识别不到） |
| **④ 本地存储模型 + 原生/WASM/JADX 深追** | `feature_probe.py` 只知道打包了 sqlite/onnx，不知表结构和业务是否真调用 | 看随包或自有 SQLite 的 **表结构/Schema**（做离线缓存架构调研极有用）、WASM 导出、JADX 方法追踪、Ghidra 原生 xrefs（均按需实测，依赖本机工具如 Ghidra/WABT/JADX JAR） | `inspect_sqlite_database` / `inspect_wasm_artifact` / `xrefs`（⚠️ 原生调用链属于 **L3 实现链路**，不是 L4） |

**反过来，这几件事继续用我们自己的脚本更好**：
- **Flutter 完整 Dart 依赖清单**：用 `feature_probe.py --section dart`（同一 App 实测拿全 138/138 个包，REA `inspect-dart-aot` 按字母序 500 条截断只出 27 个）；REA 适合补 `identify-flutter-build` 拿快照哈希与引擎 build-id。
- **视觉、动效、对比度、操作路径与横向决策矩阵**：全部在 `how-they-built-it` 内完成。

---

## 3. 怎么接 & 轻量证据回流（不搞重型审批表）

- **MCP（推荐常用）**：用户自行运行 `npx rea-agents setup` 注册 REA MCP 后，Agent 在 `how-they-built-it` 流程里直接按需调用当前连接实际暴露的 REA 只读工具（工具名与参数以当前 MCP schema 为准，不盲猜命名）。
- **CLI（临时用）**：`npx -y rea-agents@latest <命令>`（首次下载运行前先征求用户同意；REA 7.0 对 Node 版本有要求，先看本机 `node -v` 与 `rea doctor`）。
- **怎么回流到报告**：
  - 按**原始证据来源**标标签，而不是把所有 REA 结果一刀切塞进 `[package]`：安装包/ASAR/随包资源 → `[package]`；网页公开脚本 → `[browser]`；历史 HAR → 标明历史导入，不冒充本次现场观察；
  - 定位里简洁写明 **`REA:<工具名>` + 目标文件/符号 + 是否部分覆盖（如 `truncated`/`partial`）** 即可，不需要额外填一堆官僚元字段。
  - ⚠️ 静态调用链、模块图、控件树依然只证明“代码/布局在包里”，是否对当前用户生效仍需运行观察确认。

---

## 4. 唯一硬边界（清晰好守）

REA 上游同时支持静态分析与动态运行观察/插桩。通过 `how-they-built-it` 调研**竞品**时，只守一条不可妥协的红线：

- ⛔ **禁止对竞品使用 Frida 动态注入、改包、绕过验证或重放接口**（如 `instrument-with-frida` / `start_frida_session`）；只允许使用 REA 的**只读分析能力**。
- ⛔ 解包出的 H5/ASAR/反编译产物一律放仓库外临时目录，不提交、不搬运进我方产品；SQLite 分析仅看随包或已授权样本的表结构，不读取或泄露个人业务行。
- ⛔ 商业反编译器（Hopper/IDA/JEB）仅限用户合法授权并自行配置，Agent 不代跑 `setup` 改用户全局配置。
