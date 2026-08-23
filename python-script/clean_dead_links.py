"""
清理 Sources/ 下所有 .md 文件中指向不存在文件的 Markdown 链接。

规则：
  1. 遍历所有 .md 文件中的 [text](path) 链接
  2. 如果链接路径以 .md 结尾（文件链接），解析相对路径并检查目标文件是否存在
  3. 目标文件存在 → 保留链接不变
  4. 目标文件不存在 → 去掉链接语法，仅保留链接文本
  5. 非 .md 结尾的链接（如 .png、#anchor）不做处理

用法:
    python clean_dead_links.py              # 执行清理
    python clean_dead_links.py --dry-run    # 仅预览，不修改文件
"""

import argparse
import re
from pathlib import Path
from urllib.parse import unquote

SOURCES_DIR = Path(__file__).resolve().parent.parent / "Sources"

# 匹配 [text](path) 格式的 Markdown 链接
LINK_PATTERN = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")


def strip_links(text: str, md_file: Path) -> str:
    """将文本中指向不存在 .md 文件的链接转换为纯文本。"""
    def replace_link(match: re.Match) -> str:
        link_text = match.group(1)
        link_target = match.group(2)

        # 只处理 .md 文件链接
        if not link_target.endswith(".md"):
            return match.group(0)

        # 解析相对路径（处理 URL 编码的空格等）
        resolved = (md_file.parent / unquote(link_target)).resolve()

        if resolved.exists():
            return match.group(0)  # 文件存在，保留链接
        else:
            return link_text  # 文件不存在，去掉链接语法

    return LINK_PATTERN.sub(replace_link, text)


def process_file(filepath: Path, dry_run: bool = False) -> dict:
    """处理单个文件，返回统计信息。"""
    original = filepath.read_text(encoding="utf-8")
    cleaned = strip_links(original, filepath)
    changed = cleaned != original

    # 统计被去掉的链接数
    removed_count = 0
    if changed:
        orig_links = LINK_PATTERN.findall(original)
        clean_links = LINK_PATTERN.findall(cleaned)
        removed_count = len(orig_links) - len(clean_links)

    if changed and not dry_run:
        filepath.write_text(cleaned, encoding="utf-8")

    return {"changed": changed, "links_removed": removed_count}


def main():
    parser = argparse.ArgumentParser(description="清理 Sources 下所有 md 文件中指向不存在文件的链接")
    parser.add_argument("--dry-run", action="store_true", help="仅预览，不修改文件")
    args = parser.parse_args()

    md_files = sorted(SOURCES_DIR.rglob("*.md"))
    print(f"扫描 {len(md_files)} 个文件...\n")

    changed = 0
    total_removed = 0
    for fp in md_files:
        info = process_file(fp, dry_run=args.dry_run)
        if info["changed"]:
            changed += 1
            total_removed += info["links_removed"]
            rel = fp.relative_to(SOURCES_DIR)
            tag = "[预览]" if args.dry_run else "✓"
            print(f"  {tag} {rel} — 去掉 {info['links_removed']} 个死链接")

    mode = "预览" if args.dry_run else "完成"
    action = "将修改" if args.dry_run else "修改了"
    print(f"\n{mode}：共 {len(md_files)} 个文件，{action} {changed} 个，共去掉 {total_removed} 个死链接。")


if __name__ == "__main__":
    main()
