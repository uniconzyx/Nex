# 02 · 内容与生成管线

> 改 `content/`、题库、知识点时读这篇。

## 一、哪些是源，哪些是产物

| 位置 | 性质 |
|---|---|
| `content/<subject>/<chapter>/` | **源**，手写 |
| `frontend/src/data/exercises.ts` | 产物，禁止手改 |
| `frontend/src/data/clangUnits.ts` | 产物，禁止手改 |
| `frontend/src/data/chapterContent.ts` | 产物，禁止手改 |
| `frontend/src/data/concepts/*.ts` | 产物，禁止手改 |
| `frontend/src/data/viz/*.ts` | 产物，禁止手改 |
| `frontend/src/data/reexam.ts` | 产物，禁止手改 |

改源不改产物 → CI `content-health` 报「生成物与 content/ 不同步」。

## 二、四个生成器，缺一不可

```bash
python server/scripts/gen_exercise_bundle.py   # exercises.ts + clangUnits.ts
python scripts/gen_chapter_content.py          # chapterContent.ts
python scripts/gen_concept_viz.py              # viz/data.js + viz/*.ts
python scripts/gen_concept_docs.py             # concepts/*.ts + meta.ts
```

**顺序无所谓，但四个都要跑**。只跑前两个是历史事故来源：
`chapterContent.ts` 与 `concepts/*.ts` 曾长期滞后。

## 三、每章 7 类文件（缺一不可）

见 `CONTRIBUTING.md` §2。核心几条：

- `meta.json` 的 `note` 题数必须与 `exercises.json` 实际条数一致。
- 每条真题的参考代码必须能通过语法检查（CI 会跑）。
- `concept/*.md` 必须含三视角（是什么 / 为什么 / 怎么用）。

## 四、"有数据、没入口"是最隐蔽的 bug

数据齐了但 UI 选不到，历史上真实发生过（`discrete-math` 三章齐全，整科没进
`BUNDLE` / `SUBJECTS`）。新增学科必须四处都登记：

1. `content/manifest.*` 里加学科
2. 生成器白名单（`gen_exercise_bundle.py` 的 `COURSE_TITLES` 等）
3. 前端 `SUBJECTS` 列表
4. 题库筛选 / 剧情 / 辅助面板的入口

CI 有 `verify_subject_reach.py` 守这条链，改完先本地跑一遍。

## 五、裸 NUL 会让后端整批播种失败

讲「C 字符串以 `\0` 结尾」时把转义写成裸 NUL 字节 → 前端只是不可见，
PostgreSQL 的 UTF8 列**整批导入失败**。CI 的 `verify_no_nul.py` 会拦。

写这类内容用 `\0` 的字面文本（`\\0`），不要真的写入 0x00。

## 六、后端播种

```bash
# 服务器/容器里
python server/scripts/seed_and_import_bank.py
```

新增学科要同时改该脚本的**学科白名单与 COURSE_TITLES**，否则 `KeyError`。
容器内跑要先把脚本 `docker cp` 进去，仓库里的改动不会自动生效。

## 七、改完的自检顺序

```bash
python server/scripts/verify_exercises.py     # 字段 / 链接 / 代码语法 / meta 自洽
python scripts/verify_subject_reach.py        # 学科入口闭环
python scripts/verify_no_nul.py               # 裸 NUL
# 再跑四个生成器，确认 git status 干净
```
