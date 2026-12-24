#!/usr/bin/env python3
"""将 shared/ 公共资产同步到各个 pmclite-* 技能目录。

用法:
  python3 scripts/sync_shared.py          # 执行同步
  python3 scripts/sync_shared.py --check  # 仅检查差异（CI 使用）
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHARED = ROOT / "shared"

# 强制覆盖同步的公共文件
ALWAYS_SYNC = [
    ("assets/mcp.json", "assets/mcp.json"),
    ("references/install.md", "references/install.md"),
    ("references/style.md", "references/style.md"),
]

# 仅在目标不存在时拷贝的兜底文件（保留各技能自定义资产）
FALLBACK_SYNC = [
    ("assets/icon.png", "assets/icon.png"),
]


def discover_skills() -> list[Path]:
    return sorted(
        p for p in ROOT.iterdir()
        if p.is_dir() and p.name.startswith("pmclite-") and (p / "SKILL.md").exists()
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="同步 shared/ 资产到各技能目录")
    parser.add_argument("--check", action="store_true", help="只校验一致性，不写入文件")
    args = parser.parse_args()

    skills = discover_skills()
    if not skills:
        print("未找到任何 pmclite-* 技能目录", file=sys.stderr)
        return 1

    drifts: list[str] = []
    updated = 0

    for skill in skills:
        for src_rel, dst_rel in ALWAYS_SYNC:
            src = SHARED / src_rel
            dst = skill / dst_rel
            if not src.exists():
                print(f"[ERROR] 缺少源文件: {src.relative_to(ROOT)}", file=sys.stderr)
                return 1
            src_bytes = src.read_bytes()
            if not dst.exists() or dst.read_bytes() != src_bytes:
                rel = dst.relative_to(ROOT)
                if args.check:
                    drifts.append(f"不同步或缺失: {rel}")
                else:
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src, dst)
                    print(f"[SYNC] {rel}")
                    updated += 1

        for src_rel, dst_rel in FALLBACK_SYNC:
            src = SHARED / src_rel
            dst = skill / dst_rel
            if not src.exists():
                print(f"[ERROR] 缺少兜底源文件: {src.relative_to(ROOT)}", file=sys.stderr)
                return 1
            if not dst.exists():
                rel = dst.relative_to(ROOT)
                if args.check:
                    drifts.append(f"缺少兜底文件: {rel}")
                else:
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src, dst)
                    print(f"[FALLBACK] {rel}")
                    updated += 1

    if args.check:
        if drifts:
            print("发现 shared 资产不一致:", file=sys.stderr)
            for item in drifts:
                print(f"  - {item}", file=sys.stderr)
            print("请运行: python3 scripts/sync_shared.py", file=sys.stderr)
            return 1
        print(f"[OK] {len(skills)} 个技能的 shared 资产均已同步")
        return 0

    print(f"[DONE] 已同步 {len(skills)} 个技能，更新 {updated} 个文件")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
