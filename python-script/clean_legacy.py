"""
清理 Sources/动画/角色/ 下所有 .md 文件中 ## Story 和 ## Legacy 区域：
找到每个区域中最后一个链接文件存在的 ### 标题，将其及下方内容全部删除。

用法:
    python clean_legacy.py              # 执行清理
    python clean_legacy.py --dry-run    # 仅预览，不修改文件
"""

import argparse
import re
from pathlib import Path

ROLES_DIR = Path(__file__).resolve().parent.parent / "Sources" / "动画" / "角色"

SECTION_PATTERN = re.compile(r"^## (Story|Legacy)\s*$")
HEADING_PATTERN = re.compile(r"^### (.+)")


def resolve_link_path(heading_text: str, md_file: Path) -> Path | None:
    """从 ### 标题中提取链接路径并解析为绝对路径，无链接则返回 None。"""
    m = re.search(r"\[.*?\]\(([^)]+)\)", heading_text)
    if not m:
        return None
    return (md_file.parent / m.group(1)).resolve()


def remove_empty_sections(lines: list[str]) -> list[str]:
    """删除内容为空的 ## Story / ## Legacy 标题（标题后紧跟另一个 ## 或文件末尾）。"""
    result = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if SECTION_PATTERN.match(line):
            # 检查下一行：是否是另一个 ## 标题或已到末尾
            next_line = lines[i + 1] if i + 1 < len(lines) else None
            if next_line is None or re.match(r"^## ", next_line):
                # 空 section，跳过该标题行
                i += 1
                continue
        result.append(line)
        i += 1
    return result


def process_file(filepath: Path, dry_run: bool = False) -> dict:
    """处理单个文件，返回统计信息。"""
    original = filepath.read_text(encoding="utf-8")
    lines = original.splitlines(keepends=True)
    new_lines = []
    in_section = False
    in_remove_zone = False
    removed_sections = []

    remove_start_line = 0  # 原始文件行号
    current_section_name = ""

    for line_no, line in enumerate(lines, start=1):
        # 遇到 ## Story/## Legacy 标题
        if SECTION_PATTERN.match(line):
            in_section = True
            in_remove_zone = False
            current_section_name = line.strip()
            new_lines.append(line)
            continue

        # 遇到其他 ## 标题，退出区域
        if re.match(r"^## ", line):
            if in_remove_zone:
                removed_sections.append(
                    f"  {current_section_name}: L{remove_start_line}-L{line_no - 1} 删除"
                )
            in_section = False
            in_remove_zone = False
            new_lines.append(line)
            continue

        if in_section and not in_remove_zone:
            hm = HEADING_PATTERN.match(line)
            if hm:
                link_path = resolve_link_path(hm.group(1), filepath)
                if link_path and not link_path.exists():
                    in_remove_zone = True
                    remove_start_line = line_no
                    continue  # 删除该标题行
            new_lines.append(line)
            continue

        # in_remove_zone: 删除直到下一个 ## 或存在的 ###
        if in_remove_zone:
            if re.match(r"^## ", line):
                removed_sections.append(
                    f"  {current_section_name}: L{remove_start_line}-L{line_no - 1} 删除"
                )
                in_remove_zone = False
                new_lines.append(line)
            elif HEADING_PATTERN.match(line):
                hm = HEADING_PATTERN.match(line)
                link_path = resolve_link_path(hm.group(1), filepath)
                if link_path and link_path.exists():
                    removed_sections.append(
                        f"  {current_section_name}: L{remove_start_line}-L{line_no - 1} 删除"
                    )
                    in_remove_zone = False
                    new_lines.append(line)
            # 否则继续删除
            continue

        new_lines.append(line)

    # 处理文件末尾仍在删除区的情况
    if in_remove_zone:
        removed_sections.append(
            f"  {current_section_name}: L{remove_start_line}-L{len(lines)} 删除"
        )

    new_lines = remove_empty_sections(new_lines)

    cleaned = "".join(new_lines)
    changed = cleaned != original

    if changed and not dry_run:
        filepath.write_text(cleaned, encoding="utf-8")

    return {"changed": changed, "removed": removed_sections}


def main():
    parser = argparse.ArgumentParser(description="清理 Story/Legacy 中不存在的弧段内容")
    parser.add_argument("--dry-run", action="store_true", help="仅预览，不修改文件")
    args = parser.parse_args()

    md_files = sorted(ROLES_DIR.glob("*.md"))
    print(f"扫描 {len(md_files)} 个文件...\n")

    changed = 0
    for fp in md_files:
        info = process_file(fp, dry_run=args.dry_run)
        if info["changed"]:
            changed += 1
            print(f"  {'[预览]' if args.dry_run else '✓'} {fp.name}")
            for s in info["removed"]:
                print(s)

    mode = "预览" if args.dry_run else "完成"
    print(f"\n{mode}：共 {len(md_files)} 个文件，{'将修改' if args.dry_run else '修改了'} {changed} 个。")


if __name__ == "__main__":
    main()
