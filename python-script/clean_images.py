"""
清理 Sources/ 下所有 .md 文件中的 Markdown 图片链接。

规则：
  1. 删除所有 ![alt](url) 形式的图片链接
  2. 若一行删除图片后变为空行，则删除该行
  3. 清理删除后产生的连续空行（多个空行合并为一个）

用法:
    python clean_images.py              # 执行清理
    python clean_images.py --dry-run    # 仅预览，不修改文件
"""

import argparse
import re
from pathlib import Path

SOURCES_DIR = Path(__file__).resolve().parent.parent / "Sources"

IMAGE_PATTERN = re.compile(r"!\[.*?\]\(.*?\)")


def remove_images(lines: list[str]) -> list[str]:
    """删除所有图片链接，移除因此产生的空行，合并连续空行。"""
    result = []
    for line in lines:
        new_line = IMAGE_PATTERN.sub("", line)
        # 如果删除图片后行只含空白，跳过该行
        if new_line.strip() == "":
            continue
        result.append(new_line)

    # 合并连续空行
    merged = []
    prev_blank = False
    for line in result:
        is_blank = line.strip() == ""
        if is_blank and prev_blank:
            continue
        merged.append(line)
        prev_blank = is_blank

    return merged


def process_file(filepath: Path, dry_run: bool = False) -> dict:
    """处理单个文件，返回统计信息。"""
    original = filepath.read_text(encoding="utf-8")
    lines = original.splitlines(keepends=True)

    image_count = len(IMAGE_PATTERN.findall(original))

    cleaned_lines = remove_images(lines)
    cleaned = "".join(cleaned_lines)
    changed = cleaned != original

    if changed and not dry_run:
        filepath.write_text(cleaned, encoding="utf-8")

    return {"changed": changed, "images_removed": image_count}


def main():
    parser = argparse.ArgumentParser(description="清理 Sources 下所有 md 文件中的图片链接")
    parser.add_argument("--dry-run", action="store_true", help="仅预览，不修改文件")
    args = parser.parse_args()

    md_files = sorted(SOURCES_DIR.rglob("*.md"))
    print(f"扫描 {len(md_files)} 个文件...\n")

    changed = 0
    total_images = 0
    for fp in md_files:
        info = process_file(fp, dry_run=args.dry_run)
        rel = fp.relative_to(SOURCES_DIR)
        if info["images_removed"] > 0:
            total_images += info["images_removed"]
            tag = "[预览]" if args.dry_run else "✓"
            print(f"  {tag} {rel} — 移除 {info['images_removed']} 个图片链接")
            changed += 1

    mode = "预览" if args.dry_run else "完成"
    action = "将修改" if args.dry_run else "修改了"
    print(f"\n{mode}：共 {len(md_files)} 个文件，{action} {changed} 个，共移除 {total_images} 个图片链接。")


if __name__ == "__main__":
    main()
