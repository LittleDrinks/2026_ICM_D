from typing import Protocol, Any

class IMediaFinance(Protocol):
    """
    媒体财务计算接口
    参考: data-model.md 第 3 节
    """
    
    def compute_streaming_revenue(self, r_stream: float, wins: float) -> float:
        """
        根据投资和表现计算流媒体收入。
        公式: Base * r^alpha * (1 + eps * wins)
        """
        ...
        
    def compute_sponsorship_revenue(self, n_spon: int, wins: float) -> float:
        """
        根据数量和表现计算赞助收入。
        公式: n * BasePerUnit * (1 + eps * wins)
        """
        ...
        
    def compute_media_cost(self, r_stream: float, n_spon: int) -> float:
        """
        计算总媒体费用。
        公式: (CostFactor * r^2) + (CostUnit * n)
        """
        ...

class IMediaDynamics(Protocol):
    """
    品牌/粉丝基础动态更新接口
    参考: data-model.md 第 4 节
    """
    
    def update_saturation_with_media(self, current_sat: float, wins: float, r_stream: float) -> float:
        """
        更新市场饱和度（粉丝基础），包括媒体提升效果。
        公式: Decay(S) + Perf(W) + Gamma * (r - 1)
        """
        ...
