#!/usr/bin/env python3
"""AI 规则卡点：只校验「本次 diff 的新增行」，存量一律豁免。

为什么只查新增行
----------------
项目存量里 `backdrop-filter` 有 50+ 处、`#000` 有 3 处（且都在 mask-image 里），
如果按「全量禁止」来判，规则第一天就红，之后所有人都会无视它。
所以这里的口径是：**存量不管，新增必须干净**。

只做能 100% 静态判定的项；「浮层是否走 Portal」「动画是否进 reduce 兜底」
这类跨文件语义，交给 docs/rules/04-audit-checklist.md 给审查 Agent 判。

用法
----
    python scripts/verify_agent_rules.py                 # 对比 origin/main
    python scripts/verify_agent_rules.py --base HEAD~1   # 对比上一个提交
    python scripts/verify_agent_rules.py --all           # 巡检：全量报告，不失败

退出码：0 = 通过（或仅警告），1 = 有违规。
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]

# 只查前端手写代码；data/ 是生成物，不归人管
SCAN_PREFIX = "frontend/src/"
SKIP_PREFIXES = (
    "frontend/src/data/",
    "frontend/node_modules/",
)
CODE_SUFFIX = (".ts", ".tsx")
SKIP_SUFFIX = (".bak",)

# (规则名, 正则, 说明)
CODE_RULES = [
    (
        "禁止新增显式 any",
        re.compile(r"(:\s*any\b|<any>|\bas\s+any\b)"),
        "用具体类型或 unknown + 类型收窄",
    ),
    (
        "禁止 console.log 残留",
        re.compile(r"console\.log\s*\("),
        "调试完删掉；console.warn / console.error 可留",
    ),
    (
        "禁止在 TS 里新增 backdrop-filter",
        re.compile(r"backdrop-filter"),
        "玻璃层只写在 liquidglass.css / kaimao.css；TSX 内联会触发 WebView2 黑帧",
    ),
]

HEX_RULE = (
    "新增写死色值",
    re.compile(r"#[0-9a-fA-F]{3,8}\b"),
    "CSS 侧用 var(--km-*)，TS 侧从 lib/theme.ts 引用；色值定义点只有下面两处",
)

# TS 侧色彩定义点：这两个文件允许出现字面色值，其余文件一律引用。
# 为什么不合并成一个：全局 UI 用 lib/theme.ts（配 liquidglass.css 的 .km-app{}），
# 实验台自带一套 --kmlab-* 令牌与明暗双主题，TS 侧入口在 kit.tsx 的 C。
COLOR_SOURCE_FILES = {
    "frontend/src/lib/theme.ts",
    "frontend/src/components/lab/kit.tsx",
}

# 文件级豁免：写在文件前 30 行内即可让该文件的**色值规则**失效（不动 any / console.log）。
# 只给「色值本就是绘图参数、且换成变量会真的坏掉」的文件用，例如 MonsterSprite 的 SVG。
ALLOW_COLOR_FILE_MARKER = "rule:allow-color-file"
MARKER_SCAN_LINES = 30


def git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def pick_base(user_base: str | None) -> str | None:
    """返回可用的 diff 基线；都不行返回 None（脚本会跳过，不阻塞 CI）。"""
    candidates = []
    if user_base:
        candidates.append(user_base)
    candidates += ["origin/main", "origin/HEAD", "HEAD~1"]
    for base in candidates:
        r = git("rev-parse", "--verify", "--quiet", f"{base}^{{commit}}")
        if r.returncode == 0 and r.stdout.strip():
            return base
    return None


def collect_added_lines(base: str) -> dict[str, list[tuple[int, str]]]:
    """解析 unified=0 diff，得到「文件 -> [(新行号, 行内容)]」。"""
    r = git(
        "diff",
        "-U0",
        "--diff-filter=ACMR",
        f"{base}...HEAD" if base != "HEAD~1" else "HEAD~1",
        "--",
        SCAN_PREFIX,
    )
    if r.returncode != 0 or not r.stdout:
        return {}

    files: dict[str, list[tuple[int, str]]] = {}
    cur: str | None = None
    lineno = 0
    for raw in r.stdout.splitlines():
        if raw.startswith("+++ b/"):
            cur = raw[6:]
        elif raw.startswith("@@"):
            m = re.search(r"\+(\d+)", raw)
            lineno = int(m.group(1)) if m else 0
        elif raw.startswith("+") and not raw.startswith("+++"):
            if cur:
                files.setdefault(cur, []).append((lineno, raw[1:]))
            lineno += 1
        elif raw.startswith("-") and not raw.startswith("---"):
            pass
        elif raw.startswith(" "):
            lineno += 1
    return files


def collect_all(base: str | None) -> dict[str, list[tuple[int, str]]]:
    """巡检模式：把工作树里所有前端手写代码当作「新增」全量扫。"""
    files: dict[str, list[tuple[int, str]]] = {}
    root = ROOT / SCAN_PREFIX
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(ROOT).as_posix()
        if any(rel.startswith(s) for s in SKIP_PREFIXES):
            continue
        if not p.name.endswith(CODE_SUFFIX) or p.name.endswith(SKIP_SUFFIX):
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        files[rel] = [(i, line) for i, line in enumerate(text.splitlines(), 1)]
    return files


def is_comment_line(line: str) -> bool:
    s = line.strip()
    return s.startswith(("//", "/*", "*"))


def allows_literal_colors(path: str) -> bool:
    """该文件是否允许出现字面色值。

    两条通道，都要显式声明，不接受隐式推断：
      1) 在 COLOR_SOURCE_FILES 里（色彩定义点本身）；
      2) 文件前 30 行出现 `rule:allow-color-file` 标记（附理由）。
    diff 模式下新文件可能还没落盘，读不到就按「不允许」处理（保守）。
    """
    if path in COLOR_SOURCE_FILES:
        return True
    try:
        text = (ROOT / path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    head = text.splitlines()[:MARKER_SCAN_LINES]
    return any(ALLOW_COLOR_FILE_MARKER in line for line in head)


def audit(files: dict[str, list[tuple[int, str]]], strict_hex: bool):
    errors: list[str] = []
    warns: list[str] = []
    exempt: list[str] = []

    for path, lines in sorted(files.items()):
        if not path.endswith(CODE_SUFFIX):
            continue
        color_ok = allows_literal_colors(path)
        if color_ok:
            exempt.append(path)

        for lineno, line in lines:
            if is_comment_line(line):
                continue

            for name, pattern, hint in CODE_RULES:
                if pattern.search(line):
                    errors.append(f"{path}:{lineno}  [{name}] {line.strip()[:110]}\n    → {hint}")

            if color_ok:
                continue
            m = HEX_RULE[1].search(line)
            if m and "var(--" not in line:
                msg = f"{path}:{lineno}  [{HEX_RULE[0]}] {line.strip()[:110]}\n    → {HEX_RULE[2]}"
                (errors if strict_hex else warns).append(msg)

    return errors, warns, exempt


def main() -> int:
    ap = argparse.ArgumentParser(description="AI 规则卡点（只查新增行）")
    ap.add_argument("--base", help="diff 基线，默认探测 origin/main / HEAD~1")
    ap.add_argument("--all", action="store_true", help="巡检模式：全量扫描，仅报告")
    ap.add_argument("--strict-hex", action="store_true", help="把写死色值也视为失败")
    args = ap.parse_args()

    if args.all:
        files = collect_all(None)
        mode = "巡检（全量）"
    else:
        base = pick_base(args.base)
        if base is None:
            print("跳过：找不到可比较的基线（浅克隆 / 无历史），规则卡点未执行")
            return 0
        files = collect_added_lines(base)
        mode = f"diff 基线 {base}"

    if not files:
        print(f"通过：{mode} 下没有前端新增行")
        return 0

    errors, warns, exempt = audit(files, args.strict_hex)

    total = sum(len(v) for v in files.values())
    print(f"模式：{mode}；扫描 {len(files)} 个文件 / {total} 行新增\n")

    if exempt:
        print(f"色值豁免 {len(exempt)} 个文件（定义点 / 已声明理由）：")
        for e in exempt:
            print(f"  {e}")
        print()

    if warns:
        print(f"警告 {len(warns)} 条（不阻塞）：")
        for w in warns:
            print("  " + w)
        print()

    if errors:
        print(f"违规 {len(errors)} 条：")
        for e in errors:
            print("  " + e)
        print("\n修复后重跑；规则原文见 AGENTS.md 与 docs/rules/04-audit-checklist.md")
        return 1

    print("通过：新增行未命中任何硬性规则")
    return 0


if __name__ == "__main__":
    sys.exit(main())
