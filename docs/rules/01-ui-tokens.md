# 01 · 界面令牌与玻璃层

> 开发到 UI 时读这篇。读完不必再读 `liquidglass.css` 全文（3500+ 行）。

## 一、颜色只有三个定义点

**新增色值不许写在使用它的文件里**，一律引用下面的定义点；三条通道各有归属，别混用。

| 定义点 | 管什么 | 怎么用 |
|---|---|---|
| `frontend/src/styles/liquidglass.css` 的 `.km-app{}` | 全局 UI 令牌 | CSS 里写 `var(--km-accent)`，可带兜底 `var(--km-accent, #5db4e5)` |
| `frontend/src/lib/theme.ts` | TS 里的语义色（判题五态、稀有度、情绪、职级、通过徽标） | `import { TONE_COLORS } from '../lib/theme'` |
| `frontend/src/components/lab/kit.tsx` 的 `C` | 实验台（lab）区，对应 CSS 侧 `--kmlab-*` | `import { C } from './kit'`，用 `C.mintDeep` |

**为什么 TS 需要单独一个源**：有些颜色必须以字符串进 JS —— SVG 渐变 `stopColor`、
canvas 绘制参数、`style={{ color }}` 的状态映射。CSS 变量读不到（`getComputedStyle`
只能在浏览器里跑，且拿不到 `.km-app` 之外的继承值），所以只能有一份字面量。
这份字面量集中放，改主题时才不用全仓搜索。

常查的几组（值以文件为准，别照抄本文档）：

| 令牌 | 用途 |
|---|---|
| `--km-accent` | 主冰蓝，高亮、发光、进度 |
| `--km-accent-ink` | 浅玻璃底上的深冰蓝，用于小字与 HUD 角标 |
| `--km-glow` | 辉光阴影 |
| `--km-line2` | 分隔线、细描边 |
| `--km-surf1` | 面板/卡片底色 |

深色主题由 `.km-app[data-km-theme='dark']` 换值，**不要另写一套 dark 变量**，
也不要在组件里判断主题后传色值。

⚠️ `theme.ts` 里的颜色**不随主题切换**（JS 读不到运行时变量值）。所以那里只放
「含义固定、不该跟着主题变」的色；需要随主题走的，用 CSS 令牌。

### 豁免：唯一两个例外的写法

1. **色彩定义点本身**：`lib/theme.ts`、`components/lab/kit.tsx` —— 由脚本白名单放行。
2. **SVG 绘图参数**：在文件前 30 行写 `rule:allow-color-file` 并说明理由。
   目前只有 `components/MonsterSprite.tsx`（描边 `#25384c`、眼白 `#fdfdff`）。
   它必须豁免而不是改用变量，原因见第六节：`outerHTML` 固化拿不到 `var()`。

`scripts/verify_agent_rules.py` 会把这两个例外**在输出里列出来**，不是静默放过。

## 二、裸写 `.km-main` 会压掉窄屏

窄屏的响应式规则写在 `@media` 里，选择器强度依赖 `.km-app .km-main`。如果新写一条
裸 `.km-main { ... }`，特异性会盖掉媒体查询，手机上直接错版。**改主容器一律带
`.km-app` 前缀**。

## 三、玻璃与 `backdrop-filter`

现状：全项目 10 个文件、50+ 处 `backdrop-filter`（`liquidglass.css` 33 处最集中）。
**不是"禁止使用"，而是"新增要付代价"**：

- 大面层叠 + 多层 `backdrop-filter` 会在 WebView2 / 低端安卓上走 GPU 合成失败，
  历史事故是 **EXE 白屏黑屏**。判据：`nex-boot.log` 里连 `[api_probe]` 都没有。
- 新增前先问：能不能用 `background: rgba(...)` + 细描边替代？
- 必须用时，别在**滚动容器内部**堆多层，别套在 `will-change: transform` 的动画层上。
- 桌面已经用 `--disable-gpu-compositing --in-process-gpu` 兜底，但不要依赖它。

## 四、z-index 分层（照抄，别自创）

| 层 | z-index | 例子 |
|---|---|---|
| 背景氛围（扫描线） | 9998 | `body::before` |
| 扫描光带 | 9999 | `body::after` |
| 切页闪光 | 9997 | `.km-cyber-flash` |
| 数据流（装饰） | 2 | `.km-cyber-drops` |
| 常规内容 | 0~1 | 页面主体 |

新浮层插在 9000 以上会挡住扫描线；插在 2 以下会被数据流压住。

## 五、全屏浮层必须 Portal

`.km-app` 带 `backdrop-filter` / `transform`，会创建**包含块**，
子元素的 `position:fixed` 不再相对视口 → 弹窗跑到卡片角落（踩过两次）。

```tsx
createPortal(<div className="km-modal" />, document.body)
```

Portal 出去后脱离 `.km-app`，**必须同步主题**：

```tsx
useEffect(() => {
  document.body.dataset.kmTheme = theme;
}, [theme]);
```

## 六、SVG 进灯箱要固化样式

`outerHTML` 搬进灯箱会丢外部 CSS，必须逐元素把 computed 的
`fill / stroke / color / font-*` 写成内联属性，否则一片黑。

## 七、动效

- 尊重 `prefers-reduced-motion` 与设置里的 `data-km-motion`（`motion.css` 管）。
- 新增循环动画必须加进 reduce 兜底列表，否则用户关了动效还在闪。
- 赛博氛围层分层开关在 `main.tsx`，**新增一层就加一个独立类**，
  不要塞进已有的类里（会失去单层回退能力）。
- 类名禁忌：开关类与元素类**不能用同一个名字**。`html.km-cyber-rain` +
  `.km-cyber-rain{display:none}` 会让 `display:none` 命中 `<html>`，整页消失。
