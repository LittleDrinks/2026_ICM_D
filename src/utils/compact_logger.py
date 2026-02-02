"""
紧凑日志输出格式化工具

将冗长的多行日志压缩到单行输出，并支持导出到.log文件。
"""

from typing import Optional, Dict, Any
from pathlib import Path
from datetime import datetime


class CompactLogger:
    """紧凑日志记录器"""
    
    def __init__(self, log_file: Optional[str] = None):
        """
        初始化紧凑日志器
        
        Args:
            log_file: 日志文件路径（可选）
        """
        self.log_file = log_file
        self.file_handle = None
        
        if log_file:
            log_path = Path(log_file)
            log_path.parent.mkdir(parents=True, exist_ok=True)
            self.file_handle = open(log_path, 'w', encoding='utf-8')
            self._write(f"# 紧凑日志 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
    
    def __del__(self):
        """关闭文件句柄"""
        if self.file_handle:
            self.file_handle.close()
    
    def _write(self, msg: str):
        """写入日志"""
        if self.file_handle:
            self.file_handle.write(msg)
            self.file_handle.flush()
    
    def _timestamp(self) -> str:
        """获取时间戳"""
        return datetime.now().strftime('%H:%M:%S')
    
    def month_separator(self, month: int, total: int):
        """月份分隔符（大段空格）"""
        sep = "\n" * 5 + "="*100 + "\n"
        msg = f"{sep}  第 {month}/{total} 月\n{sep}\n"
        self._write(msg)
    
    def objective_compact(self, data: Dict[str, Any]):
        """目标函数 - 单行输出"""
        msg = (
            f"[{self._timestamp()}] 【目标函数】 "
            f"w={data['w']:.4f} | "
            f"E[Profit]=${data['e_profit']:.2f}M | "
            f"CVaR=${data['cvar']:.2f}M | "
            f"Worst=${data['worst']:.2f}M | "
            f"J={data['objective']:.4f} | "
            f"加权={data['w']:.4f}×{data['e_profit']:.2f} + {1-data['w']:.4f}×Perf\n"
        )
        self._write(msg)
    
    def performance_compact(self, data: Dict[str, Any]):
        """绩效模型中间量 - 单行输出"""
        msg = (
            f"[{self._timestamp()}] 【绩效模型】 "
            f"TS_raw={data['ts_raw']:.4f} | "
            f"C_chem={data['c_chem']:.4f} (连胜{data['streak']:+d} 稳定{data['days']}天 胜率{data['wr']:.0%}) | "
            f"DRO_inj={data['dro_inj']:.4f} | "
            f"E_effect={data['e_effect']:.4f} (教练{data['coach']:.2f} 胜率{data['wr']:.0%}) | "
            f"TS_adj={data['ts_adj']:.4f} | "
            f"Wins={data['wins']:.2f}/82 ({data['wins']/82*100:.1f}%) | "
            f"S_sat={data['s_sat']:.4f}\n"
        )
        self._write(msg)
    
    def finance_compact(self, data: Dict[str, Any]):
        """财务模型中间量 - 单行输出"""
        msg = (
            f"[{self._timestamp()}] 【财务模型】 "
            f"总收入=${data['revenue']:.2f}M | "
            f"总成本=${data['cost']:.2f}M | "
            f"月度利润=${data['profit']:.2f}M | "
            f"期望利润=${data['e_profit']:.2f}M | "
            f"CVaR=${data['cvar']:.2f}M\n"
        )
        self._write(msg)
    
    def constraints_compact(self, data: Dict[str, Any]):
        """约束满足情况 - 单行输出"""
        status_symbols = {True: "✓", False: "✗"}
        msg = (
            f"[{self._timestamp()}] 【约束检查】 "
            f"竞争力{status_symbols[data['comp']]}(S_sat={data['s_sat']:.4f}>={data['s_min']:.2f}) | "
            f"薪资帽{status_symbols[data['salary']]}(${data['total_salary']:.1f}M<=${data['cap']:.1f}M) | "
            f"阵容{status_symbols[data['roster']]}({data['roster_size']}∈[{data['min_roster']},{data['max_roster']}]) | "
            f"现金{status_symbols[data['cash']]}(${data['current_cash']:.1f}M>=${data['min_cash']:.1f}M) | "
            f"债务{status_symbols[data['debt']]}(${data['current_debt']:.1f}M<=${data['max_debt']:.1f}M)"
        )
        if data['all_satisfied']:
            msg += " | 总体状态[✓]\n"
        else:
            msg += " | 总体状态[✗]\n"
        self._write(msg)
    
    def decision_compact(self, data: Dict[str, Any]):
        """决策变量 - 单行输出"""
        msg = (
            f"[{self._timestamp()}] 【决策变量】 "
            f"票务(p_reg={data['p_reg']:.2f} d_sea={data['d_sea']:.2f} m_prem={data['m_prem']:.2f}) | "
            f"商品(p_merc={data['p_merc']:.2f} n_spon={data['n_spon']} r_stream={data['r_stream']:.2f}) | "
            f"场馆(n_ads={data['n_ads']} b_maint={data['b_maint']:.2f}) | "
            f"引援(y_star={data['y_star']:.0f} r_rookie={data['r_rookie']:.2f} n_st={data['n_st']}) | "
            f"合同(y_ext={data['y_ext']} n_min={data['n_min']})\n"
        )
        self._write(msg)
    
    def grid_search_header(self, data: Dict[str, Any]):
        """网格搜索头部信息 - 紧凑版"""
        msg = (
            f"[{self._timestamp()}] 【网格搜索】 "
            f"范围w∈[{data['w_min']:.2f},{data['w_max']:.2f}] | "
            f"步长Δw={data['step']:.4f} | "
            f"枚举{data['n_points']}个点 | "
            f"S_sat阈值≥{data['s_min']:.4f}\n"
        )
        self._write(msg)
    
    def grid_point(self, w: float, idx: int, total: int):
        """网格搜索点 - 简化输出"""
        msg = f"\n[{self._timestamp()}] === w={w:.4f} ({idx}/{total}) ===\n"
        self._write(msg)
    
    def result_status(self, is_best: bool, is_feasible: bool):
        """结果状态"""
        if is_best and is_feasible:
            msg = f"[{self._timestamp()}] 【结果】★★★ 新最优解 ★★★\n"
        elif is_feasible:
            msg = f"[{self._timestamp()}] 【结果】可行解\n"
        else:
            msg = f"[{self._timestamp()}] 【结果】不可行\n"
        self._write(msg)
    
    def best_w_summary(self, data: Dict[str, Any]):
        """月度最优 w* 及决策总结 - 突出显示"""
        sep = "\n" + "="*100 + "\n"
        msg = (
            f"{sep}"
            f"[{self._timestamp()}] ✨✨✨ 本月最优决策 ✨✨✨\n"
            f"{sep}\n"
            f"[{self._timestamp()}] 【最优权重】 w* = {data['w_star']:.4f} ({data['w_star']*100:.1f}% 利润权重, {(1-data['w_star'])*100:.1f}% 绩效权重)\n"
            f"[{self._timestamp()}] 【目标函数】 J* = {data['objective']:.4f} | E[Profit]=${data['e_profit']:.2f}M | CVaR=${data['cvar']:.2f}M | Worst=${data['worst']:.2f}M\n"
            f"[{self._timestamp()}] 【绩效指标】 TS_adj={data['ts_adj']:.4f} | Wins={data['wins']:.2f}/82 ({data['wins']/82*100:.1f}%) | S_sat={data['s_sat']:.4f}\n"
            f"\n"
            f"[{self._timestamp()}] 【关键决策】\n"
        )
        
        # 票务策略
        d = data['decision']
        if d['p_reg'] >= 1.3:
            msg += f"[{self._timestamp()}]   ▸ 票务: 激进提价 {(d['p_reg']-1)*100:.0f}% (市场需求强劲)\n"
        elif d['p_reg'] >= 1.1:
            msg += f"[{self._timestamp()}]   ▸ 票务: 温和提价 {(d['p_reg']-1)*100:.0f}% (稳定增长)\n"
        elif d['p_reg'] <= 0.9:
            msg += f"[{self._timestamp()}]   ▸ 票务: 降价促销 {(1-d['p_reg'])*100:.0f}% (刺激需求)\n"
        else:
            msg += f"[{self._timestamp()}]   ▸ 票务: 维持当前价格\n"
        
        # 引援策略
        if d['y_star'] >= 0.8:
            msg += f"[{self._timestamp()}]   ▸ 引援: 积极引进球星 (竞争力提升需求)\n"
        elif d['y_star'] >= 0.3:
            msg += f"[{self._timestamp()}]   ▸ 引援: 观望球星市场 (谨慎评估)\n"
        else:
            msg += f"[{self._timestamp()}]   ▸ 引援: 保持阵容稳定 (避免破坏化学反应)\n"
        
        # 交易策略
        if d['n_st'] >= 2:
            msg += f"[{self._timestamp()}]   ▸ 交易: 进行 {d['n_st']} 笔交易 (优化阵容结构)\n"
        elif d['n_st'] >= 1:
            msg += f"[{self._timestamp()}]   ▸ 交易: 小幅调整阵容 ({d['n_st']} 笔交易)\n"
        
        # 合同策略
        if d['y_ext'] >= 1:
            msg += f"[{self._timestamp()}]   ▸ 合同: 续约 {d['y_ext']} 名核心球员\n"
        if d['n_min'] >= 3:
            msg += f"[{self._timestamp()}]   ▸ 合同: 签约 {d['n_min']} 名底薪球员 (填充深度)\n"
        
        # 商业策略
        if d['n_spon'] >= 10:
            msg += f"[{self._timestamp()}]   ▸ 商业: 新增 {d['n_spon']} 个赞助商 (扩大收入)\n"
        
        msg += f"{sep}\n"
        self._write(msg)
    
    def state_transition(self, data: Dict[str, Any]):
        """状态转移 - 单行输出"""
        msg = (
            f"[{self._timestamp()}] 【状态转移】 "
            f"现金${data['old_cash']:.1f}M→${data['new_cash']:.1f}M(Δ{data['d_cash']:+.1f}M) | "
            f"债务${data['old_debt']:.1f}M→${data['new_debt']:.1f}M(Δ{data['d_debt']:+.1f}M) | "
            f"阵容{data['old_roster']}人→{data['new_roster']}人(Δ{data['d_roster']:+d}) | "
            f"薪资${data['old_salary']:.1f}M→${data['new_salary']:.1f}M(Δ{data['d_salary']:+.1f}M) | "
            f"连胜{data['old_streak']:+d}→{data['new_streak']:+d}(Δ{data['d_streak']:+d}) | "
            f"稳定{data['old_days']}天→{data['new_days']}天(Δ{data['d_days']:+d}) | "
            f"胜率{data['old_wr']:.1%}→{data['new_wr']:.1%}(Δ{data['d_wr']:+.1f}%)\n"
        )
        self._write(msg)
    
    def info(self, msg: str):
        """普通信息"""
        self._write(f"[{self._timestamp()}] {msg}\n")
    
    def close(self):
        """关闭日志文件"""
        if self.file_handle:
            self.file_handle.close()
            self.file_handle = None


def test_compact_logger():
    """测试紧凑日志器"""
    logger = CompactLogger("outputs/logs/compact_test.log")
    
    logger.month_separator(1, 12)
    
    logger.grid_search_header({
        'w_min': 0.0,
        'w_max': 1.0,
        'step': 0.1,
        'n_points': 11,
        's_min': 0.48,
    })
    
    logger.grid_point(0.0, 1, 11)
    
    logger.objective_compact({
        'w': 0.0,
        'e_profit': -4.5971,
        'cvar': -9.9962,
        'worst': -9.9962,
        'objective': 99.2775,
    })
    
    logger.performance_compact({
        'ts_raw': 471.4167,
        'c_chem': 1.2865,
        'streak': 3,
        'days': 90,
        'wr': 0.6,
        'dro_inj': 0.9736,
        'e_effect': 0.8303,
        'coach': 1.0,
        'ts_adj': 490.2526,
        'wins': 67.56,
        's_sat': 0.9817,
    })
    
    logger.finance_compact({
        'revenue': 30.2650,
        'cost': 35.3503,
        'profit': -5.0852,
        'e_profit': -4.5971,
        'cvar': -9.9962,
    })
    
    logger.constraints_compact({
        'comp': True,
        's_sat': 0.9817,
        's_min': 0.48,
        'salary': True,
        'total_salary': 230.07,
        'cap': 250.0,
        'roster': True,
        'roster_size': 17,
        'min_roster': 13,
        'max_roster': 18,
        'cash': True,
        'current_cash': 50.0,
        'min_cash': 10.0,
        'debt': True,
        'current_debt': 0.0,
        'max_debt': 500.0,
        'all_satisfied': True,
    })
    
    logger.decision_compact({
        'p_reg': 1.0,
        'd_sea': 0.1,
        'm_prem': 1.0,
        'p_merc': 1.0,
        'n_spon': 5,
        'r_stream': 1.0,
        'n_ads': 3,
        'b_maint': 1.0,
        'y_star': 0,
        'r_rookie': 0.5,
        'n_st': 0,
        'y_ext': 0,
        'n_min': 2,
    })
    
    logger.result_status(is_best=True, is_feasible=True)
    
    logger.state_transition({
        'old_cash': 50.0,
        'new_cash': 45.0,
        'd_cash': -5.0,
        'old_debt': 0.0,
        'new_debt': 0.0,
        'd_debt': 0.0,
        'old_roster': 17,
        'new_roster': 17,
        'd_roster': 0,
        'old_salary': 230.07,
        'new_salary': 230.07,
        'd_salary': 0.0,
        'old_streak': 3,
        'new_streak': 4,
        'd_streak': 1,
        'old_days': 90,
        'new_days': 120,
        'd_days': 30,
        'old_wr': 0.6,
        'new_wr': 0.65,
        'd_wr': 5.0,
    })
    
    logger.close()
    print("测试完成，查看 outputs/logs/compact_test.log")


if __name__ == "__main__":
    test_compact_logger()
