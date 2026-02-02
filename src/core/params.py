"""
输入参数定义: Table 1 参数及配置

论文章节: Table 1 (Input Parameters)
"""

from dataclasses import dataclass, field
from typing import List, Optional
from pathlib import Path
import yaml
import csv


@dataclass
class FixedParameters:
    """
    论文 Table 1 中的固定参数
    
    Attributes:
        H: 规划期限 (月)
        delta_t: 时间步长 (月)
        T0: 竞争力窗口 (月)
        gamma: 月度折现因子
        alpha: CVaR 置信水平 (Eq. 17-18)
        eta: 风险预算
        tau: 伤病严重性阈值
        S_min: 最低竞争力阈值
        r_debt: 债务利率 (年化)
        min_dscr: 最低偿债覆盖率
        roster_min: 最少阵容人数
        roster_max: 最多阵容人数
    """
    # 时间范围
    H: int = 120              # 规划期限 (月) = 10 years
    delta_t: int = 1          # 时间步长 (月)
    T0: int = 24              # 竞争力窗口 (月) = 2 years
    
    # 折现因子
    gamma: float = 0.99       # 月度折现因子
    
    # 风险参数 (Eq. 17-18)
    alpha: float = 0.95       # CVaR 置信水平
    eta: float = 0.25         # 风险预算
    
    # 伤病参数
    tau: float = 0.5          # 伤病严重性阈值
    
    # 竞争力约束
    S_min: float = 0.48       # 最低竞争力阈值
    
    # 财务约束
    r_debt: float = 0.05      # 债务利率 (年化)
    min_dscr: float = 1.2     # 最低偿债覆盖率 (Debt Service Coverage Ratio)
    C_min: float = 10.0       # 最低现金要求 ($M)
    D_max: float = 500.0      # 最大债务限额 ($M)
    
    # 阵容约束
    roster_min: int = 14      # 最少阵容人数 (论文原文: 14 <= |I_t| <= 15)
    roster_max: int = 15      # 最多阵容人数
    
    # 经济参数
    baseline_di: float = 70000.0  # 基准可支配收入($/年)
    delta_alt: float = 0.1        # 替代运动竞争强度
    beta_star: float = 5.0        # 明星收入系数($M)
    B_ref: float = 100.0          # 参考品牌分
    
    # 收入参数
    base_gate_revenue: float = 80.0    # 基础门票收入($M/年)
    base_merch_revenue: float = 30.0   # 基础周边收入($M/年)
    base_sponsor_per: float = 3.0      # 每个赞助商收入($M/年)
    
    # 成本参数
    C_fixed: float = 50.0              # 固定运营成本($M/年)
    
    # 奢侈税参数
    tax_rate_1: float = 1.5            # 奢侈税第一档税率
    tax_rate_2: float = 1.75           # 奢侈税第二档税率
    tax_rate_3: float = 2.5            # 奢侈税第三档税率
    tax_bracket_1: float = 5.0         # 奢侈税第一档区间($M)
    tax_bracket_2: float = 10.0        # 奢侈税第二档区间($M)
    
    # 估值参数
    r_WACC: float = 0.08               # 加权平均资本成本
    g_growth: float = 0.03             # 终值增长率
    
    def __post_init__(self):
        """验证参数范围"""
        assert self.H > 0, f"H must be > 0, got {self.H}"
        assert self.delta_t > 0, f"delta_t must be > 0, got {self.delta_t}"
        assert 0 < self.T0 <= self.H, f"T0 must be in (0, H], got {self.T0}"
        assert 0 < self.alpha < 1, f"alpha must be in (0, 1), got {self.alpha}"
        assert 0 < self.eta < 1, f"eta must be in (0, 1), got {self.eta}"
        assert 0 < self.S_min < 1, f"S_min must be in (0, 1), got {self.S_min}"


@dataclass
class ConfigurableParameters:
    """
    可配置/估计的参数
    
    Attributes:
        a0: 胜场映射截距 (Eq. 1)
        a1: 胜场映射斜率 (Eq. 1)
        chem_base: 化学基础系数 (Eq. 5)
        chem_streak: 连胜增益 (Eq. 5)
        chem_stability: 稳定性增益 (Eq. 5)
        coach_effect: 教练系数 (Eq. 7)
        sat_alpha: 饱和度计算参数
        sat_beta: 饱和度计算参数
        n_scenarios: 场景数量
        random_seed: 随机种子
        bundle_max_iter: Bundle Method 最大迭代
        bundle_tol: 收敛容差
        bundle_step: 步长参数
        solver_backend: CVXPY 后端求解器
        solver_verbose: 求解器日志
        solver_timeout: 求解器超时
        mip_gap: MIP 相对间隙容差
        subproblem_max_iter: 子问题最大迭代次数
        subproblem_tol: 子问题收敛容差
        feas_pump_max_iter: 可行性泵最大迭代
        feas_pump_tol: 可行性泵容差
        dro_enabled: 是否启用 DRO
        dro_confidence_level: DRO 置信水平
        cvar_budget_enabled: 是否启用 CVaR 预算约束
        cvar_budget_eta: CVaR 预算参数 eta
    """
    # 绩效模型参数 (Eq. 1)
    a0: float = 0.0           # 胜场映射截距
    a1: float = 1.0           # 胜场映射斜率
    
    # 化学反应参数 (Eq. 5)
    chem_base: float = 1.0    # 化学基础系数
    chem_streak: float = 0.05 # 连胜增益
    chem_stability: float = 0.02  # 稳定性增益
    
    # 教练效应参数 (Eq. 7)
    coach_effect: float = 1.0 # 教练系数
    
    # 市场饱和度参数
    K: float = 1.0            # 市场饱和度上限
    r: float = 0.15           # 市场饱和度斜率
    W0: float = 41.0          # 市场饱和度中心
    
    # 化学/表现参数
    gamma_1: float = 0.02     # 连胜效应系数
    gamma_2: float = 0.05     # 稳定期效应系数
    coach_score: float = 1.0  # 教练评分(0-2)
    alpha_s: float = 0.1      # 员工投入系数
    kappa: float = 0.1        # 伤病损失指数
    
    # 饱和度参数
    sat_alpha: float = 0.5    # 饱和度计算参数
    sat_beta: float = 0.3     # 饱和度计算参数
    
    # 场景生成
    n_scenarios: int = 100    # 场景数量 |Ω|
    random_seed: int = 42     # 随机种子
    
    # CVXPY/HiGHS 求解器配置 (T001/T002)
    solver_backend: str = "HIGHS"  # CVXPY 后端: HIGHS, ECOS, SCS
    solver_verbose: bool = False   # 求解器日志
    solver_timeout: int = 3600     # 求解器超时 (秒)
    mip_gap: float = 0.01          # MIP 相对间隙容差
    solver_use_gpu: bool = False   # 是否启用GPU加速 (仅SCS支持)
    solver_gpu_id: int = 0         # GPU设备ID
    
    # 子问题 / 算法配置
    subproblem_max_iter: int = 100
    subproblem_tol: float = 1e-4
    feas_pump_max_iter: int = 50
    feas_pump_tol: float = 1e-3
    dro_enabled: bool = True
    dro_confidence_level: float = 0.95
    cvar_budget_enabled: bool = True
    cvar_budget_eta: float = 0.25

    # Proximal Bundle Method 参数 (Eq. 32)
    bundle_max_iter: int = 100     # Bundle Method 最大迭代
    bundle_tol: float = 1e-4       # 收敛容差
    bundle_step: float = 0.1       # 步长参数
    bundle_mu: float = 1.0         # 近端参数 μ
    bundle_m_L: float = 0.1        # 线搜索下降因子
    bundle_size: int = 20          # Bundle 最大大小
    
    # Lagrangian 松弛参数 (Eq. 31)
    lagrangian_max_iter: int = 50  # Lagrangian 最大迭代
    lagrangian_step_init: float = 1.0   # 初始步长
    lagrangian_step_decay: float = 0.95 # 步长衰减
    
    # w* 网格搜索参数
    w_grid_min: float = 0.0     # 权重下界
    w_grid_max: float = 1.0     # 权重上界
    w_grid_step: float = 0.05   # 网格步长
    
    # PPS 权重参数
    w_O: float = 0.25           # PPS进攻权重
    w_I: float = 0.15           # PPS影响力权重
    w_P: float = 0.15           # PPS潜力权重
    w_D: float = 0.15           # PPS防守权重
    w_R: float = 0.10           # PPS篮板权重
    w_A: float = 0.10           # PPS助攻权重
    w_B: float = 0.10           # PPS品牌权重
    
    # Task 3: Expansion Plumbing (Inject params here to avoid signature changes)
    expansion_params: Optional['ExpansionParameters'] = None
    expansion_context: Optional[dict] = field(default_factory=dict)
    
    def __post_init__(self):
        """验证参数范围"""
        assert self.n_scenarios > 0, f"n_scenarios must be > 0, got {self.n_scenarios}"
        assert self.bundle_max_iter > 0, f"bundle_max_iter must be > 0, got {self.bundle_max_iter}"
        assert self.bundle_tol > 0, f"bundle_tol must be > 0, got {self.bundle_tol}"
        assert 0 <= self.w_grid_min < self.w_grid_max <= 1, "w_grid range must be in [0, 1]"
        assert self.solver_backend in ["HIGHS", "ECOS", "SCS", "OSQP", "CLARABEL"], f"Invalid solver_backend: {self.solver_backend}"
        assert self.mip_gap > 0, f"mip_gap must be > 0, got {self.mip_gap}"
        assert self.bundle_mu > 0, f"bundle_mu must be > 0, got {self.bundle_mu}"
        assert 0 < self.lagrangian_step_decay <= 1, f"lagrangian_step_decay must be in (0, 1], got {self.lagrangian_step_decay}"


@dataclass
class InitialStateParameters:
    """
    初始状态 S_0 参数
    
    Attributes:
        initial_cash: 初始现金 ($M)
        initial_debt: 初始债务 ($M)
        cap_2026: 2025-26 工资帽 ($M)
        luxury_tax_threshold: 奢侈税阈值 ($M)
        roster_file: 阵容文件路径（可选）
        initial_fan_sat: 初始球迷满意度
        initial_brand: 初始品牌价值 ($M)
    """
    # 财务
    initial_cash: float = 50.0     # 初始现金 ($M)
    initial_debt: float = 0.0      # 初始债务 ($M)
    
    # 联盟
    cap_2026: float = 140.588      # 2025-26 工资帽 ($M)
    luxury_tax_threshold: float = 170.814 # 奢侈税阈值 ($M)
    apron: float = 250.0           # 围裙线/硬上限 ($M) - 超过此值无法签人
    
    # 阵容 (从文件加载或模拟)
    roster_file: Optional[str] = None
    
    # 市场
    initial_fan_sat: float = 0.7   # 初始球迷满意度
    initial_brand: float = 3000.0  # 初始品牌价值 ($M)
    
    # 化学反应/历史状态
    initial_days_stable: int = 90  # 初始稳定期(天)
    initial_streak: int = 3        # 初始连胜/连败
    initial_win_rate: float = 0.6  # 初始胜率
    
    # DRO 参数
    rho_mu: float = 0.1            # DRO均值偏差半径
    rho_sigma: float = 0.2         # DRO方差偏差半径
    
    def __post_init__(self):
        """验证参数范围"""
        assert self.initial_cash >= 0, f"initial_cash must be >= 0, got {self.initial_cash}"
        assert self.initial_debt >= 0, f"initial_debt must be >= 0, got {self.initial_debt}"
        assert self.cap_2026 > 0, f"cap_2026 must be > 0, got {self.cap_2026}"
        assert self.luxury_tax_threshold > 0, f"luxury_tax_threshold must be > 0, got {self.luxury_tax_threshold}"
        assert 0 <= self.initial_fan_sat <= 1, f"initial_fan_sat must be in [0, 1], got {self.initial_fan_sat}"


@dataclass
class MediaParameters:
    """
    Task 4: 媒体战略参数 (Media Strategy Parameters)
    参考: T4.tex, data-model.md
    """
    # 核心开关
    media_enabled: bool = False             # 是否启用媒体策略
    
    # 流媒体参数
    base_streaming_rev: float = 15.0        # M$ (基础年度潜力)
    streaming_elasticity: float = 0.5       # 对投资的敏感度 (α in R_stream = Base * r^α)
    streaming_cost_factor: float = 2.0      # 二次成本系数: C_stream = factor * r^2
    streaming_win_elasticity: float = 0.005 # ε_win: 胜场对流媒体收入的敏感度 (低于门票)
    
    # 赞助参数
    base_sponsor_rev_per_unit: float = 1.0  # M$ 每赞助单元年度收入
    sponsor_cost_per_unit: float = 0.2      # M$ 每单元服务成本
    sponsor_win_elasticity: float = 0.005   # ε_win: 胜场对赞助收入的敏感度 (低于门票)
    max_sponsors: int = 20
    
    # 品牌反馈 (FanBase 动态)
    brand_media_lift: float = 0.05          # γ: r_stream 对 FanBase 的边际影响


@dataclass
class ExpansionParameters:
    """
    Task 3: 扩军冲击参数 (Expansion Shock Parameters)
    参考: T3.tex
    """
    # 核心开关
    ENABLED: bool = False
    expansion_enabled: bool = False  # CSV 兼容别名
    
    # 扩军球队参数
    NEW_TEAMS_COUNT: int = 2
    N_0: int = 30
    DELTA_26_27: float = 0.30  # Year 1 weak team factor
    DELTA_27_28: float = 0.20  # Year 2 weak team factor
    
    # 成本参数 ($M)
    CD_TRAVEL: float = 0.012  # $12k / 1000km  (unit: $M / 1000km -> 0.012)
    LAMBDA_COMP: float = 0.20 # Competition density multiplier
    
    # 收入参数 (Elasticity/Growth factors)
    XI_NAT: float = 0.06      # National TV growth
    XI_RSN: float = 0.50      # RSN growth sensitivity to wins
    PSI_RSN: float = 0.35     # RSN competition penalty
    XI_STR: float = 0.10      # Streaming growth
    PSI_STR: float = 0.20     # Streaming competition penalty
    XI_GATE: float = 0.60     # Gate sensitivity to wins
    PSI_GATE: float = 0.15    # Gate competition penalty
    XI_MERCH: float = 0.45    # Merch sensitivity to wins
    XI_STORY: float = 0.05    # Merch "storyline" growth
    XI_SPON: float = 0.55     # Sponsor sensitivity to wins
    PSI_SPON: float = 0.25    # Sponsor competition penalty
    
    # 扩军选秀参数
    PROTECTED_COUNT: int = 8
    PICK_PROB: float = 0.08   # p_pick
    
    def __post_init__(self):
        """同步 ENABLED 和 expansion_enabled"""
        if self.expansion_enabled and not self.ENABLED:
            self.ENABLED = self.expansion_enabled


@dataclass
class InputParameters:
    """
    完整输入参数集 (Table 1)
    
    Attributes:
        fixed: 固定参数
        configurable: 可配置参数
        initial: 初始状态参数
        expansion: 扩军参数 (Task 3)
        media: 媒体战略参数 (Task 4)
    """
    fixed: FixedParameters = field(default_factory=FixedParameters)
    configurable: ConfigurableParameters = field(default_factory=ConfigurableParameters)
    initial: InitialStateParameters = field(default_factory=InitialStateParameters)
    expansion: ExpansionParameters = field(default_factory=ExpansionParameters)
    media: MediaParameters = field(default_factory=MediaParameters)
    
    @classmethod
    def from_csv(cls, path: str) -> 'InputParameters':
        """
        从 CSV 配置文件加载参数
        
        Args:
            path: CSV 文件路径
            
        Returns:
            InputParameters: 输入参数对象
        """
        fixed_data = {}
        config_data = {}
        initial_data = {}
        expansion_data = {}
        media_data = {}
        
        type_converters = {
            'int': int,
            'float': float,
            'bool': lambda x: str(x).lower() in ('true', '1', 'yes'),
            'str': str,
        }
        
        with open(path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                category = row['category']
                name = row['name']
                value_str = row['value']
                value_type = row['type']
                
                # 跳过空值（可选参数）
                if value_str == '' or value_str is None:
                    value = None
                else:
                    converter = type_converters.get(value_type, str)
                    value = converter(value_str)
                
                if category == 'fixed':
                    fixed_data[name] = value
                elif category == 'configurable':
                    config_data[name] = value
                elif category == 'initial':
                    initial_data[name] = value
                elif category == 'expansion':
                    expansion_data[name] = value
                elif category == 'media':
                    media_data[name] = value
        
        # 过滤 None 值
        fixed_data = {k: v for k, v in fixed_data.items() if v is not None}
        config_data = {k: v for k, v in config_data.items() if v is not None}
        initial_data = {k: v for k, v in initial_data.items() if v is not None}
        expansion_data = {k: v for k, v in expansion_data.items() if v is not None}
        media_data = {k: v for k, v in media_data.items() if v is not None}
        
        fixed = FixedParameters(**fixed_data)
        configurable = ConfigurableParameters(**config_data)
        initial = InitialStateParameters(**initial_data)
        expansion = ExpansionParameters(**expansion_data)
        media = MediaParameters(**media_data)
        
        return cls(fixed=fixed, configurable=configurable, initial=initial, expansion=expansion, media=media)

    def to_csv(self, path: str) -> None:
        """
        保存参数到 CSV 配置文件
        
        Args:
            path: CSV 文件路径
        """
        from dataclasses import asdict
        
        # 参数描述映射
        descriptions = {
            # Fixed
            'H': '规划期限(月)',
            'delta_t': '时间步长(月)',
            'T0': '竞争力窗口(月)',
            'alpha': 'CVaR置信水平',
            'eta': '风险预算',
            'S_min': '最低竞争力阈值',
            'r_debt': '债务利率(年化)',
            'min_dscr': '最低偿债覆盖率',
            'D_max': '最大债务限额($M)',
            'roster_min': '最少阵容人数',
            'roster_max': '最多阵容人数',
            # Configurable
            'a0': '胜场映射截距(Eq.1)',
            'a1': '胜场映射斜率(Eq.1)',
            'chem_base': '化学基础系数(Eq.5)',
            'chem_streak': '连胜增益(Eq.5)',
            'chem_stability': '稳定性增益(Eq.5)',
            'coach_effect': '教练系数(Eq.7)',
            'sat_alpha': '饱和度计算参数',
            'sat_beta': '饱和度计算参数',
            'n_scenarios': '场景数量',
            'random_seed': '随机种子',
            'solver_backend': 'CVXPY后端',
            'solver_verbose': '求解器日志',
            'solver_timeout': '求解器超时(秒)',
            'mip_gap': 'MIP相对间隙容差',
            'subproblem_max_iter': '子问题最大迭代次数',
            'subproblem_tol': '子问题收敛容差',
            'feas_pump_max_iter': '可行性泵最大迭代',
            'feas_pump_tol': '可行性泵容差',
            'dro_enabled': '是否启用DRO',
            'dro_confidence_level': 'DRO置信水平',
            'cvar_budget_enabled': '是否启用CVaR预算约束',
            'cvar_budget_eta': 'CVaR预算参数eta',
            'bundle_max_iter': 'Bundle最大迭代',
            'bundle_tol': '收敛容差',
            'bundle_step': '步长参数',
            'bundle_mu': '近端参数μ',
            'bundle_m_L': '线搜索下降因子',
            'bundle_size': 'Bundle最大大小',
            'lagrangian_max_iter': 'Lagrangian最大迭代',
            'lagrangian_step_init': '初始步长',
            'lagrangian_step_decay': '步长衰减',
            'w_grid_min': '权重下界',
            'w_grid_max': '权重上界',
            'w_grid_step': '网格步长',
            # Initial
            'initial_cash': '初始现金($M)',
            'initial_debt': '初始债务($M)',
            'cap_2026': '2025-26工资帽($M)',
            'luxury_tax_threshold': '奢侈税阈值($M)',
            'initial_fan_sat': '初始球迷满意度',
            'initial_brand': '初始品牌价值($M)',
            'roster_file': '阵容文件路径',
            # Expansion
            'ENABLED': '是否启用扩军',
            'NEW_TEAMS_COUNT': '新增球队数量',
            'CD_TRAVEL': '单位距离差旅成本系数',
            'LAMBDA_COMP': '竞争密度乘数',
            'XI_NAT': '全美电视收入增长系数',
        }
        
        def get_type_name(value) -> str:
            if isinstance(value, bool):
                return 'bool'
            elif isinstance(value, int):
                return 'int'
            elif isinstance(value, float):
                return 'float'
            else:
                return 'str'
        
        rows = []
        
        # Helper to process each section
        def process_section(section_name, data_obj):
            for name, value in asdict(data_obj).items():
                rows.append({
                    'category': section_name,
                    'name': name,
                    'value': value if value is not None else '',
                    'type': get_type_name(value) if value is not None else 'str',
                    'description': descriptions.get(name, ''),
                    'min': '',
                    'max': '',
                })

        process_section('fixed', self.fixed)
        process_section('configurable', self.configurable)
        process_section('initial', self.initial)
        process_section('expansion', self.expansion)
        
        with open(path, 'w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=['category', 'name', 'value', 'type', 'description', 'min', 'max'])
            writer.writeheader()
            writer.writerows(rows)

    @classmethod
    def from_yaml(cls, path: str) -> 'InputParameters':
        """
        从 YAML 配置文件加载
        
        Args:
            path: YAML 文件路径
            
        Returns:
            InputParameters: 输入参数对象
        """
        with open(path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
        
        fixed = FixedParameters(**data.get('fixed', {}))
        configurable = ConfigurableParameters(**data.get('configurable', {}))
        initial = InitialStateParameters(**data.get('initial', {}))
        expansion = ExpansionParameters(**data.get('expansion', {}))
        
        return cls(fixed=fixed, configurable=configurable, initial=initial, expansion=expansion)
    
    def to_yaml(self, path: str) -> None:
        """
        保存到 YAML 配置文件
        
        Args:
            path: YAML 文件路径
        """
        from dataclasses import asdict
        data = {
            'fixed': asdict(self.fixed),
            'configurable': asdict(self.configurable),
            'initial': asdict(self.initial),
            'expansion': asdict(self.expansion),
        }
        
        with open(path, 'w', encoding='utf-8') as f:
            yaml.safe_dump(data, f, default_flow_style=False, allow_unicode=True)
    
    def validate(self) -> List[str]:
        """
        验证参数完整性
        
        Returns:
            List[str]: 错误列表（空列表表示验证通过）
        """
        errors = []
        
        # 固定参数验证
        if not 0 < self.fixed.alpha < 1:
            errors.append("alpha must be in (0, 1)")
        if not 0 < self.fixed.eta < 1:
            errors.append("eta must be in (0, 1)")
        if not 0 < self.fixed.S_min < 1:
            errors.append("S_min must be in (0, 1)")
        
        # 可配置参数验证
        if self.configurable.n_scenarios <= 0:
            errors.append("n_scenarios must be > 0")
        if self.configurable.bundle_tol <= 0:
            errors.append("bundle_tol must be > 0")
        
        # 初始状态验证
        if self.initial.initial_cash < 0:
            errors.append("initial_cash must be >= 0")
        if self.initial.initial_debt < 0:
            errors.append("initial_debt must be >= 0")
        
        return errors
