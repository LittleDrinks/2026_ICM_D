#!/usr/bin/env python3
"""公式映射验证脚本 (T033)

读取 formula-mapping.md，校验代码引用是否存在且附近包含 @var/@formula 标记。
退出码：0=全部通过；1=存在缺失或无标记的引用。
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[1]
MAPPING_CANDIDATES = (
    ROOT / "doc" / "formula-mapping.md",
    ROOT / "docs" / "formula-mapping.md",
)
LINK_PATTERN = re.compile(r"\[([^\]]+)\]\(([^)]+)#L(\d+)(?:-L(\d+))?\)")


@dataclass
class MappingEntry:
    variable: str
    path: Path
    start_line: int
    end_line: int


class ValidationError(Exception):
    """自定义验证异常"""


def find_mapping_file() -> Path:
    for candidate in MAPPING_CANDIDATES:
        if candidate.exists():
            return candidate
    raise ValidationError("formula-mapping.md 未找到，请确认文档位置。")


def parse_mapping_entries(text: str) -> List[MappingEntry]:
    entries: List[MappingEntry] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        columns = [col.strip() for col in stripped.split("|")[1:-1]]
        if not columns:
            continue
        variable = columns[0]
        for col in columns[1:]:
            for match in LINK_PATTERN.finditer(col):
                _, target, start, end = match.groups()
                start_line = int(start)
                end_line = int(end) if end else start_line
                relative_path = target.strip()
                file_path = (ROOT / relative_path).resolve()
                entries.append(
                    MappingEntry(
                        variable=variable,
                        path=file_path,
                        start_line=start_line,
                        end_line=end_line,
                    )
                )
    return entries


def load_file_lines(cache: Dict[Path, List[str]], path: Path) -> List[str]:
    if path not in cache:
        if not path.exists():
            raise FileNotFoundError(str(path))
        cache[path] = path.read_text(encoding="utf-8").splitlines()
    return cache[path]


def has_annotation(lines: List[str], start: int, end: int, window: int) -> bool:
    begin = max(0, start - window)
    finish = min(len(lines), end + window + 1)
    segment = lines[begin:finish]
    return any("@var" in line or "@formula" in line for line in segment)


def validate_entries(entries: Iterable[MappingEntry], window: int) -> Tuple[int, List[str]]:
    cache: Dict[Path, List[str]] = {}
    issues: List[str] = []
    total = 0
    for entry in entries:
        total += 1
        try:
            lines = load_file_lines(cache, entry.path)
        except FileNotFoundError:
            issues.append(f"❌ {entry.variable}: 文件不存在 -> {entry.path.relative_to(ROOT)}")
            continue
        start_idx = entry.start_line - 1
        end_idx = entry.end_line - 1
        if start_idx < 0 or start_idx >= len(lines):
            issues.append(
                f"❌ {entry.variable}: 行号越界 -> {entry.path.relative_to(ROOT)}#L{entry.start_line}"
            )
            continue
        if not has_annotation(lines, start_idx, end_idx, window):
            issues.append(
                f"⚠️ {entry.variable}: 附近缺少 @var/@formula 标记 -> {entry.path.relative_to(ROOT)}#L{entry.start_line}"
            )
    return total, issues


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="验证公式映射文档的代码引用")
    parser.add_argument("--window", type=int, default=5, help="标记匹配窗口大小 (默认: 5 行)")
    args = parser.parse_args(argv)

    try:
        mapping_path = find_mapping_file()
    except ValidationError as exc:  # pragma: no cover - 必须立即失败
        print(f"错误: {exc}", file=sys.stderr)
        return 1

    text = mapping_path.read_text(encoding="utf-8")
    entries = parse_mapping_entries(text)
    if not entries:
        print("警告: 未在 formula-mapping.md 中找到代码引用。", file=sys.stderr)
        return 1

    total, issues = validate_entries(entries, window=args.window)
    passed = total - len(issues)

    if issues:
        print(f"验证未通过: {passed}/{total} 条通过。")
        for issue in issues:
            print(issue)
        return 1

    print(f"All variables validated: {passed}/{total} passed")
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
