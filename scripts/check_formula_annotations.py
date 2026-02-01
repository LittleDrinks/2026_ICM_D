#!/usr/bin/env python
"""
公式注释一致性扫描脚本 (FR-J01)

扫描所有 Python 源代码文件，检查公式引用注释（如 "Eq. 13"）是否与
formula-mapping.md 中的映射一致。

用法:
    python scripts/check_formula_annotations.py
"""

import os
import re
from pathlib import Path
from typing import Dict, List, Set, Tuple

# 论文公式编号范围
FORMULA_RANGE = range(1, 35)  # Eq. 1-34

# 源代码目录
SRC_DIR = Path("src")

# 公式映射文件
FORMULA_MAPPING_PATH = Path("specs/001-nyk-adms-model/contracts/formula-mapping.md")


def find_formula_references(filepath: Path) -> List[Tuple[int, str, str]]:
    """
    扫描文件中的公式引用
    
    Returns:
        List of (line_number, equation_ref, line_content)
    """
    refs = []
    pattern = re.compile(r'Eq\.\s*(\d+)(?:-(\d+))?', re.IGNORECASE)
    
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                for match in pattern.finditer(line):
                    start_eq = int(match.group(1))
                    end_eq = int(match.group(2)) if match.group(2) else start_eq
                    for eq_num in range(start_eq, end_eq + 1):
                        refs.append((line_num, f"Eq. {eq_num}", line.strip()))
    except Exception as e:
        print(f"Error reading {filepath}: {e}")
    
    return refs


def parse_formula_mapping() -> Dict[int, Dict[str, str]]:
    """
    解析公式映射文件
    
    Returns:
        Dict[eq_num -> {description, code_location, status}]
    """
    mapping = {}
    
    if not FORMULA_MAPPING_PATH.exists():
        print(f"Warning: {FORMULA_MAPPING_PATH} not found")
        return mapping
    
    with open(FORMULA_MAPPING_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 解析表格行
    pattern = re.compile(r'\|\s*(\d+)\s*\|([^|]+)\|([^|]+)\|([^|]+)\|([^|]+)\|([^|]+)\|([^|]+)\|')
    
    for match in pattern.finditer(content):
        eq_num = int(match.group(1))
        mapping[eq_num] = {
            'description': match.group(2).strip(),
            'latex_label': match.group(3).strip(),
            'code_location': match.group(4).strip(),
            'line_numbers': match.group(5).strip(),
            'test': match.group(6).strip(),
            'status': match.group(7).strip(),
        }
    
    return mapping


def scan_source_files() -> Dict[Path, List[Tuple[int, str, str]]]:
    """
    扫描所有源文件的公式引用
    
    Returns:
        Dict[filepath -> list of references]
    """
    results = {}
    
    for py_file in SRC_DIR.rglob("*.py"):
        refs = find_formula_references(py_file)
        if refs:
            results[py_file] = refs
    
    return results


def check_consistency() -> Tuple[List[str], List[str], List[str]]:
    """
    检查公式引用一致性
    
    Returns:
        (errors, warnings, info)
    """
    errors = []
    warnings = []
    info = []
    
    # 解析映射
    mapping = parse_formula_mapping()
    
    # 扫描源文件
    source_refs = scan_source_files()
    
    # 收集所有引用的公式编号
    referenced_eqs: Set[int] = set()
    
    for filepath, refs in source_refs.items():
        for line_num, eq_ref, _ in refs:
            eq_num = int(re.search(r'\d+', eq_ref).group())
            referenced_eqs.add(eq_num)
            
            # 检查是否在映射中
            if eq_num not in mapping:
                warnings.append(f"{filepath}:{line_num} - {eq_ref} not in formula mapping")
    
    # 检查映射中的公式是否都有代码实现
    for eq_num, details in mapping.items():
        if eq_num not in referenced_eqs:
            # 检查代码位置字段
            loc = details.get('code_location', '')
            if loc and '/' in loc:
                # 有代码位置，应该有引用
                info.append(f"Eq. {eq_num} ({details['description']}) - mapped but no explicit reference in code")
    
    # 统计
    info.append(f"\n总计:")
    info.append(f"  - 映射中的公式: {len(mapping)}")
    info.append(f"  - 代码中引用的公式: {len(referenced_eqs)}")
    info.append(f"  - 源文件数: {len(source_refs)}")
    
    # 覆盖率
    if mapping:
        coverage = len(referenced_eqs & set(mapping.keys())) / len(mapping) * 100
        info.append(f"  - 引用覆盖率: {coverage:.1f}%")
    
    return errors, warnings, info


def main():
    print("=" * 60)
    print("公式注释一致性扫描 (FR-J01)")
    print("=" * 60)
    print()
    
    errors, warnings, info = check_consistency()
    
    if errors:
        print("❌ 错误:")
        for e in errors:
            print(f"  - {e}")
        print()
    
    if warnings:
        print("⚠️ 警告:")
        for w in warnings:
            print(f"  - {w}")
        print()
    
    print("ℹ️ 信息:")
    for i in info:
        print(f"  {i}")
    print()
    
    if errors:
        print("❌ 扫描失败")
        return 1
    elif warnings:
        print("⚠️ 扫描完成，有警告")
        return 0
    else:
        print("✅ 扫描通过")
        return 0


if __name__ == "__main__":
    exit(main())
