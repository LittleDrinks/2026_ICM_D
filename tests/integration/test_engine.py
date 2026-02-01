"""
Engine 集成测试

测试完整的优化流程
"""

import pytest
import numpy as np

from src.engine.engine import NYKADMSEngine, EngineConfig, create_engine
from src.engine.inputs import load_inputs, generate_mock_roster
from src.engine.output import Year1ActionPlan, format_report


class TestNYKADMSEngine:
    """测试 NYK-ADMS 引擎"""
    
    @pytest.fixture
    def engine(self, sample_params):
        """创建测试引擎"""
        config = EngineConfig(
            verbose=False,
        )
        return NYKADMSEngine(config=config)
    
    def test_engine_creation(self, engine):
        """引擎创建"""
        assert engine is not None
    
    def test_generate_scenarios(self, engine):
        """场景生成"""
        scenarios = engine.generate_scenarios()
        
        assert scenarios is not None
        assert len(scenarios) > 0
    
    def test_single_solve(self, engine, sample_state):
        """单期求解"""
        scenarios = engine.generate_scenarios()
        
        result = engine.solve(sample_state, scenarios)
        
        assert result is not None
        assert result.decision is not None
        # 由于是简化测试，不强制要求 OPTIMAL
    
    def test_step(self, engine, sample_state):
        """状态更新"""
        scenarios = engine.generate_scenarios()
        result = engine.solve(sample_state, scenarios)
        
        new_state = engine.step(sample_state, result.decision)
        
        assert new_state is not None
        assert new_state.t == sample_state.t + 1
    
    def test_run_horizon_short(self, engine, sample_state):
        """短周期运行"""
        scenarios = engine.generate_scenarios()
        
        results = engine.run_horizon(
            initial_state=sample_state,
            scenario_set=scenarios,
            n_months=3,  # 仅 3 个月
        )
        
        assert len(results) == 3
        # 检查结果有效性
        for i, r in enumerate(results):
            assert r.t == i


class TestCreateEngine:
    """测试引擎工厂函数"""
    
    def test_create_default(self, sample_params):
        """默认配置创建"""
        engine = create_engine(sample_params)
        assert engine is not None


class TestGenerateMockRoster:
    """测试模拟阵容生成"""
    
    def test_nyk_roster(self):
        """生成 NYK 阵容"""
        roster = generate_mock_roster(team="NYK")
        
        assert len(roster) >= 8
        # 检查有各位置球员
        positions = {p.position for p in roster}
        assert len(positions) >= 4  # 至少 4 个位置


class TestYear1ActionPlan:
    """测试第一年行动计划"""
    
    def test_plan_creation(self, sample_decision):
        """创建行动计划"""
        plan = Year1ActionPlan(
            decisions=[sample_decision] * 12,
            expected_profit=150.0,
            cvar_profit=120.0,
            win_target=45,
            key_actions=["签约 OG Anunoby", "场馆升级"],
        )
        
        assert plan is not None
        assert len(plan.decisions) == 12
    
    def test_plan_to_markdown(self, sample_decision):
        """转换为 Markdown"""
        plan = Year1ActionPlan(
            decisions=[sample_decision] * 12,
            expected_profit=150.0,
            cvar_profit=120.0,
            win_target=45,
            key_actions=["签约自由球员", "调整票价"],
        )
        
        md = plan.to_markdown()
        
        assert isinstance(md, str)
        assert "期望利润" in md or "expected" in md.lower()
    
    def test_plan_to_json(self, sample_decision):
        """转换为 JSON"""
        plan = Year1ActionPlan(
            decisions=[sample_decision] * 12,
            expected_profit=150.0,
            cvar_profit=120.0,
            win_target=45,
            key_actions=[],
        )
        
        json_str = plan.to_json()
        
        assert isinstance(json_str, str)
        assert "expected_profit" in json_str


class TestFormatReport:
    """测试报告格式化"""
    
    def test_format_report(self, sample_decision):
        """格式化报告"""
        from src.solver.objective import SolverResult
        from src.core.types import SolverStatus
        
        results = [
            SolverResult(
                t=i,
                status=SolverStatus.OPTIMAL,
                decision=sample_decision,
                objective_value=100.0 + i,
                iterations=10,
                solve_time=0.5,
                expected_profit=100.0,
                cvar_profit=80.0,
                worst_case_profit=50.0,
            )
            for i in range(3)
        ]
        
        report = format_report(results)
        
        assert isinstance(report, str)
        assert len(report) > 0


class TestIntegrationFlow:
    """端到端集成测试"""
    
    def test_full_workflow(self, sample_params):
        """完整工作流程"""
        # 1. 创建引擎
        engine = create_engine(sample_params)
        
        # 2. 生成初始状态
        roster = generate_mock_roster(team="NYK")
        from src.core.state import State, ChemistryState, FinancialState, MarketState, UncertaintyEstimates
        
        initial_state = State(
            t=0,
            roster=roster,
            chemistry=ChemistryState(days_stable=30, streak=0, base_chemistry=0.75),
            financial=FinancialState(cash=50.0, debt=0.0),
            market=MarketState(fan_base=1.0, market_size=1.2, brand_value=1.0),
            uncertainty=UncertaintyEstimates(),
        )
        
        # 3. 生成场景
        scenarios = engine.generate_scenarios()
        
        # 4. 运行优化（短周期）
        results = engine.run_horizon(initial_state, scenarios, n_months=2)
        
        # 5. 检查结果
        assert len(results) == 2
        
        # 6. 生成行动计划
        plan = engine.get_year1_plan(results)
        assert plan is not None
