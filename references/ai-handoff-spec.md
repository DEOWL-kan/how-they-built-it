# AI-Ready 超越重构规格包（把拆解变成大模型能做出更好效果的输入）

拆解的终点不是“一份好看的分析报告”，而是让下游设计/开发大模型（Claude / Gemini / Codex / Stitch 等）**照着做出比竞品更好的界面、动效和功能**，而不是做出“廉价平替”或连竞品缺陷一起抄的像素复制品。

## 为什么普通拆解直接喂大模型效果还是差

1. 只有零散数字，没有结构化 **Token + 布局骨架 + 材质绘制决策**，模型会回退到默认圆角卡片和廉价灰阶。
2. 动效只写“约 2.7 秒缓动”，没给 **触发 → 分段时序 → 缓动/弹簧参数 → 打断行为**，模型只会写 `transition: all 0.3s ease`。
3. 只描述正常态，没给 **双态差异（hover/focus/loading/empty/error）**，模型上线后异常态全崩。
4. 只写“竞品怎么做”，没写 **“保留什么、剔除什么缺陷、怎么超越”**，模型要么照抄竞品毛病，要么自由发挥跑偏。

---

## 标准输出模板（直接喂给下游大模型）

拆完 UI / 动效 / 功能后，按以下 5 块输出一份紧凑规格包（按需取舍，纯视觉任务跳过无关后端项）：

```markdown
# <目标界面/组件/功能> · AI-Ready 超越重构规格

## 1. 视觉与设计系统契约（Tokens & Material）
- **布局骨架**：视口/断点、容器最大宽、核心区域占比、留白节奏（附实测 rect/padding/gap）
- **排版字阶**：字体族、标题/正文/辅助信息的 `size / weight / line-height / tracking`、`tabular-nums`
- **色彩与表面层级**：底色、表面层、描边、主/次文字色、强调色（注明我方品牌替换后的 hex 与重算对比度）
- **背景与材质绘制决策**：`纯代码绘制（CSS/Flutter/SwiftUI 渐变+光斑坐标）` 或 `必须用图片/Lottie/Shader`（附 `image_probe.py` 颗粒与光斑实测依据）

## 2. 动效编排与物理手感（Motion Choreography）
| 阶段 | 触发源 | 动什么属性（仅 transform/opacity 等 GPU 安全属性） | 时长 / 延迟 / 错峰 | 曲线 / 弹簧参数 | 中途打断与降级 |
|---|---|---|---|---|---|
| 入场 | 首次挂载 | opacity 0→1, translateY 8px→0 | 260ms, stagger 40ms | `cubic-bezier(0.22, 1, 0.36, 1)` 或 spring(stiffness, damping) | 快速返回时直接反转；`prefers-reduced-motion` 改 120ms 淡入 |
| 状态切换 | 点击/悬停 | ... | ... | ... | ... |

> 数值来源注明：Web `getAnimations()` 实测 / `frame_diff.py` 曲线推算（标 `[inferred]`）/ 我方调优建议（标 `[proposal]`）。

## 3. 完整交互状态机（Component State Matrix）
（Web 端先跑 `webProbeDiff(defaultSnap, stateSnap)` 直接拿精确变更属性，不靠猜）

| 状态 | 视觉/属性变化（相对默认态） | 文案/反馈 | 允许动作 & 恢复路径 |
|---|---|---|---|
| `default` | 基准态 | — | 主入口可点 |
| `hover / focus` | 例：`border-color`、阴影、焦点环 | — | 键盘可达 |
| `active / press` | 例：`scale(0.98)` 90ms | 触觉/微反馈 | — |
| `loading / streaming` | 骨架屏或逐字流出，禁重复提交 | 明确等待预期 | 支持取消 |
| `empty` | 引导态 + 单一主动作 | 一句话说明下一步 | 不留死胡同 |
| `error / offline` | 保留用户输入，局部报错 | 具体原因 + 一键重试 | 绝不清空用户内容 |

## 4. 保留 / 剔除 / 超越指令（Elevation & Anti-Slop）
- **必须保留的核心机制**（之所以“高级/顺手”的底层规律）：
  - 例：光斑偏离中轴（30%×25%）营造空间感；底部深色过渡内置按钮压暗层
- **明确剔除的竞品缺陷**（实测抓出的硬伤，绝不照抄）：
  - 例：竞品白字在亮区对比度仅 1.62 不达标；竞品流程多 1 次无意义确认弹窗
- **结合我方品牌的超越点**：
  - 例：换我方主色后保证全文字区对比度 >= 4.5；把首次可见反馈压到 200ms 内；补齐键盘快捷键与断网草稿保留
- **Anti-Slop 护栏（禁止下游大模型退化）**：
  - ⛔ 禁止退回通用白底灰框卡片、默认 `ease`/`linear` 过渡、未测对比度的毛玻璃、无意义装饰图标或假数据占位

## 5. 客观验收闭环（用同一把尺子反验我方成品）
下游大模型实现完后，直接拿本工具对**我方成品**实跑校验，不达标则针对性返工：
1. **视觉与对比度**：`python3 scripts/image_probe.py <我方成品背景/裁片> --crop <文字带> --contrast '<我方文字色>'` → 确认无对比度硬伤、颗粒/渐变符合预期。
2. **布局与双态**：在浏览器跑 `webProbe` + `webProbeDiff(before, after)` → 核对字阶、间距、hover/focus/dark/窄视口变更属性与规格一致。
3. **动效节奏**：录屏跑 `python3 scripts/frame_diff.py <我方录屏.mp4> --crop <区域> --json` → 核对入场/切换/循环时长与曲线形态，无掉帧硬切或死锁静止。
4. **体验走查**：按 `references/self-audit-personas.md` 用关键用户群体快速复核一遍。
```

---

## 衔接下游设计 / 编码 Skill

产出的规格包可直接无缝接力给以下专职 Skill（按项目技术栈选，不在本仓库重复造轮子）：

- **设计系统沉淀**：`design-md`（把第 1 块落成项目 `DESIGN.md`）
- **Web 前端实现与去 AI 味精修**：`frontend-design` / `impeccable-design-polish` / `minimalist-ui` / `emilkowalski-motion` / `gsap`
- **移动端原生实现**：`swiftui-design` / `apple-hig` / `flutter-animating-apps`
- **产品需求落地**：`create-prd` / `user-stories`（把状态机、边界与异常验收直接转成 PRD 与验收用例）
