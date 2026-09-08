"""
为场景拆分结果中的 Sources 映射标注行号。

读取 `文案/场景拆分结果.md`，解析每个场景的 Sources §N 映射，
在对应的 Sources 文件中定位该段落的行号，
然后在 Sources 映射行下方插入行号标注。

用法：python scripts/annotate_sources_lines.py
"""

import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SCENE_FILE = PROJECT_ROOT / "文案" / "场景拆分结果.md"

# 匹配 Sources 映射行，格式：`文件路径` §N
SOURCES_LINE_RE = re.compile(
    r'^- \*\*Sources\*\*：`([^`]+)` (.+)$'
)

# 匹配已有行号标注行
LINE_NUM_ANNOTATION_RE = re.compile(
    r'^  - 行号：'
)

# 匹配 §N 编号
SECTION_RE = re.compile(r'§(\d+)')


def parse_sources_paragraphs(filepath: Path):
    """
    解析 Sources 文件的 Summary 段落，返回 {段落编号: 行号} 字典。
    段落按 `## Summary` 下方的每个非空行计数，§1、§2...
    （每个非空行就是一个段落，没有空行分隔）
    """
    lines = filepath.read_text(encoding="utf-8-sig").splitlines()
    in_summary = False
    paragraphs = {}
    section_num = 0

    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped == "## Summary":
            in_summary = True
            continue
        if in_summary:
            # 遇到下一个 ## 标题时停止
            if stripped.startswith("## ") and stripped != "## Summary":
                break
            if stripped:
                section_num += 1
                paragraphs[section_num] = lineno

    return paragraphs


def build_sources_line_index(project_root: Path):
    """预加载所有 Sources 文件的段落行号索引。"""
    sources_dir = project_root / "Sources" / "动画" / "主线"
    index = {}
    for md_file in sorted(sources_dir.glob("*.md")):
        rel_path = f"Sources/动画/主线/{md_file.name}"
        index[rel_path] = parse_sources_paragraphs(md_file)
    return index


def process_scene_file(scene_file: Path, sources_index: dict):
    """处理场景拆分结果文件，在 Sources 映射行下方插入行号标注。"""
    with open(scene_file, "r", encoding="utf-8") as f:
        lines = f.readlines()

    output_lines = []
    i = 0
    annotations_added = 0

    while i < len(lines):
        line = lines[i]
        output_lines.append(line)

        m = SOURCES_LINE_RE.match(line.rstrip("\n"))
        if m:
            rel_path = m.group(1)
            rest = m.group(2)

            # 提取所有 §N 编号
            sections = SECTION_RE.findall(rest)
            if sections and rel_path in sources_index:
                para_map = sources_index[rel_path]
                line_refs = []
                for s in sections:
                    num = int(s)
                    if num in para_map:
                        line_refs.append(f"§{num}=L{para_map[num]}")
                    else:
                        line_refs.append(f"§{num}=未找到")

                # 检查下一行是否已有行号标注（支持覆盖）
                skip_next = False
                if i + 1 < len(lines):
                    next_line = lines[i + 1].rstrip("\n")
                    if LINE_NUM_ANNOTATION_RE.match(next_line):
                        skip_next = True

                if skip_next:
                    i += 1  # 跳过旧的标注行

                annotation = f"  - 行号：{', '.join(line_refs)}\n"
                output_lines.append(annotation)
                annotations_added += 1

        i += 1

    with open(scene_file, "w", encoding="utf-8") as f:
        f.writelines(output_lines)

    return annotations_added


def main():
    sources_index = build_sources_line_index(PROJECT_ROOT)
    count = process_scene_file(SCENE_FILE, sources_index)
    print(f"完成：为 {count} 条 Sources 映射添加了行号标注。")


if __name__ == "__main__":
    main()
