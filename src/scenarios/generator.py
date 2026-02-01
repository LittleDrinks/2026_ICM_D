"""
场景生成器: 随机场景参数生成

论文章节: Section 4.1 (Scenario Generation)
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional
import numpy as np


@dataclass
class ScenarioParameters:
    """
    单个场景的随机参数 xi_omega
    
    Attributes:
        omega_id: 场景编号
        probability: 场景概率 [0, 1]
        injury_rates: 球员伤病概率 {player_id: probability}
        injury_severity: 球员伤病严重程度 {player_id: severity}
        macro_shock: 宏观收入冲击 [-0.3, 0.3]
        rookie_growth: 新秀成长因子 [0.5, 1.5]
        demand_shock: 需求冲击 [0.7, 1.3]
    """
    omega_id: int
    probability: float = 1.0
    
    # 伤病场景
    injury_rates: Dict[str, float] = field(default_factory=dict)
    injury_severity: Dict[str, float] = field(default_factory=dict)
    
    # 宏观经济场景
    macro_shock: float = 0.0
    
    # 新秀发展场景
    rookie_growth: float = 1.0
    
    # 市场需求场景
    demand_shock: float = 1.0
    
    def __post_init__(self):
        """验证参数范围"""
        assert 0 <= self.probability <= 1, f"probability must be in [0, 1], got {self.probability}"
        assert -0.5 <= self.macro_shock <= 0.5, f"macro_shock must be in [-0.5, 0.5], got {self.macro_shock}"
        assert 0.3 <= self.rookie_growth <= 2.0, f"rookie_growth must be in [0.3, 2.0], got {self.rookie_growth}"
        assert 0.5 <= self.demand_shock <= 1.5, f"demand_shock must be in [0.5, 1.5], got {self.demand_shock}"


@dataclass
class ScenarioSet:
    """
    场景集 Omega
    
    Attributes:
        scenarios: 场景列表
    """
    scenarios: List[ScenarioParameters] = field(default_factory=list)
    
    def __post_init__(self):
        """验证概率和"""
        if self.scenarios:
            total_prob = sum(s.probability for s in self.scenarios)
            if not np.isclose(total_prob, 1.0, atol=1e-6):
                # 归一化概率
                for s in self.scenarios:
                    s.probability /= total_prob
    
    @property
    def size(self) -> int:
        """场景数量 |Omega|"""
        return len(self.scenarios)
    
    def __len__(self) -> int:
        return self.size
    
    def __getitem__(self, idx: int) -> ScenarioParameters:
        return self.scenarios[idx]
    
    def __iter__(self):
        return iter(self.scenarios)
    
    def get_probabilities(self) -> np.ndarray:
        """获取概率向量"""
        return np.array([s.probability for s in self.scenarios])
    
    def expected_value(self, values: np.ndarray) -> float:
        """
        计算期望值
        
        E[values] = sum_omega (p_omega * values_omega)
        
        Args:
            values: 各场景的值 [n_scenarios]
            
        Returns:
            期望值
        """
        probs = self.get_probabilities()
        assert len(values) == self.size, f"values length {len(values)} != scenarios {self.size}"
        return float(np.dot(probs, values))
    
    def variance(self, values: np.ndarray) -> float:
        """
        计算方差
        
        Var[values] = E[(values - E[values])^2]
        
        Args:
            values: 各场景的值
            
        Returns:
            方差
        """
        probs = self.get_probabilities()
        mean = self.expected_value(values)
        return float(np.dot(probs, (values - mean) ** 2))
    
    def cvar(self, values: np.ndarray, alpha: float = 0.95) -> float:
        """
        计算 CVaR_alpha (Eq. 17-18)
        
        CVaR_alpha = E[values | values <= VaR_alpha]
        
        对于利润（越大越好），CVaR 关注最差的 (1-alpha) 场景。
        对于损失（越小越好），CVaR 关注最差的 alpha 场景。
        
        Args:
            values: 各场景的值（利润，越大越好）
            alpha: 置信水平 (e.g., 0.95)
            
        Returns:
            CVaR_alpha: 条件风险价值
        """
        probs = self.get_probabilities()
        n = self.size
        
        # 按值排序（升序，最小在前）
        sorted_indices = np.argsort(values)
        sorted_values = values[sorted_indices]
        sorted_probs = probs[sorted_indices]
        
        # 累积概率
        cum_probs = np.cumsum(sorted_probs)
        
        # 找到 VaR 位置 (1 - alpha 分位数)
        var_threshold = 1 - alpha
        var_idx = np.searchsorted(cum_probs, var_threshold)
        var_idx = min(var_idx, n - 1)
        
        # CVaR = 最差 (1-alpha) 场景的期望
        if var_idx == 0:
            return float(sorted_values[0])
        
        tail_values = sorted_values[:var_idx + 1]
        tail_probs = sorted_probs[:var_idx + 1]
        tail_probs = tail_probs / tail_probs.sum()  # 归一化
        
        return float(np.dot(tail_probs, tail_values))

    def get_durability_matrix(
        self,
        roster: Dict[str, 'PlayerState'],
        *,
        default_severity: float = 0.3,
    ) -> np.ndarray:
        """
        生成耐久性场景矩阵
        
        Args:
            roster: 当前阵容
            default_severity: 默认伤病严重度
            
        Returns:
            durability_scenarios: [n_scenarios, n_players]
        """
        player_ids = list(roster.keys())
        n_scenarios = self.size
        n_players = len(player_ids)
        
        durability = np.zeros((n_scenarios, n_players))
        
        for s_idx, scenario in enumerate(self.scenarios):
            for p_idx, pid in enumerate(player_ids):
                player = roster[pid]
                base_dur = player.durability / 100.0
                rate = scenario.injury_rates.get(pid, 0.0)
                severity = scenario.injury_severity.get(pid, default_severity)
                adjusted = base_dur * (1 - rate * severity)
                durability[s_idx, p_idx] = float(np.clip(adjusted, 0.0, 1.0))
        
        return durability
    
    def var(self, values: np.ndarray, alpha: float = 0.95) -> float:
        """
        计算 VaR_alpha (Value at Risk)
        
        VaR_alpha = inf{v : P(values <= v) >= 1 - alpha}
        
        Args:
            values: 各场景的值（利润）
            alpha: 置信水平
            
        Returns:
            VaR_alpha
        """
        probs = self.get_probabilities()
        
        sorted_indices = np.argsort(values)
        sorted_values = values[sorted_indices]
        sorted_probs = probs[sorted_indices]
        
        cum_probs = np.cumsum(sorted_probs)
        var_threshold = 1 - alpha
        
        var_idx = np.searchsorted(cum_probs, var_threshold)
        var_idx = min(var_idx, len(sorted_values) - 1)
        
        return float(sorted_values[var_idx])


def generate_scenarios(
    n_scenarios: int,
    player_ids: List[str],
    seed: Optional[int] = None,
    *,
    base_injury_rate: float = 0.05,
    macro_shock_std: float = 0.1,
    rookie_growth_mean: float = 1.0,
    rookie_growth_std: float = 0.2,
    demand_shock_std: float = 0.1,
) -> ScenarioSet:
    """
    生成场景集
    
    使用蒙特卡洛方法生成随机场景。
    
    Args:
        n_scenarios: 场景数量 |Omega|
        player_ids: 球员 ID 列表
        seed: 随机种子
        base_injury_rate: 基础伤病率
        macro_shock_std: 宏观冲击标准差
        rookie_growth_mean: 新秀成长均值
        rookie_growth_std: 新秀成长标准差
        demand_shock_std: 需求冲击标准差
        
    Returns:
        ScenarioSet: 生成的场景集
    """
    if seed is not None:
        np.random.seed(seed)
    
    scenarios = []
    uniform_prob = 1.0 / n_scenarios
    
    for omega_id in range(n_scenarios):
        # 伤病场景
        injury_rates = {}
        injury_severity = {}
        for pid in player_ids:
            # 泊松过程近似
            injury_rates[pid] = np.random.exponential(base_injury_rate)
            injury_severity[pid] = np.random.beta(2, 5)  # 偏向轻伤
        
        # 宏观冲击（正态分布）
        macro_shock = np.random.normal(0, macro_shock_std)
        macro_shock = np.clip(macro_shock, -0.3, 0.3)
        
        # 新秀成长（对数正态分布近似）
        rookie_growth = np.random.lognormal(
            mean=np.log(rookie_growth_mean),
            sigma=rookie_growth_std
        )
        rookie_growth = np.clip(rookie_growth, 0.5, 1.5)
        
        # 需求冲击
        demand_shock = np.random.normal(1.0, demand_shock_std)
        demand_shock = np.clip(demand_shock, 0.7, 1.3)
        
        scenario = ScenarioParameters(
            omega_id=omega_id,
            probability=uniform_prob,
            injury_rates=injury_rates,
            injury_severity=injury_severity,
            macro_shock=macro_shock,
            rookie_growth=rookie_growth,
            demand_shock=demand_shock,
        )
        scenarios.append(scenario)
    
    return ScenarioSet(scenarios=scenarios)


def generate_stress_scenarios(
    n_scenarios: int,
    player_ids: List[str],
    seed: Optional[int] = None,
) -> ScenarioSet:
    """
    生成压力测试场景
    
    包含极端情况（高伤病、经济衰退等）。
    
    Args:
        n_scenarios: 场景数量
        player_ids: 球员 ID 列表
        seed: 随机种子
        
    Returns:
        ScenarioSet: 压力测试场景集
    """
    if seed is not None:
        np.random.seed(seed)
    
    scenarios = []
    
    # 分配场景类型
    n_normal = int(n_scenarios * 0.6)
    n_stress = int(n_scenarios * 0.3)
    n_extreme = n_scenarios - n_normal - n_stress
    
    omega_id = 0
    
    # 正常场景
    for _ in range(n_normal):
        injury_rates = {pid: np.random.exponential(0.03) for pid in player_ids}
        injury_severity = {pid: np.random.beta(2, 8) for pid in player_ids}
        
        scenarios.append(ScenarioParameters(
            omega_id=omega_id,
            probability=0.6 / n_normal,
            injury_rates=injury_rates,
            injury_severity=injury_severity,
            macro_shock=np.random.normal(0.02, 0.05),
            rookie_growth=np.random.normal(1.1, 0.1),
            demand_shock=np.random.normal(1.05, 0.05),
        ))
        omega_id += 1
    
    # 压力场景
    for _ in range(n_stress):
        injury_rates = {pid: np.random.exponential(0.1) for pid in player_ids}
        injury_severity = {pid: np.random.beta(3, 3) for pid in player_ids}
        
        scenarios.append(ScenarioParameters(
            omega_id=omega_id,
            probability=0.3 / n_stress,
            injury_rates=injury_rates,
            injury_severity=injury_severity,
            macro_shock=np.random.uniform(-0.15, -0.05),
            rookie_growth=np.random.uniform(0.7, 0.9),
            demand_shock=np.random.uniform(0.8, 0.95),
        ))
        omega_id += 1
    
    # 极端场景
    for _ in range(n_extreme):
        injury_rates = {pid: np.random.exponential(0.2) for pid in player_ids}
        injury_severity = {pid: np.random.beta(5, 2) for pid in player_ids}
        
        scenarios.append(ScenarioParameters(
            omega_id=omega_id,
            probability=0.1 / n_extreme,
            injury_rates=injury_rates,
            injury_severity=injury_severity,
            macro_shock=np.random.uniform(-0.3, -0.2),
            rookie_growth=np.random.uniform(0.5, 0.7),
            demand_shock=np.random.uniform(0.7, 0.8),
        ))
        omega_id += 1
    
    return ScenarioSet(scenarios=scenarios)


# =============================================================================
# DRO 支持函数 (T009)
# =============================================================================

def generate_dro_scenarios(
    n_scenarios: int,
    player_ids: List[str],
    ambiguity_set: 'MomentAmbiguitySet' = None,
    seed: Optional[int] = None,
    *,
    use_worst_case: bool = True,
    confidence_level: float = 0.95,
) -> ScenarioSet:
    """
    生成支持 DRO 的场景集 (T009)
    
    如果提供模糊集，使用最坏情况分布参数生成场景。
    否则使用标准场景生成并估计模糊集参数。
    
    Args:
        n_scenarios: 场景数量
        player_ids: 球员 ID 列表
        ambiguity_set: 模糊集（可选）
        seed: 随机种子
        use_worst_case: 是否使用最坏情况分布
        confidence_level: 置信水平
        
    Returns:
        ScenarioSet: 生成的场景集
    """
    if seed is not None:
        np.random.seed(seed)
    
    if ambiguity_set is None:
        # 使用默认场景生成
        return generate_scenarios(n_scenarios, player_ids, seed)
    
    # 从模糊集采样
    if use_worst_case:
        # 使用最坏情况参数
        mu = ambiguity_set.get_worst_case_mean(np.ones(ambiguity_set.dim))
        sigma = ambiguity_set.get_worst_case_std(risk_averse=True)
    else:
        # 使用中心参数
        mu = ambiguity_set.mu_hat
        sigma = ambiguity_set.sigma_hat
    
    scenarios = []
    uniform_prob = 1.0 / n_scenarios
    
    for omega_id in range(n_scenarios):
        # 从指定分布采样
        sample = np.random.normal(mu, sigma)
        
        # 解析采样结果为场景参数
        # 假设前 len(player_ids) 个维度是伤病率
        n_players = len(player_ids)
        injury_sample = sample[:n_players] if len(sample) >= n_players else np.random.exponential(0.05, n_players)
        
        injury_rates = {pid: max(0, min(1, abs(injury_sample[i]))) 
                       for i, pid in enumerate(player_ids)}
        injury_severity = {pid: np.random.beta(2, 5) for pid in player_ids}
        
        # 宏观冲击
        macro_idx = n_players
        macro_shock = sample[macro_idx] if len(sample) > macro_idx else np.random.normal(0, 0.1)
        macro_shock = np.clip(macro_shock, -0.3, 0.3)
        
        # 其他参数
        rookie_growth = np.random.lognormal(0, 0.2)
        rookie_growth = np.clip(rookie_growth, 0.5, 1.5)
        
        demand_shock = np.random.normal(1.0, 0.1)
        demand_shock = np.clip(demand_shock, 0.7, 1.3)
        
        scenario = ScenarioParameters(
            omega_id=omega_id,
            probability=uniform_prob,
            injury_rates=injury_rates,
            injury_severity=injury_severity,
            macro_shock=macro_shock,
            rookie_growth=rookie_growth,
            demand_shock=demand_shock,
        )
        scenarios.append(scenario)
    
    return ScenarioSet(scenarios=scenarios)


def estimate_ambiguity_set_from_scenarios(
    scenario_set: ScenarioSet,
    player_ids: List[str],
    confidence_level: float = 0.95,
) -> 'MomentAmbiguitySet':
    """
    从场景集估计模糊集参数 (T009)
    
    Args:
        scenario_set: 场景集
        player_ids: 球员 ID 列表
        confidence_level: 置信水平
        
    Returns:
        MomentAmbiguitySet: 估计的模糊集
    """
    from src.scenarios.ambiguity import MomentAmbiguitySet, compute_ambiguity_radius
    
    n_scenarios = scenario_set.size
    n_players = len(player_ids)
    
    # 收集场景数据
    injury_data = np.zeros((n_scenarios, n_players))
    macro_data = np.zeros(n_scenarios)
    
    for i, scenario in enumerate(scenario_set):
        for j, pid in enumerate(player_ids):
            injury_data[i, j] = scenario.injury_rates.get(pid, 0.05)
        macro_data[i] = scenario.macro_shock
    
    # 合并所有随机变量
    all_data = np.column_stack([injury_data, macro_data.reshape(-1, 1)])
    
    # 计算样本统计量
    mu_hat = np.mean(all_data, axis=0)
    sigma_hat = np.std(all_data, axis=0, ddof=1)
    
    # 计算置信半径
    rho_mu_list = []
    rho_sigma_list = []
    
    for j in range(all_data.shape[1]):
        rho_mu, rho_sigma = compute_ambiguity_radius(
            sample_size=n_scenarios,
            confidence_level=confidence_level,
            sample_std=sigma_hat[j] if sigma_hat[j] > 0 else 0.1,
        )
        rho_mu_list.append(rho_mu)
        rho_sigma_list.append(rho_sigma)
    
    return MomentAmbiguitySet(
        mu_hat=mu_hat,
        sigma_hat=sigma_hat,
        rho_mu=np.array(rho_mu_list),
        rho_sigma=np.array(rho_sigma_list),
    )
