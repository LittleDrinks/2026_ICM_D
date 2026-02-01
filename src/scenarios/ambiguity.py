"""
矩基模糊集: Eq. 16

论文章节: Section 4.2 (Distributionally Robust Optimization)

公式映射:
- Eq. 16: MomentAmbiguitySet - 矩基模糊集定义
"""

from dataclasses import dataclass, field
from typing import Tuple
import numpy as np


@dataclass
class MomentAmbiguitySet:
    """
    矩基模糊集 (Eq. 16)
    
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
