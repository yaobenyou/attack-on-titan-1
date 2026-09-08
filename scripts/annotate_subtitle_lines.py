"""
为场景拆分结果中的字幕映射标注行号。

读取 `文案/场景拆分结果.md`，解析每个场景的字幕时间范围，
在对应的 .ass 文件中查找该时间范围内的 Dialogue 行，
然后在字幕映射行下方插入行号标注。

用法：python scripts/annotate_subtitle_lines.py
"""

import re
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SCENE_FILE = PROJECT_ROOT / "文案" / "场景拆分结果.md"

# 匹配字幕映射行，格式：`文件路径` HH:MM:SS–HH:MM:SS
# 支持中英文破折号（– 和 —）
SUBTITLE_LINE_RE = re.compile(
    r'^- \*\*字幕\*\*：`([^`]+)` (\d{2}:\d{2}:\d{2})[–—](\d{2}:\d{2}:\d{2})$'
)

# 匹配已有行号标注行，避免重复添加
LINE_NUM_ANNOTATION_RE = re.compile(
    r'^  - 行号：'
)

# 匹配下一级内容行（包含：开头的子项）
SUB_ITEM_RE = re.compile(r'^  - ')

# Dialogue 行格式：Dialogue: 0,Start,End,...
DIALOGUE_RE = re.compile(
    r'^Dialogue:\s*\d+,(\d{1,2}:\d{2}:\d{2}\.\d+),(\d{1,2}:\d{2}:\d{2}\.\d+)'
)


def time_to_seconds(t: str) -> float:
    """将 HH:MM:SS 或 H:MM:SS.fff 转换为秒数。"""
    parts = t.split(":")
    h, m = int(parts[0]), int(parts[1])
    s = float(parts[2])
    return h * 3600 + m * 60 + s


def parse_ass_dialogue_lines(filepath: Path):
    """
    解析 .ass 文件，返回所有 Dialogue 行的 (行号, start_seconds) 列表。
    行号从 1 开始。
    """
    results = []
    with open(filepath, "r", encoding="utf-8-sig") as f:
        for lineno, line in enumerate(f, start=1):
            m = DIALOGUE_RE.match(line)
            if m:
                start_sec = time_to_seconds(m.group(1))
                results.append((lineno, start_sec))
    return results


def find_lines_in_range(dialogue_lines, start_range: str, end_range: str):
    """在 Dialogue 行列表中，找出 Start 时间在 [start_range, end_range) 范围内的行号。"""
    s = time_to_seconds(start_range)
    e = time_to_seconds(end_range)
    return [lineno for lineno, start_sec in dialogue_lines if s <= start_sec < e]


def build_ass_line_index(project_root: Path):
    """预加载所有 .ass 文件的 Dialogue 行索引，返回 {文件路径: [(行号, start_sec), ...]}。"""
    ass_dir = project_root / "Subtitles"
    index = {}
    for ass_file in sorted(ass_dir.glob("*.ass")):
        rel_path = f"Subtitles/{ass_file.name}"
        index[rel_path] = parse_ass_dialogue_lines(ass_file)
    return index


def process_scene_file(scene_file: Path, ass_index: dict):
    """处理场景拆分结果文件，在字幕映射行下方插入行号标注。"""
    with open(scene_file, "r", encoding="utf-8") as f:
        lines = f.readlines()

    output_lines = []
    i = 0
    annotations_added = 0

    while i < len(lines):
        line = lines[i]
        output_lines.append(line)

        m = SUBTITLE_LINE_RE.match(line.rstrip("\n"))
        if m:
            rel_path = m.group(1)
            time_start = m.group(2)
            time_end = m.group(3)

            # 检查下一行是否已有行号标注
            has_annotation = False
            if i + 1 < len(lines):
                next_line = lines[i + 1].rstrip("\n")
                if LINE_NUM_ANNOTATION_RE.match(next_line):
                    has_annotation = True

            if not has_annotation and rel_path in ass_index:
                dialogue_lines = ass_index[rel_path]
                matched = find_lines_in_range(dialogue_lines, time_start, time_end)
                if matched:
                    # 格式化行号范围
                    if len(matched) <= 6:
                        line_nums_str = ", ".join(str(n) for n in matched)
                    else:
                        line_nums_str = f"{matched[0]}-{matched[-1]}（共 {len(matched)} 行）"
                    annotation = f"  - 行号：L{line_nums_str}\n"
                    output_lines.append(annotation)
                    annotations_added += 1

        i += 1

    with open(scene_file, "w", encoding="utf-8") as f:
        f.writelines(output_lines)

    return annotations_added


def main():
    ass_index = build_ass_line_index(PROJECT_ROOT)
    count = process_scene_file(SCENE_FILE, ass_index)
    print(f"完成：为 {count} 条字幕映射添加了行号标注。")


if __name__ == "__main__":
    main()
