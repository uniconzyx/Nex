# 01 · 界面令牌与玻璃层

> 开发到 UI 时读这篇。读完不必再读 `liquidglass.css` 全文（3500+ 行）。

## 一、颜色只有一个源

`frontend/src/styles/liquidglass.css` 的 `.km-app{}` 是**唯一色源**。新组件一律
`var(--km-xxx, 兜底值)`，**不许写死色值**。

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
