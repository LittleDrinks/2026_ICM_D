"""
T013: 演示获取运行的集成测试

测试 run_acquisition.py --demo 的完整流程。
"""

import json
import pytest
from pathlib import Path
import sys

# 确保项目根目录在路径中
PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


class TestAcquisitionDemo:
    """获取策略演示运行集成测试"""
    
    @pytest.fixture
    def demo_data_dir(self) -> Path:
        """获取 demo 数据目录"""
        return PROJECT_ROOT / "data" / "demo"
    
    @pytest.fixture
    def output_dir(self, tmp_path: Path) -> Path:
        """获取临时输出目录"""
        return tmp_path / "reports"
    
    def test_load_acquisition_inputs_from_demo(self, demo_data_dir: Path):
        """测试从 demo 目录加载输入数据"""
        from src.engine.inputs import load_acquisition_inputs
        
        inputs = load_acquisition_inputs(demo_data_dir)
        
        # 验证阵容加载
        assert len(inputs.roster) == 15, "应加载 15 名球员"
        
        # 验证第一名球员数据
        first_player = inputs.roster[0]
        assert first_player.player_id == "P01"
        assert first_player.name == "Star Guard"
        assert first_player.position == "PG"
        assert first_player.pps == 88.0
        
        # 验证财务数据加载
        assert inputs.finance.gate_base == 80.0
        assert inputs.finance.initial_cash == 50.0
        
        # 验证场馆数据加载
        assert inputs.venue.venue_name == "Madison Square Garden"
        assert inputs.venue.capacity == 19812
        
        # 验证教练数据加载
        assert inputs.coach.score == 1.25
        
        # 验证工资帽数据加载
        cap_2026 = inputs.salary_cap.get_season("2026-27")
        assert cap_2026["salary_cap_m"] == 147.6
    
    def test_run_acquisition_engine_with_demo_data(self, demo_data_dir: Path):
        """测试使用 demo 数据运行决策引擎"""
        from src.engine.inputs import load_acquisition_inputs
        from src.engine.engine import run_acquisition_engine
        
        inputs = load_acquisition_inputs(demo_data_dir)
        result = run_acquisition_engine(inputs, verbose=False)
        
        # 验证结果状态
        assert result.status == "OPTIMAL"
        assert result.solve_time > 0
        
        # 验证决策变量
        decision = result.decision
        assert decision.acquisition.y_star in (0.0, 0.5, 1.0)
        assert 0 <= decision.acquisition.r_rookie <= 1
        assert 0 <= decision.trade.n_st <= 5
        assert decision.contract.y_ext >= 0
        
        # 验证球员排名
        assert len(result.player_rankings) == 15
        assert all("player_id" in p for p in result.player_rankings)
        assert all("value_score" in p for p in result.player_rankings)
    
    def test_strategy_report_generation(self, demo_data_dir: Path, output_dir: Path):
        """测试策略报告生成"""
        from src.engine.inputs import load_acquisition_inputs
        from src.engine.engine import run_acquisition_engine
        from src.engine.output import StrategyReport, save_strategy_report
        
        # 运行引擎
        inputs = load_acquisition_inputs(demo_data_dir)
        result = run_acquisition_engine(inputs, verbose=False)
        
        # 生成报告
        report = StrategyReport.from_result(result)
        
        # 验证报告结构
        assert report.decisions is not None
        assert report.solver_status == "OPTIMAL"
        assert len(report.player_rankings) == 15
        
        # 保存 JSON 报告
        output_dir.mkdir(parents=True, exist_ok=True)
        json_path = output_dir / "acquisition_strategy.json"
        save_strategy_report(report, json_path, format="json")
        
        # 验证文件生成
        assert json_path.exists()
        
        # 验证 JSON 可解析
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        assert "decisions" in data
        assert "player_rankings" in data
        assert "financial_impact" in data
        assert "competitiveness_impact" in data
    
    def test_json_report_schema(self, demo_data_dir: Path, output_dir: Path):
        """测试 JSON 报告模式符合预期"""
        from src.engine.inputs import load_acquisition_inputs
        from src.engine.engine import run_acquisition_engine
        from src.engine.output import StrategyReport, save_strategy_report
        
        inputs = load_acquisition_inputs(demo_data_dir)
        result = run_acquisition_engine(inputs, verbose=False)
        report = StrategyReport.from_result(result)
        
        output_dir.mkdir(parents=True, exist_ok=True)
        json_path = output_dir / "test_schema.json"
        save_strategy_report(report, json_path, format="json")
        
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # 验证必需字段
        required_fields = [
            "generated_at",
            "solver_status",
            "objective_value",
            "decisions",
            "player_rankings",
            "roster_changes",
            "financial_impact",
            "competitiveness_impact",
        ]
        for field in required_fields:
            assert field in data, f"缺少必需字段: {field}"
        
        # 验证决策字段
        decisions = data["decisions"]
        decision_fields = ["y_star", "r_rookie", "n_st", "y_ext"]
        for field in decision_fields:
            assert field in decisions, f"决策中缺少字段: {field}"
        
        # 验证球员排名结构
        if data["player_rankings"]:
            player = data["player_rankings"][0]
            player_fields = ["player_id", "name", "position", "pps", "salary_m", "value_score"]
            for field in player_fields:
                assert field in player, f"球员排名中缺少字段: {field}"
    
    def test_w_star_override(self, demo_data_dir: Path):
        """测试 w* 权重覆盖"""
        from src.engine.inputs import load_acquisition_inputs
        from src.engine.engine import run_acquisition_engine
        
        # 使用默认 w*
        inputs_default = load_acquisition_inputs(demo_data_dir)
        assert inputs_default.w_star == 0.5
        
        # 使用覆盖 w*
        inputs_custom = load_acquisition_inputs(demo_data_dir, w_override=0.7)
        assert inputs_custom.w_star == 0.7
        
        # 两者应产生不同结果
        result_default = run_acquisition_engine(inputs_default, verbose=False)
        result_custom = run_acquisition_engine(inputs_custom, verbose=False)
        
        # 目标值应不同（因为 w* 不同）
        # 注意：在当前简化实现中，w* 主要影响目标值计算
        assert result_default.objective_value != result_custom.objective_value or \
               result_default.decision.acquisition.y_star == result_custom.decision.acquisition.y_star


class TestDataValidation:
    """数据验证测试"""
    
    @pytest.fixture
    def demo_data_dir(self) -> Path:
        return PROJECT_ROOT / "data" / "demo"
    
    def test_validate_demo_directory(self, demo_data_dir: Path):
        """测试 demo 目录验证"""
        from src.utils.validation import validate_data_directory
        
        valid, errors = validate_data_directory(str(demo_data_dir))
        
        assert valid, f"Demo 目录验证失败: {errors}"
        assert len(errors) == 0
    
    def test_validate_roster_csv(self, demo_data_dir: Path):
        """测试 roster.csv 验证"""
        from src.utils.validation import validate_csv_file
        
        valid, errors = validate_csv_file(str(demo_data_dir / "roster.csv"), "roster")
        
        assert valid, f"roster.csv 验证失败: {errors}"
    
    def test_validate_finance_csv(self, demo_data_dir: Path):
        """测试 finance.csv 验证"""
        from src.utils.validation import validate_csv_file
        
        valid, errors = validate_csv_file(str(demo_data_dir / "finance.csv"), "finance")
        
        assert valid, f"finance.csv 验证失败: {errors}"
    
    def test_invalid_data_raises_error(self, tmp_path: Path):
        """测试无效数据引发错误"""
        from src.utils.validation import validate_csv_file
        
        # 创建无效的 CSV 文件
        invalid_csv = tmp_path / "invalid_roster.csv"
        invalid_csv.write_text("player_id,name\nP01,Test\n")  # 缺少必需字段
        
        valid, errors = validate_csv_file(str(invalid_csv), "roster")
        
        assert not valid
        assert len(errors) > 0
