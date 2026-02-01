"""
矩基模糊集: Eq. 31

论文章节: Section 4.2 (Distributionally Robust Optimization)

公式映射:
- Eq. 31: MomentAmbiguitySet - 矩基模糊集定义
- T008: worst_case_expectation() - DRO 最坏期望接口
"""

from dataclasses import dataclass, field
from typing import Tuple, Optional, Callable, Dict
import numpy as np

# @formula: Eq.31 - Moment Ambiguity Set Definition
# @var: \mathcal{P}_t (MomentAmbiguitySet) - 矩基模糊集
@dataclass
class MomentAmbiguitySet:
    """
    矩基模糊集 (Eq. 31)
    
    P_t = {P : |E_P[xi] - mu_hat| <= rho_mu,
               |Var_P[xi]^{1/2} - sigma_hat| <= rho_sigma}
    
    定义一个以样本均值和标准差为中心，以置信半径为边界的分布集合。
    
    Attributes:
        mu_hat: 均值估计 [dim: n_vars]
        sigma_hat: 标准差估计 [dim: n_vars]
        rho_mu: 均值置信半径 [dim: n_vars]
        rho_sigma: 标准差置信半径 [dim: n_vars]
    """
    mu_hat: np.ndarray
    sigma_hat: np.ndarray
    rho_mu: np.ndarray
    rho_sigma: np.ndarray
    
    def __post_init__(self):
        """验证维度一致性"""
        self.mu_hat = np.asarray(self.mu_hat, dtype=np.float64)
        self.sigma_hat = np.asarray(self.sigma_hat, dtype=np.float64)
        self.rho_mu = np.asarray(self.rho_mu, dtype=np.float64)
        self.rho_sigma = np.asarray(self.rho_sigma, dtype=np.float64)
        
        n = len(self.mu_hat)
        assert len(self.sigma_hat) == n, f"sigma_hat dim mismatch: {len(self.sigma_hat)} != {n}"
        assert len(self.rho_mu) == n, f"rho_mu dim mismatch: {len(self.rho_mu)} != {n}"
        assert len(self.rho_sigma) == n, f"rho_sigma dim mismatch: {len(self.rho_sigma)} != {n}"
        
        # 标准差和半径必须非负
        assert np.all(self.sigma_hat >= 0), "sigma_hat must be non-negative"
        assert np.all(self.rho_mu >= 0), "rho_mu must be non-negative"
        assert np.all(self.rho_sigma >= 0), "rho_sigma must be non-negative"
    
    @property
    def dim(self) -> int:
        """随机变量维度"""
        return len(self.mu_hat)
    
    # @formula: Eq.31 - Worst-case Expectation over Ambiguity Set
    # @var: \min_{P\in\mathcal{P}_t} E_P[g(\xi)] (float) - 最坏期望值
    def worst_case_expectation(
        self,
        g: Callable[[np.ndarray], float],
        n_samples: int = 1000,
        seed: Optional[int] = None,
        maximize: bool = False,
    ) -> Tuple[float, np.ndarray, np.ndarray]:
        """
        计算最坏情况期望 (T008, Eq. 31)
        
        min_{P ∈ P_t} E_P[g(ξ)]  (或 max，取决于 maximize 参数)
        
        使用闭式解：对于矩基模糊集和线性/凸函数，
        最坏情况分布在边界上取得。
        
        Args:
            g: 随机变量的函数 g(xi) -> float
            n_samples: 用于蒙特卡洛估计的样本数
            maximize: 是否求最大期望（默认最小期望）
            seed: 随机种子
            
        Returns:
            (worst_expectation, worst_mu, worst_sigma):
                最坏期望值、最坏情况均值、最坏情况标准差
        """
        if seed is not None:
            np.random.seed(seed)
        
        # 策略：遍历模糊集边界上的极端分布
        # 对于矩基模糊集，考虑 2^d 个角点 (均值 +/- rho_mu)
        
        best_expectation = float('inf') if not maximize else float('-inf')
        best_mu = self.mu_hat.copy()
        best_sigma = self.sigma_hat.copy()
        
        # 遍历均值的极端情况 (每个维度取 +rho 或 -rho)
        n_dim = self.dim
        
        # 对于高维情况，使用启发式搜索
        if n_dim > 10:
            # 随机采样极端点
            n_corners = min(100, 2 ** n_dim)
            for _ in range(n_corners):
                signs = np.random.choice([-1, 1], size=n_dim)
                test_mu = self.mu_hat + signs * self.rho_mu
                test_sigma = self.sigma_hat + self.rho_sigma  # 风险厌恶取高方差
                
                # 蒙特卡洛估计期望
                samples = np.random.normal(test_mu, test_sigma, size=(n_samples, n_dim))
                expectations = np.array([g(s) for s in samples])
                expected_g = np.mean(expectations)
                
                if (not maximize and expected_g < best_expectation) or \
                   (maximize and expected_g > best_expectation):
                    best_expectation = expected_g
                    best_mu = test_mu.copy()
                    best_sigma = test_sigma.copy()
        else:
            # 枚举所有角点
            for i in range(2 ** n_dim):
                signs = np.array([(i >> j) & 1 for j in range(n_dim)]) * 2 - 1
                test_mu = self.mu_hat + signs * self.rho_mu
                test_sigma = self.sigma_hat + self.rho_sigma
                
                # 蒙特卡洛估计
                samples = np.random.normal(test_mu, test_sigma, size=(n_samples, n_dim))
                expectations = np.array([g(s) for s in samples])
                expected_g = np.mean(expectations)
                
                if (not maximize and expected_g < best_expectation) or \
                   (maximize and expected_g > best_expectation):
                    best_expectation = expected_g
                    best_mu = test_mu.copy()
                    best_sigma = test_sigma.copy()
        
        return best_expectation, best_mu, best_sigma
    
    def validate_distribution(
        self,
        mu: np.ndarray,
        sigma: np.ndarray,
    ) -> Tuple[bool, Dict[str, float]]:
        """
        校验给定分布是否在模糊集内 (T008)
        
        Args:
            mu: 待校验的均值
            sigma: 待校验的标准差
            
        Returns:
            (is_valid, violations): 是否有效及违反量
        """
        mu = np.asarray(mu)
        sigma = np.asarray(sigma)
        
        mu_violation = np.abs(mu - self.mu_hat) - self.rho_mu
        sigma_violation = np.abs(sigma - self.sigma_hat) - self.rho_sigma
        
        is_valid = np.all(mu_violation <= 0) and np.all(sigma_violation <= 0)
        
        violations = {
            "mu_max_violation": float(np.max(np.maximum(0, mu_violation))),
            "sigma_max_violation": float(np.max(np.maximum(0, sigma_violation))),
        }
        
        return is_valid, violations
    
    def get_worst_case_mean(self, direction: np.ndarray) -> np.ndarray:
        """
        获取给定方向上的最坏情况均值
        
        对于最小化问题，最坏情况是在约束范围内使目标最大的均值。
        
        Args:
            direction: 方向向量（正表示减少收益，负表示增加成本）
            
        Returns:
            worst_mu: 最坏情况均值
        """
        direction = np.asarray(direction)
        assert len(direction) == self.dim
        
        # 沿方向最大化/最小化
        worst_mu = self.mu_hat + np.sign(direction) * self.rho_mu
        return worst_mu
    
    def get_worst_case_std(self, risk_averse: bool = True) -> np.ndarray:
        """
        获取最坏情况标准差
        
        Args:
            risk_averse: 是否风险厌恶（True 选择较大 std）
            
        Returns:
            worst_sigma: 最坏情况标准差
        """
        if risk_averse:
            return self.sigma_hat + self.rho_sigma
        else:
            return np.maximum(self.sigma_hat - self.rho_sigma, 0)
    
    def contains_distribution(
        self,
        mu: np.ndarray,
        sigma: np.ndarray,
    ) -> bool:
        """
        检查给定分布是否在模糊集内
        
        Args:
            mu: 均值
            sigma: 标准差
            
        Returns:
            bool: 是否在模糊集内
        """
        mu = np.asarray(mu)
        sigma = np.asarray(sigma)
        
        mu_in_set = np.all(np.abs(mu - self.mu_hat) <= self.rho_mu)
        sigma_in_set = np.all(np.abs(sigma - self.sigma_hat) <= self.rho_sigma)
        
        return mu_in_set and sigma_in_set
    
    def sample_from_worst_case(
        self,
        n_samples: int,
        risk_averse: bool = True,
        seed: int = None,
    ) -> np.ndarray:
        """
        从最坏情况分布中采样
        
        假设正态分布，使用最坏情况均值和标准差。
        
        Args:
            n_samples: 采样数量
            risk_averse: 是否风险厌恶
            seed: 随机种子
            
        Returns:
            samples: 采样结果 [n_samples, dim]
        """
        if seed is not None:
            np.random.seed(seed)
        
        worst_mu = self.mu_hat  # 使用中心均值
        worst_sigma = self.get_worst_case_std(risk_averse)
        
        samples = np.random.normal(
            loc=worst_mu,
            scale=worst_sigma,
            size=(n_samples, self.dim)
        )
        
        return samples


# @formula: Eq.31 - Ambiguity Radius Calibration
# @var: (rho_mu, rho_sigma) (Tuple[float, float]) - 均值与标准差半径
def compute_ambiguity_radius(
    sample_size: int,
    confidence_level: float = 0.95,
    sample_std: float = 1.0,
) -> Tuple[float, float]:
    """
    计算模糊集半径
    
    基于样本量和置信水平计算均值和标准差的置信半径。
    使用中心极限定理和 chi-squared 分布。
    
    Args:
        sample_size: 样本量 n
        confidence_level: 置信水平 (e.g., 0.95)
        sample_std: 样本标准差
        
    Returns:
        (rho_mu, rho_sigma): 均值半径和标准差半径
    """
    from scipy import stats
    
    n = sample_size
    alpha = 1 - confidence_level
    
    # 均值置信区间半径 (t 分布)
    t_crit = stats.t.ppf(1 - alpha / 2, df=n - 1)
    rho_mu = t_crit * sample_std / np.sqrt(n)
    
    # 标准差置信区间半径 (chi-squared 分布)
    chi2_lower = stats.chi2.ppf(alpha / 2, df=n - 1)
    chi2_upper = stats.chi2.ppf(1 - alpha / 2, df=n - 1)
    
    # 标准差的置信区间
    sigma_lower = sample_std * np.sqrt((n - 1) / chi2_upper)
    sigma_upper = sample_std * np.sqrt((n - 1) / chi2_lower)
    
    rho_sigma = (sigma_upper - sigma_lower) / 2
    
    return rho_mu, rho_sigma


# @formula: Eq.31 - Ambiguity Set Update
# @var: MomentAmbiguitySet - 更新后的模糊集
def update_ambiguity_set(
    current_set: MomentAmbiguitySet,
    new_observations: np.ndarray,
    decay_factor: float = 0.9,
) -> MomentAmbiguitySet:
    """
    根据新观测更新模糊集
    
    使用指数加权移动平均更新均值和标准差估计。
    随着数据积累，置信半径缩小。
    
    Args:
        current_set: 当前模糊集
        new_observations: 新观测 [n_new, dim]
        decay_factor: 衰减因子（越小越重视新数据）
        
    Returns:
        updated_set: 更新后的模糊集
    """
    new_obs = np.asarray(new_observations)
    
    if new_obs.ndim == 1:
        new_obs = new_obs.reshape(1, -1)
    
    n_new = len(new_obs)
    
    # 新数据的样本统计量
    new_mu = np.mean(new_obs, axis=0)
    new_sigma = np.std(new_obs, axis=0, ddof=1) if n_new > 1 else current_set.sigma_hat
    
    # 指数加权更新
    updated_mu = decay_factor * current_set.mu_hat + (1 - decay_factor) * new_mu
    updated_sigma = decay_factor * current_set.sigma_hat + (1 - decay_factor) * new_sigma
    
    # 半径随观测增加而缩小
    shrink_factor = 1 / np.sqrt(1 + n_new)
    updated_rho_mu = current_set.rho_mu * shrink_factor
    updated_rho_sigma = current_set.rho_sigma * shrink_factor
    
    return MomentAmbiguitySet(
        mu_hat=updated_mu,
        sigma_hat=updated_sigma,
        rho_mu=updated_rho_mu,
        rho_sigma=updated_rho_sigma,
    )
