#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
球员获取策略 CLI 入口 (T002)

用法:
    python run_acquisition.py --demo
    python run_acquisition.py --data data/real

输出:
    - reports/acquisition_strategy.json
    - reports/acquisition_strategy.html (US2)
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

# 确保 src 在 Python 路径中
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))


def parse_args() -> argparse.Namespace:
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description="NYK-ADMS 球员获取策略决策引擎",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
    python run_acquisition.py --demo              # 使用 demo 数据运行
    python run_acquisition.py --data data/real    # 使用真实数据运行
    python run_acquisition.py --demo --w 0.7      # 覆盖 w* 权重
        """,
    )
    
    parser.add_argument(
        "--demo",
        action="store_true",
        help="使用 data/demo 目录下的 mock 数据运行",
    )
    
    parser.add_argument(
        "--data",
        type=str,
        default=None,
        help="CSV 输入目录路径 (若未指定 --demo 则必需)",
    )
    
    parser.add_argument(
        "--w",
        type=float,
        default=None,
        help="覆盖 w* 权重 (利润-绩效权衡参数, 0-1)",
    )
    
    parser.add_argument(
        "--output",
        type=str,
        default="reports",
        help="输出目录路径 (默认: reports)",
    )
    
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="显示详细日志",
    )
    
    return parser.parse_args()


def run_acquisition_strategy(
    data_dir: Path,
    output_dir: Path,
    w_override: Optional[float] = None,
    verbose: bool = False,
) -> dict:
    """
    运行球员获取策略决策引擎
    
    Args:
        data_dir: CSV 输入目录
        output_dir: 输出目录
        w_override: 可选的 w* 权重覆盖
        verbose: 是否显示详细日志
        
    Returns:
        dict: 运行结果，包含决策和影响
    """
    from src.engine.inputs import load_acquisition_inputs
    from src.engine.output import StrategyReport, save_strategy_report
    
    if verbose:
        print(f"[INFO] 加载数据: {data_dir}")
    
    # 加载输入数据
    inputs = load_acquisition_inputs(data_dir, w_override=w_override)
    
    if verbose:
        print(f"[INFO] 阵容球员数: {len(inputs.roster)}")
        print(f"[INFO] w* 权重: {inputs.w_star}")
    
    # 运行决策引擎
    from src.engine.engine import run_acquisition_engine
    result = run_acquisition_engine(inputs, verbose=verbose)
    
    # 生成报告
    report = StrategyReport.from_result(result)
    
    # 保存 JSON 输出
    json_path = output_dir / "acquisition_strategy.json"
    save_strategy_report(report, json_path, format="json")
    
    if verbose:
        print(f"[INFO] JSON 报告已保存: {json_path}")
    
    # 生成 HTML 报告 (T025)
    html_path = output_dir / "acquisition_strategy.html"
    save_strategy_report(report, html_path, format="html")
    
    if verbose:
        print(f"[INFO] HTML 报告已保存: {html_path}")
    
    return {
        "report_json": str(json_path),
        "report_html": str(html_path),  # T025: HTML 报告已启用
        "decisions": report.decisions.to_dict(),
        "impacts": {
            "profit_delta": report.financial_impact.get("profit_delta", 0.0),
            "wins_delta": report.competitiveness_impact.get("wins_delta", 0.0),
            "s_sat_delta": report.competitiveness_impact.get("s_sat_delta", 0.0),
        },
    }


def main():
    """主入口函数"""
    args = parse_args()
    
    # 确定数据目录
    if args.demo:
        data_dir = PROJECT_ROOT / "data" / "demo"
    elif args.data:
        data_dir = Path(args.data)
    else:
        print("错误: 必须指定 --demo 或 --data 参数")
        sys.exit(1)
    
    # 检查数据目录存在
    if not data_dir.exists():
        print(f"错误: 数据目录不存在: {data_dir}")
        sys.exit(1)
    
    # 确定输出目录
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    try:
        result = run_acquisition_strategy(
            data_dir=data_dir,
            output_dir=output_dir,
            w_override=args.w,
            verbose=args.verbose,
        )
        
        # 打印结果摘要
        print("\n" + "=" * 60)
        print("NYK-ADMS 球员获取策略 - 运行完成")
        print("=" * 60)
        print(f"JSON 报告: {result['report_json']}")
        if result['report_html']:
            print(f"HTML 报告: {result['report_html']}")
        print(f"\n决策摘要:")
        decisions = result['decisions']
        print(f"  - y_star: {decisions.get('y_star', 'N/A')}")
        print(f"  - r_rookie: {decisions.get('r_rookie', 'N/A')}")
        print(f"  - n_st: {decisions.get('n_st', 'N/A')}")
        print(f"  - y_ext: {decisions.get('y_ext', 'N/A')}")
        print(f"\n影响评估:")
        impacts = result['impacts']
        print(f"  - 利润变化: ${impacts['profit_delta']:.2f}M")
        print(f"  - 胜场变化: {impacts['wins_delta']:.1f}")
        print(f"  - 饱和度变化: {impacts['s_sat_delta']:.3f}")
        print("=" * 60)
        
    except NotImplementedError as e:
        print(f"功能未实现: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"运行错误: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
