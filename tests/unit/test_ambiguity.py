"""
模糊集单元测试 (T016)

测试 src/scenarios/ambiguity.py 的矩基模糊集实现
覆盖最坏期望 (Eq. 31) 与矩约束验证
"""

import pytest
import numpy as np
from numpy.testing import assert_allclose, assert_array_less

from src.scenarios.ambiguity import (
    MomentAmbiguitySet,
    compute_ambiguity_radius,
    update_ambiguity_set,
)


class TestMomentAmbiguitySet:
    """矩基模糊集测试 (Eq. 31)"""
    
    @pytest.fixture
    def simple_set(self):
        """创建简单 1D 模糊集"""
        return MomentAmbiguitySet(
            mu_hat=np.array([0.0]),
            sigma_hat=np.array([1.0]),
            rho_mu=np.array([0.1]),
            rho_sigma=np.array([0.05]),
        )
    
    @pytest.fixture
    def multi_dim_set(self):
        """创建 3D 模糊集"""
        return MomentAmbiguitySet(
            mu_hat=np.array([1.0, 2.0, 3.0]),
            sigma_hat=np.array([0.5, 1.0, 1.5]),
            rho_mu=np.array([0.1, 0.2, 0.3]),
            rho_sigma=np.array([0.05, 0.1, 0.15]),
        )
    
    def test_creation(self, simple_set):
        """测试模糊集创建"""
        assert simple_set.dim == 1
        assert simple_set.mu_hat[0] == 0.0
        assert simple_set.sigma_hat[0] == 1.0
    
    def test_dimension_mismatch_raises(self):
        """维度不匹配应抛出异常"""
        with pytest.raises(AssertionError):
            MomentAmbiguitySet(
                mu_hat=np.array([0.0, 1.0]),
                sigma_hat=np.array([1.0]),  # 维度不匹配
                rho_mu=np.array([0.1, 0.1]),
                rho_sigma=np.array([0.05, 0.05]),
            )
    
    def test_negative_sigma_raises(self):
        """负标准差应抛出异常"""
        with pytest.raises(AssertionError):
            MomentAmbiguitySet(
                mu_hat=np.array([0.0]),
                sigma_hat=np.array([-1.0]),  # 负值
                rho_mu=np.array([0.1]),
                rho_sigma=np.array([0.05]),
            )
    
    def test_worst_case_expectation_identity(self, simple_set):
        """恒等函数的最坏期望应接近均值边界"""
        # g(x) = x 的最坏期望 (minimize) 应该接近 mu - rho
        worst_exp, worst_mu, worst_sigma = simple_set.worst_case_expectation(
            g=lambda x: x[0],
            n_samples=5000,
            seed=42,
            maximize=False,
        )
        
        # 最小化时应选择 mu_hat - rho_mu
        expected_worst = simple_set.mu_hat[0] - simple_set.rho_mu[0]
        assert abs(worst_exp - expected_worst) < 0.2  # 蒙特卡洛误差容忍
    
    def test_worst_case_expectation_maximize(self, simple_set):
        """最大化恒等函数的最坏期望"""
        worst_exp, worst_mu, worst_sigma = simple_set.worst_case_expectation(
            g=lambda x: x[0],
            n_samples=5000,
            seed=42,
            maximize=True,
        )
        
        # 最大化时应选择 mu_hat + rho_mu
        expected_worst = simple_set.mu_hat[0] + simple_set.rho_mu[0]
        assert abs(worst_exp - expected_worst) < 0.2
    
    def test_worst_case_quadratic(self, simple_set):
        """二次函数的最坏期望（方差项）"""
        # g(x) = x^2 的期望 = mu^2 + sigma^2
        # 最大化时应选择较大的 sigma
        worst_exp, worst_mu, worst_sigma = simple_set.worst_case_expectation(
            g=lambda x: x[0] ** 2,
            n_samples=5000,
            seed=42,
            maximize=True,
        )
        
        # 最大 sigma 应被选中
        assert worst_sigma[0] >= simple_set.sigma_hat[0]
    
    def test_validate_distribution_center(self, multi_dim_set):
        """中心分布应在模糊集内"""
        is_valid, violations = multi_dim_set.validate_distribution(
            mu=multi_dim_set.mu_hat,
            sigma=multi_dim_set.sigma_hat,
        )
        
        assert is_valid
        assert violations["mu_max_violation"] == 0.0
        assert violations["sigma_max_violation"] == 0.0
    
    def test_validate_distribution_boundary(self, simple_set):
        """边界分布应在模糊集内"""
        is_valid, _ = simple_set.validate_distribution(
            mu=simple_set.mu_hat + simple_set.rho_mu,  # 边界
            sigma=simple_set.sigma_hat,
        )
        
        assert is_valid
    
    def test_validate_distribution_outside(self, simple_set):
        """超出边界的分布应不在模糊集内"""
        is_valid, violations = simple_set.validate_distribution(
            mu=simple_set.mu_hat + 2 * simple_set.rho_mu,  # 超出边界
            sigma=simple_set.sigma_hat,
        )
        
        assert not is_valid
        assert violations["mu_max_violation"] > 0
    
    def test_contains_distribution(self, multi_dim_set):
        """contains_distribution 方法测试"""
        # 中心点
        assert multi_dim_set.contains_distribution(
            multi_dim_set.mu_hat, multi_dim_set.sigma_hat
        )
        
        # 外部点
        assert not multi_dim_set.contains_distribution(
            multi_dim_set.mu_hat + 10 * multi_dim_set.rho_mu,
            multi_dim_set.sigma_hat,
        )
    
    def test_get_worst_case_mean(self, multi_dim_set):
        """测试最坏情况均值获取"""
        direction = np.array([1.0, -1.0, 1.0])
        worst_mu = multi_dim_set.get_worst_case_mean(direction)
        
        # 正方向取 mu + rho，负方向取 mu - rho
        expected = multi_dim_set.mu_hat + np.sign(direction) * multi_dim_set.rho_mu
        assert_allclose(worst_mu, expected)
    
    def test_get_worst_case_std_risk_averse(self, simple_set):
        """风险厌恶时取较大标准差"""
        worst_sigma = simple_set.get_worst_case_std(risk_averse=True)
        
        expected = simple_set.sigma_hat + simple_set.rho_sigma
        assert_allclose(worst_sigma, expected)
    
    def test_get_worst_case_std_risk_seeking(self, simple_set):
        """风险偏好时取较小标准差"""
        worst_sigma = simple_set.get_worst_case_std(risk_averse=False)
        
        expected = np.maximum(simple_set.sigma_hat - simple_set.rho_sigma, 0)
        assert_allclose(worst_sigma, expected)
    
    def test_sample_from_worst_case(self, multi_dim_set):
        """从最坏情况分布采样"""
        samples = multi_dim_set.sample_from_worst_case(
            n_samples=1000,
            risk_averse=True,
            seed=42,
        )
        
        assert samples.shape == (1000, 3)
        
        # 样本均值应接近 mu_hat
        sample_mean = np.mean(samples, axis=0)
        assert_allclose(sample_mean, multi_dim_set.mu_hat, atol=0.2)


class TestComputeAmbiguityRadius:
    """模糊集半径计算测试"""
    
    def test_basic_computation(self):
        """基本半径计算"""
        rho_mu, rho_sigma = compute_ambiguity_radius(
            sample_size=100,
            confidence_level=0.95,
            sample_std=1.0,
        )
        
        assert rho_mu > 0
        assert rho_sigma > 0
    
    def test_larger_sample_smaller_radius(self):
        """样本量越大，半径越小"""
        rho_mu_small, _ = compute_ambiguity_radius(sample_size=50, sample_std=1.0)
        rho_mu_large, _ = compute_ambiguity_radius(sample_size=500, sample_std=1.0)
        
        assert rho_mu_large < rho_mu_small
    
    def test_higher_confidence_larger_radius(self):
        """置信水平越高，半径越大"""
        rho_mu_low, _ = compute_ambiguity_radius(
            sample_size=100, confidence_level=0.90, sample_std=1.0
        )
        rho_mu_high, _ = compute_ambiguity_radius(
            sample_size=100, confidence_level=0.99, sample_std=1.0
        )
        
        assert rho_mu_high > rho_mu_low


class TestUpdateAmbiguitySet:
    """模糊集更新测试"""
    
    def test_update_shrinks_radius(self):
        """新观测应缩小半径"""
        initial_set = MomentAmbiguitySet(
            mu_hat=np.array([0.0]),
            sigma_hat=np.array([1.0]),
            rho_mu=np.array([0.5]),
            rho_sigma=np.array([0.25]),
        )
        
        new_obs = np.random.normal(0.0, 1.0, size=(10, 1))
        
        updated_set = update_ambiguity_set(initial_set, new_obs, decay_factor=0.9)
        
        # 半径应缩小
        assert updated_set.rho_mu[0] < initial_set.rho_mu[0]
        assert updated_set.rho_sigma[0] < initial_set.rho_sigma[0]
    
    def test_update_shifts_mean(self):
        """新观测应影响均值估计"""
        initial_set = MomentAmbiguitySet(
            mu_hat=np.array([0.0]),
            sigma_hat=np.array([1.0]),
            rho_mu=np.array([0.5]),
            rho_sigma=np.array([0.25]),
        )
        
        # 新数据均值偏向正方向
        new_obs = np.ones((10, 1)) * 2.0
        
        updated_set = update_ambiguity_set(initial_set, new_obs, decay_factor=0.5)
        
        # 均值应向正方向移动
        assert updated_set.mu_hat[0] > initial_set.mu_hat[0]


class TestDROIntegration:
    """DRO 与模糊集集成测试"""
    
    def test_dro_vs_deterministic_difference(self):
        """DRO 解应与确定性解存在差异"""
        # 创建模糊集
        amb_set = MomentAmbiguitySet(
            mu_hat=np.array([100.0]),  # 期望收益
            sigma_hat=np.array([20.0]),
            rho_mu=np.array([5.0]),  # 较大的模糊性
            rho_sigma=np.array([3.0]),
        )
        
        # 利润函数
        def profit(x):
            return x[0]
        
        # 确定性期望
        det_exp = amb_set.mu_hat[0]
        
        # DRO 最坏期望
        dro_exp, _, _ = amb_set.worst_case_expectation(
            g=profit,
            n_samples=5000,
            seed=42,
            maximize=False,  # 最小化利润 = 最坏情况
        )
        
        # DRO 应该更保守（更低）
        assert dro_exp < det_exp
        
        # 差异应该可测
        assert abs(det_exp - dro_exp) > 1.0
