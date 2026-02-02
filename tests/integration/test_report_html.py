"""
集成测试：HTML 报告生成
验证 HTML 报告各版块正确渲染（T023）
"""
import pytest
from pathlib import Path
import json


def test_html_report_exists_after_acquisition_run(tmp_path):
    """测试运行获取策略后 HTML 报告是否生成"""
    # 此测试需要先运行 run_acquisition.py --demo
    # 验证 outputs/reports/acquisition_strategy.html 是否存在
    report_path = Path("outputs/reports/acquisition_strategy.html")
    assert report_path.exists(), "HTML 报告未生成"
    
    # 验证文件不为空
    assert report_path.stat().st_size > 0, "HTML 报告为空文件"


def test_html_report_contains_expected_sections():
    """测试 HTML 报告包含预期的版块"""
    report_path = Path("outputs/reports/acquisition_strategy.html")
    
    if not report_path.exists():
        pytest.skip("HTML 报告不存在，跳过验证")
    content = report_path.read_text(encoding="utf-8")
    
    # 验证包含关键版块
    expected_sections = [
        "球员获取策略决策报告",  # 标题
        "决策变量",  # 决策变量表格
        "财务影响",  # 财务影响表格
        "竞争力影响",  # 竞争力影响表格
        "球员排名",  # 球员排名表格
        "阵容变化",  # 阵容变化表格
    ]
    
    for section in expected_sections:
        assert section in content, f"HTML 报告缺少版块: {section}"


def test_html_report_has_valid_structure():
    """测试 HTML 报告具有有效的 HTML 结构"""
    report_path = Path("outputs/reports/acquisition_strategy.html")
    
    if not report_path.exists():
        pytest.skip("HTML 报告不存在，跳过验证")
    
    content = report_path.read_text(encoding="utf-8")
    
    # 验证基本 HTML 结构
    assert "<!DOCTYPE html>" in content or "<html" in content, "缺少 HTML 声明"
    assert "<head>" in content, "缺少 head 标签"
    assert "<body>" in content, "缺少 body 标签"
    assert "</html>" in content, "缺少 html 闭合标签"


def test_html_report_tables_have_data():
    """测试 HTML 报告中的表格包含数据"""
    report_path = Path("outputs/reports/acquisition_strategy.html")
    
    if not report_path.exists():
        pytest.skip("HTML 报告不存在，跳过验证")
    
    content = report_path.read_text(encoding="utf-8")
    
    # 验证至少包含表格标签
    assert "<table" in content, "HTML 报告缺少表格"
    assert "<tr" in content, "HTML 报告表格缺少行"
    assert "<td" in content or "<th" in content, "HTML 报告表格缺少单元格"


def test_html_report_matches_json_data():
    """测试 HTML 报告内容与 JSON 输出一致"""
    report_path = Path("outputs/reports/acquisition_strategy.html")
    json_path = Path("outputs/reports/acquisition_strategy.json")
    
    if not report_path.exists() or not json_path.exists():
        pytest.skip("报告文件不存在，跳过验证")
    
    # 读取 JSON 数据
    with json_path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    
    # 读取 HTML 内容
    html_content = report_path.read_text(encoding="utf-8")
    
    # 验证关键决策变量在 HTML 中出现
    decisions = data.get("decisions", {})
    for key, value in decisions.items():
        # 检查变量名是否出现在 HTML 中
        assert key in html_content, f"HTML 报告缺少决策变量: {key}"


def test_html_report_styling_present():
    """测试 HTML 报告包含样式"""
    report_path = Path("outputs/reports/acquisition_strategy.html")
    
    if not report_path.exists():
        pytest.skip("HTML 报告不存在，跳过验证")
    
    content = report_path.read_text(encoding="utf-8")
    
    # 验证包含样式（内联或外部）
    has_style = "<style" in content or 'style="' in content or ".css" in content
    assert has_style, "HTML 报告缺少样式定义"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
