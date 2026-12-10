/**
 * TS 侧语义色彩的**唯一来源**。
 *
 * 为什么需要这个文件：CSS 令牌（`liquidglass.css` 的 `.km-app{}`）只能在样式表里用，
 * 而有些颜色必须以字符串形式进 JS —— 例如 SVG 渐变 `stopColor`、canvas 绘制参数、
 * 内联 style 的状态色映射。这类色值如果散落在各文件里，改一处主题就要全仓搜索。
 *
 * 约定：
 * 1. **新增语义色只能加在这里**，不要再往业务文件里直接写十六进制；
 * 2. 每个色值后面的注释标出与 CSS 令牌的对应关系（`= --km-xxx` 表示同值可直接互换，
 *    `≈ --km-xxx` 表示相近但取值不同，是历史遗留，视觉统一前**不要擅自合并**；
 *    无对应令牌的说明它只服务于该场景，不进 CSS 侧）；
 * 3. 本文件由 `scripts/verify_agent_rules.py` 列入色值白名单，是全仓唯一豁免点。
 *
 * 注意：这里的颜色不随明暗主题切换。因为明暗切换靠 `.km-app` 上的 CSS 变量覆写，
 * JS 读不到运行时变量值。所以 TS 侧颜色**只承载不随主题变化的语义**
 * （判题成败、稀有度、情绪、职级这类"含义固定"的色），需要跟着主题走的颜色请用 CSS 令牌。
 */

/* ── 判题结果五态 ────────────────────────────────────────────────────────
 * 消费方：GoJudgeClient（映射表）、JudgePanel（渲染）
 * 底色 / 前景 / 描边三件套。前景色深于 `--km-ok` 等令牌，是为了在浅色底上
 * 达到 4.5:1 的正文对比度；令牌那组是图标与描边用的亮色，两者用途不同。
 */
export interface ToneColor {
  bg: string;
  fg: string;
  border: string;
}

export const TONE_COLORS = {
  /** 通过。fg ≈ --km-ok（更深，为了小字可读） */
  success: { bg: '#ECFDF5', fg: '#047857', border: '#A7F3D0' },
  /** 失败。fg ≈ --km-bad */
  error: { bg: '#FEF2F2', fg: '#B91C1C', border: '#FECACA' },
  /** 超时 / 看门狗。fg ≈ --km-warn-ink */
  warning: { bg: '#FFFBEB', fg: '#B45309', border: '#FDE68A' },
  /** 信息 / 本地直跑 */
  info: { bg: '#EFF6FF', fg: '#1D4ED8', border: '#BFDBFE' },
  /** 中性 / 未知状态兜底。fg = --km-element-dark 的近邻 */
  neutral: { bg: '#F8FAFC', fg: '#475569', border: '#E2E8F0' },
} as const satisfies Record<string, ToneColor>;

/**
 * 分类通过的徽标（EmploymentPage 八股分区）。
 *
 * ⚠️ 与 `TONE_COLORS.success` 是**两套绿**：这里更鲜（#15803D），判题面板更柔（#047857）。
 * 属于视觉统一时该合并的历史遗留，但合并会改变现有观感，所以在没有视觉评审前保持原样。
 */
export const PASS_BADGE = {
  bg: '#F0FDF4',
  fg: '#15803D',
  border: '#BBF7D0',
} as const satisfies ToneColor;

/* ── 怪物稀有度 ──────────────────────────────────────────────────────────
 * 消费方：gameTypes（RARITY_META 拼装）、MonsterSprite（SVG 渐变 stop / 描边）
 * ring 是带透明度的光环，与 color 同源，改色时两者要一起改。
 */
export const RARITY_COLOR = {
  /** 普通。≈ --km-rarity-normal（更偏灰蓝） */
  common: { color: '#7f9bb5', ring: 'rgb(127 155 181 / 0.5)' },
  /** 精英。= --km-primary（同值 #5b9bd5） */
  elite: { color: '#5b9bd5', ring: 'rgb(91 155 213 / 0.55)' },
  /** 首领。≈ --km-epic（更偏紫） */
  boss: { color: '#9b6ed8', ring: 'rgb(155 110 216 / 0.55)' },
  /** 变异。金调，无对应令牌 */
  shiny: { color: '#c9971f', ring: 'rgb(201 151 31 / 0.6)' },
} as const;

/* ── 凯喵情绪光环 ────────────────────────────────────────────────────────
 * 消费方：mood（MOODS.aura）、KaimaoShell & HomePage（注入 --mood-aura）
 * 只作用于头像外圈那层柔光，不参与正文配色。
 */
export const MOOD_AURA = {
  celebrate: '#ffc44d',
  aggrieved: '#93a9cc',
  shy: '#ff9dbf',
  happy: '#ffd05e',
  think: '#7cc0ff',
  idle: '#9ec7f0',
  sleepy: '#8ea6c8',
} as const;

/* ── 求职页标签 ──────────────────────────────────────────────────────────
 * 消费方：EmploymentPage（lvlColor / audColor）
 * 这两个是**分类标签**色，不是状态色，所以不走 TONE_COLORS。
 */
export const LEVEL_COLOR = {
  /** 入门 */
  entry: '#2ea043',
  /** 进阶（默认分支） */
  advanced: '#4f9dff',
  /** 挑战 */
  challenge: '#b98cff',
} as const;

export const AUDIENCE_COLOR = {
  /** 校招 */
  campus: '#11a8a8',
  /** 社招 */
  social: '#e8913a',
  /** 通用（默认分支） */
  general: '#6b7a90',
} as const;

/* ── 实验台（lab）色板 ──────────────────────────────────────────────────
 * ⚠️ 实验台的色彩**不在这里**：它有自己的令牌体系（CSS 侧 `--kmlab-*` 在 lab.css，
 * TS 侧 `C` 在 components/lab/kit.tsx），因为该区域支持明暗双主题、
 * 且大量色值以 `var()` 字符串形式直接进 inline style / SVG。
 * 归口在 kit.tsx 的 `C`，本文件不重复定义。
 */

