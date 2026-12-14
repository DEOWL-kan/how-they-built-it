# 桌面端产品拆解指南（macOS / Electron / Web 套壳）

覆盖 Linear、Raycast、Arc、Figma Desktop 等桌面产品的 UI、动效与功能拆解。**不要预先猜对方用什么技术栈**，先判形态再选工具。

## 1. 先判桌面应用形态（macOS）

对用户本机已装的应用（只读 `/Applications/<App>.app`，不改包、不碰用户个人数据目录）：

| 快速迹象 | 常见形态 | 最省力的拆解路线 |
|---|---|---|
| `Contents/Resources/app.asar` 或 `Electron Framework` | **Electron / Web 技术栈** | **行为与动效**：录屏 → `frame_diff.py`；**结构与模块**：交给 REA `analyze_javascript_application` 直接拆 ASAR 模块图、路由与 IPC（`references/rea.md`） |
| 存在公开 Web 版（且同源同步更新，如 Linear / Figma / Notion） | **Web + 桌面壳** | 直接拆 Web 版：`web_probe.js`（含 `webProbeDiff` 双态 Diff）+ `tools/web-capture`；⚠️ 注明桌面端与 Web 端可能存在快捷键、窗口栏、本地文件能力差异 |
| `Contents/Resources/*.nib` / `.storyboardc` / `Assets.car` / Swift/AppKit 框架 | **macOS 原生 App** | **视觉/动效**：录屏 → `frame_diff.py`、截图 → `image_probe.py`；**nib 控件树**：REA `decode-interface-builder`；SwiftUI/纯代码界面无 nib 时以录屏+像素测量为主 |
| 核心交互全在 `<canvas>` / WebGL / Metal 画布内 | **自绘画布引擎** | DOM 探针看不到画布内部：测缩放/滚动/悬停前后的视口坐标响应与录屏帧差，结合公开工程文章与打包资源线索交叉判断，不可测部分标 `[inferred]` |

## 2. 桌面端动效与视觉测量要点

- **录屏条件写清楚**：记下窗口尺寸、屏幕缩放比（1× / 2× Retina）和录屏帧率（macOS 自带录屏或 QuickTime 录 60fps 源片更稳）。
- **切掉桌面干扰**：`frame_diff.py` 务必用 `--crop`（或先 `--suggest-crop`）裁掉菜单栏时钟、光标闪动和桌面壁纸。
- **交互状态拆解**：侧边栏折叠、命令面板弹出、列表 hover/focus、拖拽排序这类微交互，用高帧率短录屏（3–5 秒）配合 `--fps 30` 测量，再按 `references/ai-handoff-spec.md` 转成弹簧/贝塞尔曲线与双态规格。

## 3. 边界

- 遵循本仓库同一合规边界：只读用户本机已装或公开可访问的合法版本，不绕激活/付费、不对竞品注入 Frida、不提取竞品素材进我方产品或仓库。
- 不要把桌面端本地目录里的用户缓存、数据库个人记录、登录态文件放进分析报告。
