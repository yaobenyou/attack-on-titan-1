"""
清理 Sources/ 下所有 .md 文件：
1. 删除 ## References 区域（及所有脚注定义行）
2. Trivia 区域去重（整行完全相同的 bullet 去重，保留首次出现顺序）
"""

import os
import re
from pathlib import Path

SOURCES_DIR = Path(__file__).resolve().parent.parent / "Sources"


def remove_references(lines: list[str]) -> list[str]:
    """删除 ## References 及其下所有 [^N]: ... 行，直到下一个 ## 标题或文件末尾。"""
    result = []
    in_references = False

    for line in lines:
        if re.match(r"^## References\s*$", line):
            in_references = True
            continue

        if in_references:
            # 遇到下一个 ## 标题，退出 References 区域
            if re.match(r"^## ", line):
                in_references = False
                result.append(line)
            # 脚注定义行或其间的空行，跳过
            continue

        result.append(line)

    return result


def deduplicate_trivia(lines: list[str]) -> list[str]:
    """对 ## Trivia 区域内的 bullet 去重，保留首次出现顺序。"""
    result = []
    in_trivia = False
    seen = set()

    for line in lines:
        if re.match(r"^## Trivia\s*$", line):
            in_trivia = True
            seen = set()
            result.append(line)
            continue

        if in_trivia:
            if re.match(r"^## ", line):
                in_trivia = False
                seen = set()
                result.append(line)
                continue

            # 只对 bullet 行去重
            stripped = line.strip()
            if stripped.startswith("- "):
                if stripped in seen:
                    continue
                seen.add(stripped)

            result.append(line)
            continue

        result.append(line)

    return result


def clean_file(filepath: Path) -> dict:
    """清理单个文件，返回统计信息。"""
    original = filepath.read_text(encoding="utf-8")
    lines = original.splitlines(keepends=True)

    # 统计
    orig_ref_count = sum(1 for l in lines if re.match(r"^\[.*\]:", l.strip()))
    has_ref_section = any(re.match(r"^## References\s*$", l) for l in lines)

    lines = remove_references(lines)
    lines = deduplicate_trivia(lines)

    cleaned = "".join(lines)

    if cleaned != original:
        filepath.write_text(cleaned, encoding="utf-8")

    return {
        "file": filepath,
        "changed": cleaned != original,
        "removed_refs": has_ref_section,
        "removed_footnotes": orig_ref_count if has_ref_section else 0,
    }


def main():
    md_files = sorted(SOURCES_DIR.rglob("*.md"))
    print(f"扫描 {len(md_files)} 个文件...\n")

    changed = 0
    for fp in md_files:
        info = clean_file(fp)
        rel = fp.relative_to(SOURCES_DIR)
        if info["changed"]:
            changed += 1
            parts = []
            if info["removed_refs"]:
                parts.append(f"删除 References 区域 ({info['removed_footnotes']} 条脚注)")
            parts.append("Trivia 去重")
            print(f"  ✓ {rel} — {'; '.join(parts)}")

    print(f"\n完成：共 {len(md_files)} 个文件，修改了 {changed} 个。")


if __name__ == "__main__":
    main()
