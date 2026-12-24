#!/usr/bin/env python3
"""校验 pmclite-skills 仓库的技能规范、断链、JSON 文件与 MCP 工具引用。

仅依赖 Python 3 标准库。
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS_REGISTRY = ROOT / "shared" / "tools.json"

# 历史已发布技能的 name 例外白名单（若未来统一去掉后缀，可清空）
ALLOWED_NAME_EXCEPTIONS = {
    "pmclite-scheduler": "pmclite-scheduler@zhengjinfa33",
}

REQUIRED_FRONTMATTER_KEYS = ["name", "description"]
REQUIRED_DUMATE_KEYS = ["displayName", "summary", "publisher", "version", "level", "category", "tags"]

REF_PATTERN = re.compile(r"(?:assets|references|tests)/[a-zA-Z0-9_.-]+")
BACKTICK_IDENT = re.compile(r"`([a-z][a-z0-9_]+)`")


def discover_skills() -> list[Path]:
    return sorted(
        p for p in ROOT.iterdir()
        if p.is_dir() and p.name.startswith("pmclite-") and (p / "SKILL.md").exists()
    )


def parse_frontmatter(text: str) -> tuple[str | None, str]:
    if not text.startswith("---\n"):
        return None, text
    end = text.find("\n---", 4)
    if end == -1:
        return None, text
    return text[4:end], text[end + 4:]


def check_frontmatter(skill_dir: Path, fm: str | None, errors: list[str]) -> None:
    label = skill_dir.name
    if fm is None:
        errors.append(f"[{label}] SKILL.md 缺少 YAML frontmatter")
        return

    for key in REQUIRED_FRONTMATTER_KEYS:
        if not re.search(rf"^{key}\s*:", fm, re.M):
            errors.append(f"[{label}] frontmatter 缺少必填字段: {key}")

    name_match = re.search(r"^name\s*:\s*(.+)$", fm, re.M)
    if name_match:
        name_val = name_match.group(1).strip().strip("\"'")
        expected = ALLOWED_NAME_EXCEPTIONS.get(skill_dir.name, skill_dir.name)
        if name_val != expected:
            errors.append(f"[{label}] name='{name_val}' 与目录名不匹配（预期 '{expected}'）")

    for key in REQUIRED_DUMATE_KEYS:
        if not re.search(rf"^\s+{key}\s*:", fm, re.M):
            errors.append(f"[{label}] metadata.dumate 缺少必填字段: {key}")


def check_references(skill_dir: Path, text: str, errors: list[str]) -> None:
    label = skill_dir.name
    refs = sorted(set(REF_PATTERN.findall(text)))
    for ref in refs:
        if not (skill_dir / ref).exists():
            errors.append(f"[{label}] 引用文件不存在: {ref}")


def check_json_files(skill_dir: Path, known_tools: set[str], errors: list[str]) -> None:
    label = skill_dir.name
    demo_path = skill_dir / "assets" / "demo.json"
    if demo_path.exists():
        try:
            demo = json.loads(demo_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"[{label}] assets/demo.json JSON 解析失败: {exc}")
        else:
            notice = str(demo.get("notice", ""))
            if "示例" not in notice:
                errors.append(f"[{label}] assets/demo.json 的 notice 字段必须包含 '示例' 标注")

    mcp_path = skill_dir / "assets" / "mcp.json"
    if mcp_path.exists():
        try:
            mcp = json.loads(mcp_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"[{label}] assets/mcp.json JSON 解析失败: {exc}")
        else:
            if "pmclite" not in mcp.get("mcpServers", {}):
                errors.append(f"[{label}] assets/mcp.json 缺少 mcpServers.pmclite")

    cases_path = skill_dir / "tests" / "cases.json"
    if not cases_path.exists():
        errors.append(f"[{label}] 缺少 tests/cases.json 测试集")
        return

    try:
        data = json.loads(cases_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"[{label}] tests/cases.json JSON 解析失败: {exc}")
        return

    test_cases = data.get("test_cases")
    if not isinstance(test_cases, list) or len(test_cases) == 0:
        errors.append(f"[{label}] tests/cases.json 的 test_cases 必须为非空数组")
        return

    for tc in test_cases:
        tc_id = tc.get("id", "?")
        for tool in tc.get("expected", {}).get("calls_tool", []):
            if tool not in known_tools:
                errors.append(f"[{label}] tests/cases.json ({tc_id}) 引用了未注册工具: {tool}")


def check_tool_mentions(skill_dir: Path, body: str, known_tools: set[str], errors: list[str]) -> None:
    label = skill_dir.name
    # 检查形如 tool_name(...) 的调用是否都在注册表中
    for m in re.finditer(r"`([a-z][a-z0-9_]+)\([^`]*\)`", body):
        fn = m.group(1)
        if fn not in known_tools:
            errors.append(f"[{label}] SKILL.md 调用了未在 shared/tools.json 注册的工具: {fn}")


def main() -> int:
    errors: list[str] = []

    if not TOOLS_REGISTRY.exists():
        print("[ERROR] 缺少 shared/tools.json", file=sys.stderr)
        return 1

    try:
        registry = json.loads(TOOLS_REGISTRY.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"[ERROR] shared/tools.json 解析失败: {exc}", file=sys.stderr)
        return 1

    known_tools = {t["name"] for t in registry.get("tools", []) if "name" in t}
    if not known_tools:
        print("[ERROR] shared/tools.json 未定义任何工具", file=sys.stderr)
        return 1

    skills = discover_skills()
    if not skills:
        print("[ERROR] 未找到任何 pmclite-* 技能目录", file=sys.stderr)
        return 1

    for skill_dir in skills:
        text = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
        fm, body = parse_frontmatter(text)
        check_frontmatter(skill_dir, fm, errors)
        check_references(skill_dir, text, errors)
        check_json_files(skill_dir, known_tools, errors)
        check_tool_mentions(skill_dir, body, known_tools, errors)

    if errors:
        print(f"校验失败，共 {len(errors)} 个问题:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(f"[OK] 校验通过：{len(skills)} 个技能，已注册工具 {len(known_tools)} 个")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
