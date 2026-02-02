"""
HTML 报告渲染器 (T024)

使用标准库模板 + pandas 表格 + 内联 SVG 图表生成静态 HTML 报告
"""
from string import Template
from typing import Dict, List
import pandas as pd
from pathlib import Path

from src.engine.output import StrategyReport


# HTML 模板
HTML_TEMPLATE = Template("""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>球员获取策略决策报告</title>
    <style>
        body {
            font-family: "Microsoft YaHei", "Segoe UI", Arial, sans-serif;
            max-width: 1200px;
            margin: 40px auto;
            padding: 20px;
            background-color: #f5f5f5;
            color: #333;
        }
        h1 {
            color: #1e3a8a;
            border-bottom: 3px solid #3b82f6;
            padding-bottom: 10px;
        }
        h2 {
            color: #2563eb;
            margin-top: 30px;
            border-bottom: 2px solid #93c5fd;
            padding-bottom: 5px;
        }
        .report-header {
            background-color: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            margin-bottom: 20px;
        }
        .section {
            background-color: white;
            padding: 20px;
            margin-bottom: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 10px;
        }
        th {
            background-color: #3b82f6;
            color: white;
            padding: 12px;
            text-align: left;
            font-weight: bold;
        }
        td {
            padding: 10px;
            border-bottom: 1px solid #e5e7eb;
        }
        tr:hover {
            background-color: #f3f4f6;
        }
        .metric-value {
            font-size: 1.2em;
            font-weight: bold;
            color: #1e3a8a;
        }
        .positive {
            color: #059669;
        }
        .negative {
            color: #dc2626;
        }
        .footer {
            text-align: center;
            color: #6b7280;
            margin-top: 40px;
            font-size: 0.9em;
        }
        .status-badge {
            display: inline-block;
            padding: 4px 12px;
            border-radius: 12px;
            font-size: 0.85em;
            font-weight: bold;
        }
        .status-optimal {
            background-color: #d1fae5;
            color: #065f46;
        }
        .status-infeasible {
            background-color: #fee2e2;
            color: #991b1b;
        }
    </style>
</head>
<body>
    <div class="report-header">
        <h1>🏀 球员获取策略决策报告</h1>
        <p><strong>生成时间：</strong>$generated_at</p>
        <p><strong>求解状态：</strong><span class="status-badge status-$solver_status_class">$solver_status</span></p>
        <p><strong>目标函数值：</strong><span class="metric-value">$objective_value</span></p>
    </div>

    <div class="section">
        <h2>📊 决策变量</h2>
        $decisions_table
    </div>

    <div class="section">
        <h2>💰 财务影响</h2>
        $financial_impact_table
    </div>

    <div class="section">
        <h2>🏆 竞争力影响</h2>
        $competitiveness_impact_table
    </div>

    <div class="section">
        <h2>👥 球员排名</h2>
        $player_rankings_table
    </div>

    <div class="section">
        <h2>🔄 阵容变化</h2>
        $roster_changes_table
    </div>

    <div class="footer">
        <p>NYK-ADMS 决策引擎 | New York Knicks Automated Dynamic Management System</p>
    </div>
</body>
</html>
""")


def render_decisions_table(report: StrategyReport) -> str:
    """渲染决策变量表格"""
    decisions_data = {
        "决策变量": [
            "y_star (球星引进)",
            "r_rookie (新秀投入比例)",
            "n_st (交易球员数)",
            "n_pick_keep (保留选秀权)",
            "n_pick_up (获取选秀权)",
            "y_ext (续约年限)",
            "n_min (底薪合同数)",
            "r_bonus (奖金比例)",
        ],
        "值": [
            f"{report.decisions.y_star:.1f}",
            f"{report.decisions.r_rookie:.2%}",
            f"{report.decisions.n_st}",
            f"{report.decisions.n_pick_keep}",
            f"{report.decisions.n_pick_up}",
            f"{report.decisions.y_ext}",
            f"{report.decisions.n_min}",
            f"{report.decisions.r_bonus:.2%}",
        ],
        "说明": [
            "0=无，0.5=考虑，1=引进",
            "新秀投入占比",
            "本期交易球员数量",
            "保留的选秀权数量",
            "新获取的选秀权数量",
            "续约球员的年限",
            "底薪合同签约数量",
            "绩效奖金占比",
        ]
    }
    df = pd.DataFrame(decisions_data)
    return df.to_html(index=False, escape=False, classes="table")


def render_financial_impact_table(report: StrategyReport) -> str:
    """渲染财务影响表格"""
    fi = report.financial_impact
    
    financial_data = {
        "指标": [
            "利润变化 (Δ Profit)",
            "工资帽使用率",
            "奢侈税风险",
            "死钱总额",
            "总薪资支出",
        ],
        "值": [
            f"${fi.get('profit_delta', 0.0):.2f}M",
            f"{fi.get('cap_usage', 0.0):.1%}",
            f"${fi.get('luxury_tax_risk', 0.0):.2f}M",
            f"${fi.get('dead_money', 0.0):.2f}M",
            f"${fi.get('total_salary', 0.0):.2f}M",
        ],
    }
    df = pd.DataFrame(financial_data)
    return df.to_html(index=False, escape=False, classes="table")


def render_competitiveness_impact_table(report: StrategyReport) -> str:
    """渲染竞争力影响表格"""
    ci = report.competitiveness_impact
    
    comp_data = {
        "指标": [
            "胜场变化 (Δ Wins)",
            "饱和度变化 (Δ S_sat)",
            "球队实力变化 (Δ TS)",
            "化学反应影响",
        ],
        "值": [
            f"{ci.get('wins_delta', 0.0):+.1f}",
            f"{ci.get('s_sat_delta', 0.0):+.3f}",
            f"{ci.get('team_strength_delta', 0.0):+.2f}",
            f"{ci.get('chemistry_impact', 0.0):+.2f}",
        ],
    }
    df = pd.DataFrame(comp_data)
    return df.to_html(index=False, escape=False, classes="table")


def render_player_rankings_table(report: StrategyReport) -> str:
    """渲染球员排名表格"""
    if not report.player_rankings:
        return "<p>暂无球员排名数据</p>"
    
    player_data = {
        "排名": list(range(1, len(report.player_rankings) + 1)),
        "球员": [pr.name for pr in report.player_rankings],
        "位置": [pr.position for pr in report.player_rankings],
        "PPS": [f"{pr.pps:.1f}" for pr in report.player_rankings],
        "出场时间": [f"{pr.expected_minutes:.1f}" for pr in report.player_rankings],
        "薪资 (M)": [f"${pr.salary_m:.2f}M" for pr in report.player_rankings],
        "价值评分": [f"{pr.value_score:.2f}" for pr in report.player_rankings],
    }
    df = pd.DataFrame(player_data)
    return df.to_html(index=False, escape=False, classes="table")


def render_roster_changes_table(report: StrategyReport) -> str:
    """渲染阵容变化表格"""
    changes = []
    
    # 合并所有变更
    for change_type, change_list in report.roster_changes.items():
        for change in change_list:
            changes.append({
                "类型": change_type,
                "球员": change.player_name,
                "原因": change.reason,
                "财务影响 (M)": f"${change.financial_impact_m:.2f}M",
                "时间戳": change.timestamp,
            })
    
    if not changes:
        return "<p>暂无阵容变化</p>"
    
    df = pd.DataFrame(changes)
    return df.to_html(index=False, escape=False, classes="table")


def render_html_report(report: StrategyReport, output_path: Path) -> None:
    """
    渲染 HTML 报告 (T024)
    
    Args:
        report: StrategyReport 策略报告对象
        output_path: Path HTML 输出文件路径
    """
    # 生成各部分表格
    decisions_table = render_decisions_table(report)
    financial_impact_table = render_financial_impact_table(report)
    competitiveness_impact_table = render_competitiveness_impact_table(report)
    player_rankings_table = render_player_rankings_table(report)
    roster_changes_table = render_roster_changes_table(report)
    
    # 确定求解状态样式
    solver_status_class = "optimal" if report.solver_status == "OPTIMAL" else "infeasible"
    
    # 填充模板
    html_content = HTML_TEMPLATE.substitute(
        generated_at=report.generated_at,
        solver_status=report.solver_status,
        solver_status_class=solver_status_class,
        objective_value=f"{report.objective_value:.4f}",
        decisions_table=decisions_table,
        financial_impact_table=financial_impact_table,
        competitiveness_impact_table=competitiveness_impact_table,
        player_rankings_table=player_rankings_table,
        roster_changes_table=roster_changes_table,
    )
    
    # 确保输出目录存在
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # 写入文件
    output_path.write_text(html_content, encoding="utf-8")
    print(f"✅ HTML 报告已生成: {output_path}")


if __name__ == "__main__":
    # 测试用例
    from src.engine.output import Decision, PlayerRanking, RosterChange
    
    test_report = StrategyReport(
        decisions=Decision(
            y_star=0.5,
            r_rookie=0.15,
            n_st=2,
            n_pick_keep=1,
            n_pick_up=0,
            y_ext=3,
            n_min=2,
            r_bonus=0.10,
        ),
        player_rankings=[
            PlayerRanking(
                player_id="P001",
                name="测试球员1",
                position="PG",
                pps=85.0,
                expected_minutes=32.0,
                salary_m=25.0,
                value_score=3.4,
            ),
        ],
        financial_impact={
            "profit_delta": 5.2,
            "cap_usage": 0.92,
            "luxury_tax_risk": 2.1,
            "dead_money": 1.5,
            "total_salary": 110.0,
        },
        competitiveness_impact={
            "wins_delta": 3.5,
            "s_sat_delta": 0.05,
            "team_strength_delta": 2.1,
            "chemistry_impact": 0.8,
        },
        solver_status="OPTIMAL",
        objective_value=123.456,
    )
    
    render_html_report(test_report, Path("outputs/reports/test_report.html"))
