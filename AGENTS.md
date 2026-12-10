# Nex · AI 开发底线规则

> 只列最高频、最易错的。细项按需读 `docs/rules/`，不要一次性全读。

## 1 前端命令必须在 `frontend/` 下跑
依赖装在 `frontend/node_modules`，根目录没有。交付前必跑 `npx tsc --noEmit && npx vite build`；
只改源码不 build，桌面 EXE 看不到变化。

## 2 `frontend/src/data/` 是生成物，禁止手改
改了 `content/` 后依次跑：
`gen_exercise_bundle.py` → `gen_chapter_content.py` → `gen_concept_viz.py` → `gen_concept_docs.py`。
漏跑，CI 的 `content-health` 必红。

## 3 视觉铁律
颜色只有三个定义点：CSS 侧 `liquidglass.css` 的 `.km-app{}`、TS 全局语义色 `lib/theme.ts`、
实验台 `components/lab/kit.tsx` 的 `C`。**其余文件一律引用，不许写字面色值**；
真有例外（如 SVG 绘图参数）要在文件前 30 行写 `rule:allow-color-file` 并给理由。
只用 `--km-accent #5b9bd5`、`--km-accent-ink #2f6494`，不引入品红/青/黄撞色。
**禁止新增 `backdrop-filter`** —— WebView2 与低端安卓会输出黑帧。

## 4 全屏浮层必须 Portal
`.km-app` 有 `transform`/`backdrop-filter`，会创建包含块，`position:fixed` 会失效。
一律 `createPortal(node, document.body)`，并同步 `data-km-theme`。

## 5 双端差异
手机顶栏让出 `env(safe-area-inset-top)`、底部操作条让出 `env(safe-area-inset-bottom)`。
`fullscreen: true` 必须同时改 3 处 tauri 配置**和** `prepare_app.py` 模板，否则被重新生成覆盖。

## 6 类型与调试残留
`strict: true` 已开。新增代码禁止 `any`，用具体类型或 `unknown` + 收窄；不留 `console.log`。

## 7 后端验证只用 `server/.venv/Scripts/python.exe`
系统 Python 缺依赖，会给出假失败结论。

## 8 提交
`type(scope): 中文说明`，type ∈ `feat fix refactor perf chore docs test`。
body 写清「改了什么 + 怎么验证的」。
