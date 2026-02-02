"""
通用优化日志模块

将优化算法与日志输出解耦，支持紧凑和详细两种模式。
所有使用拉格朗日松弛/网格搜索的脚本都应使用此模块。

用法:
    from src.utils.optimization_logger import OptimizationLogger
    
    # 创建日志器
    logger = OptimizationLogger(
        log_dir="outputs/logs",
        prefix="my_script",
        compact=True,      # 紧凑模式
        console=True,      # 同时输出到控制台
    )
    
    # 月份分隔
    logger.month_start(t=1, total=12)
    
    # 网格搜索日志
    logger.grid_point(w=0.5, idx=6, total=11)
    logger.objective(w=0.5, e_profit=19.45, cvar=13.26, ...)
    logger.performance(ts_raw=3.36, c_chem=1.29, ...)
    logger.finance(revenue=35.97, cost=15.48, ...)
    logger.constraints(comp=True, salary=True, ...)
    logger.decision(p_reg=0.5, d_sea=0.0, ...)
    logger.result(is_feasible=True, is_best=True)
    
    # 月度总结
    logger.best_decision_summary(w_star=0.5, ...)
    logger.state_transition(old_cash=50, new_cash=66, ...)
    
    # 关闭
    logger.close()
"""

from typing import Optional, Dict, Any, TextIO
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass
import sys


@dataclass
class LogConfig:
    """日志配置"""
    console: bool = True           # 输出到控制台
    file: bool = True              # 输出到文件
    log_dir: str = "outputs/logs"  # 日志目录
    prefix: str = "optimization"   # 文件名前缀
    timestamp_file: bool = True    # 文件名带时间戳


class OptimizationLogger:
    """
    通用优化日志器（紧凑模式）
    
    每个信息压缩为单行，适合生产环境。
    """
    
    def __init__(
        self,
        log_dir: str = "outputs/logs",
        prefix: str = "optimization",
        console: bool = True,
        file: bool = True,
    ):
        """
        初始化日志器
        
        Args:
            log_dir: 日志输出目录
            prefix: 日志文件前缀
            console: 是否输出到控制台
            file: 是否输出到文件
        """
        self.console = console
        self.file = file
        self.file_handle: Optional[TextIO] = None
        self.log_path: Optional[Path] = None
        
        if file:
            log_path = Path(log_dir)
            log_path.mkdir(parents=True, exist_ok=True)
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            self.log_path = log_path / f"{prefix}_{timestamp}.log"
            self.file_handle = open(self.log_path, 'w', encoding='utf-8')
            self._write_file(f"# 紧凑日志 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
    
    def _timestamp(self) -> str:
        """获取时间戳"""
        return datetime.now().strftime('%H:%M:%S')
    
    def _write_file(self, msg: str):
        """写入文件"""
        if self.file_handle:
            self.file_handle.write(msg)
            self.file_handle.flush()
    
    def _write_console(self, msg: str):
        """写入控制台"""
        print(msg, end='', flush=True)
    
    def _write(self, msg: str, file_only: bool = False):
        """统一写入"""
        if self.file:
            self._write_file(msg)
        if self.console and not file_only:
            self._write_console(msg)
    
    # =========================================================================
    # 月份/阶段分隔
    # =========================================================================
    
    def month_start(self, t: int, total: int):
        """月份开始分隔符"""
        sep = "\n" * 5 + "=" * 100 + "\n"
        msg = f"{sep}  第 {t}/{total} 月\n{sep}\n"
        self._write(msg)
    
    def section(self, title: str, level: int = 1):
        """分节标题 - 紧凑模式跳过"""
        pass  # 紧凑模式不输出分节标题
    
    # =========================================================================
    # 网格搜索日志
    # =========================================================================
    
    def grid_search_header(self, w_min: float, w_max: float, step: float, n_points: int, s_min: float):
        """网格搜索头部信息"""
        msg = (
            f"[{self._timestamp()}] 【网格搜索】 "
            f"范围w∈[{w_min:.2f},{w_max:.2f}] | "
            f"步长Δw={step:.4f} | "
            f"枚举{n_points}个点 | "
            f"S_sat阈值≥{s_min:.4f}\n"
        )
        self._write(msg)
    
    def grid_point(self, w: float, idx: int, total: int):
        """网格搜索单点"""
        msg = f"\n[{self._timestamp()}] === w={w:.4f} ({idx}/{total}) ===\n"
        self._write(msg)
    
    # =========================================================================
    # 目标函数与中间量
    # =========================================================================
    
    def objective(
        self,
        w: float,
        e_profit: float,
        cvar: float,
        worst: float,
        objective: float,
    ):
        """目标函数日志"""
        msg = (
            f"[{self._timestamp()}] 【目标函数】 "
            f"w={w:.4f} | "
            f"E[Profit]=${e_profit:.2f}M | "
            f"CVaR=${cvar:.2f}M | "
            f"Worst=${worst:.2f}M | "
            f"J={objective:.4f} | "
            f"加权={w:.4f}×{e_profit:.2f} + {1-w:.4f}×Perf\n"
        )
        self._write(msg)
    
    def performance(
        self,
        ts_raw: float,
        c_chem: float,
        streak: int,
        days: int,
        wr: float,
        dro_inj: float,
        e_effect: float,
        coach: float,
        ts_adj: float,
        wins: float,
        s_sat: float,
    ):
        """绩效模型中间量"""
        msg = (
            f"[{self._timestamp()}] 【绩效模型】 "
            f"TS_raw={ts_raw:.4f} | "
            f"C_chem={c_chem:.4f} (连胜{streak:+d} 稳定{days}天 胜率{wr:.0%}) | "
            f"DRO_inj={dro_inj:.4f} | "
            f"E_effect={e_effect:.4f} (教练{coach:.2f} 胜率{wr:.0%}) | "
            f"TS_adj={ts_adj:.4f} | "
            f"Wins={wins:.2f}/82 ({wins/82*100:.1f}%) | "
            f"S_sat={s_sat:.4f}\n"
        )
        self._write(msg)
    
    def finance(
        self,
        revenue: float,
        cost: float,
        profit: float,
        e_profit: float,
        cvar: float,
    ):
        """财务模型中间量"""
        msg = (
            f"[{self._timestamp()}] 【财务模型】 "
            f"总收入=${revenue:.2f}M | "
            f"总成本=${cost:.2f}M | "
            f"月度利润=${profit:.2f}M | "
            f"期望利润=${e_profit:.2f}M | "
            f"CVaR=${cvar:.2f}M\n"
        )
        self._write(msg)
    
    def constraints(
        self,
        comp: bool,
        s_sat: float,
        s_min: float,
        salary: bool,
        total_salary: float,
        cap: float,
        roster: bool,
        roster_size: int,
        min_roster: int,
        max_roster: int,
        cash: bool,
        current_cash: float,
        min_cash: float,
        debt: bool,
        current_debt: float,
        max_debt: float,
        all_satisfied: bool,
    ):
        """约束满足情况"""
        status_symbols = {True: "✓", False: "✗"}
        msg = (
            f"[{self._timestamp()}] 【约束检查】 "
            f"竞争力{status_symbols[comp]}(S_sat={s_sat:.4f}>={s_min:.2f}) | "
            f"薪资帽{status_symbols[salary]}(${total_salary:.1f}M<=${cap:.1f}M) | "
            f"阵容{status_symbols[roster]}({roster_size}∈[{min_roster},{max_roster}]) | "
            f"现金{status_symbols[cash]}(${current_cash:.1f}M>=${min_cash:.1f}M) | "
            f"债务{status_symbols[debt]}(${current_debt:.1f}M<=${max_debt:.1f}M) | "
            f"总体状态[{status_symbols[all_satisfied]}]\n"
        )
        self._write(msg)
    
    def decision(
        self,
        p_reg: float,
        d_sea: float,
        m_prem: float,
        p_merc: float,
        n_spon: int,
        r_stream: float,
        n_ads: int,
        b_maint: float,
        y_star: float,
        r_rookie: float,
        n_st: int,
        y_ext: int,
        n_min: int,
    ):
        """决策变量（含业务含义解释）"""
        # y_star 解释：0=不引进明星，1=引进明星
        y_star_text = "引进" if y_star > 0.5 else "不引进"
        
        msg = (
            f"[{self._timestamp()}] 【决策变量】 "
            f"票务(p_reg={p_reg:.2f} d_sea={d_sea:.2f} m_prem={m_prem:.2f}) | "
            f"商品(p_merc={p_merc:.2f} n_spon={n_spon} r_stream={r_stream:.2f}) | "
            f"场馆(n_ads={n_ads} b_maint={b_maint:.2f}) | "
            f"引援(y_star={y_star:.0f}[{y_star_text}] r_rookie={r_rookie:.2f} n_st={n_st}) | "
            f"合同(y_ext={y_ext} n_min={n_min})\n"
        )
        self._write(msg)
    
    def decision_explained(
        self,
        decision: Any,
    ):
        """
        输出决策变量及其业务含义解释
        
        Args:
            decision: Decision 对象
        """
        d = decision
        
        # 提取决策值
        p_reg = d.ticketing.p_reg
        d_sea = d.ticketing.d_sea
        m_prem = d.ticketing.m_prem
        p_merc = d.merch.p_merc
        n_spon = d.merch.n_spon
        r_stream = d.merch.r_stream
        n_ads = d.venue.n_ads
        b_maint = d.venue.b_maint
        y_star = 1.0 if d.acquisition.y_star else 0.0
        r_rookie = d.acquisition.r_rookie
        n_st = d.trade.n_st
        y_ext = d.contract.y_ext
        n_min = d.contract.n_min
        
        msg = f"[{self._timestamp()}] 【决策变量详解】\n"
        
        # 票务策略解释
        if p_reg >= 1.3:
            msg += f"[{self._timestamp()}]   票务: 高价策略 p_reg={p_reg:.2f} (涨价{(p_reg-1)*100:.0f}%，市场火爆)\n"
        elif p_reg >= 1.1:
            msg += f"[{self._timestamp()}]   票务: 温和提价 p_reg={p_reg:.2f} (涨价{(p_reg-1)*100:.0f}%)\n"
        elif p_reg <= 0.9:
            msg += f"[{self._timestamp()}]   票务: 促销降价 p_reg={p_reg:.2f} (降价{(1-p_reg)*100:.0f}%)\n"
        else:
            msg += f"[{self._timestamp()}]   票务: 维持定价 p_reg={p_reg:.2f}\n"
        
        # 引援决策解释 (y_star 的业务逻辑)
        if y_star >= 0.5:
            msg += f"[{self._timestamp()}]   引援: y_star=1 → 本期引进明星球员\n"
            msg += f"[{self._timestamp()}]         (决策逻辑: 阵容需要提升或有薪资空间)\n"
        else:
            msg += f"[{self._timestamp()}]   引援: y_star=0 → 本期不引进明星\n"
            msg += f"[{self._timestamp()}]         (决策逻辑: 薪资紧张或阵容已足够竞争)\n"
        
        # 新秀投入解释
        if r_rookie >= 0.5:
            msg += f"[{self._timestamp()}]   新秀: r_rookie={r_rookie:.2f} → 加大新秀培养 ({r_rookie*100:.0f}%资源)\n"
        elif r_rookie >= 0.2:
            msg += f"[{self._timestamp()}]   新秀: r_rookie={r_rookie:.2f} → 适度投入新秀培养\n"
        else:
            msg += f"[{self._timestamp()}]   新秀: r_rookie={r_rookie:.2f} → 重点押注现役阵容\n"
        
        # 交易策略解释
        if n_st >= 2:
            msg += f"[{self._timestamp()}]   交易: n_st={n_st} → 积极交易调整阵容\n"
        elif n_st >= 1:
            msg += f"[{self._timestamp()}]   交易: n_st={n_st} → 小幅微调阵容\n"
        else:
            msg += f"[{self._timestamp()}]   交易: n_st={n_st} → 保持阵容稳定不交易\n"
        
        # 合同策略解释
        if y_ext >= 2:
            msg += f"[{self._timestamp()}]   续约: y_ext={y_ext} → 积极锁定核心球员\n"
        elif y_ext >= 1:
            msg += f"[{self._timestamp()}]   续约: y_ext={y_ext} → 选择性续约\n"
        else:
            msg += f"[{self._timestamp()}]   续约: y_ext={y_ext} → 本期无续约\n"
        
        if n_min >= 3:
            msg += f"[{self._timestamp()}]   底薪: n_min={n_min} → 大量补充轮换深度\n"
        elif n_min >= 1:
            msg += f"[{self._timestamp()}]   底薪: n_min={n_min} → 少量填充阵容\n"
        
        self._write(msg)
    
    def result(self, is_feasible: bool, is_best: bool = False):
        """结果状态"""
        if is_best and is_feasible:
            msg = f"[{self._timestamp()}] 【结果】★★★ 新最优解 ★★★\n"
        elif is_feasible:
            msg = f"[{self._timestamp()}] 【结果】可行解\n"
        else:
            msg = f"[{self._timestamp()}] 【结果】不可行\n"
        self._write(msg)
    
    # =========================================================================
    # 月度总结
    # =========================================================================
    
    def best_decision_summary(
        self,
        w_star: float,
        objective: float,
        e_profit: float,
        cvar: float,
        worst: float,
        ts_adj: float,
        wins: float,
        s_sat: float,
        decision: Dict[str, Any],
    ):
        """月度最优决策总结"""
        d = decision
        sep = "\n" + "=" * 100 + "\n"
        msg = (
            f"{sep}"
            f"[{self._timestamp()}] ✨✨✨ 本月最优决策 ✨✨✨\n"
            f"{sep}\n"
            f"[{self._timestamp()}] 【最优权重】 w* = {w_star:.4f} ({w_star*100:.1f}% 利润权重, {(1-w_star)*100:.1f}% 绩效权重)\n"
            f"[{self._timestamp()}] 【目标函数】 J* = {objective:.4f} | E[Profit]=${e_profit:.2f}M | CVaR=${cvar:.2f}M | Worst=${worst:.2f}M\n"
            f"[{self._timestamp()}] 【绩效指标】 TS_adj={ts_adj:.4f} | Wins={wins:.2f}/82 ({wins/82*100:.1f}%) | S_sat={s_sat:.4f}\n"
            f"\n"
            f"[{self._timestamp()}] 【关键决策】\n"
        )
        
        # 票务策略
        if d.get('p_reg', 1.0) >= 1.3:
            msg += f"[{self._timestamp()}]   ▸ 票务: 激进提价 {(d['p_reg']-1)*100:.0f}% (市场需求强劲)\n"
        elif d.get('p_reg', 1.0) >= 1.1:
            msg += f"[{self._timestamp()}]   ▸ 票务: 温和提价 {(d['p_reg']-1)*100:.0f}% (稳定增长)\n"
        elif d.get('p_reg', 1.0) <= 0.9:
            msg += f"[{self._timestamp()}]   ▸ 票务: 降价促销 {(1-d['p_reg'])*100:.0f}% (刺激需求)\n"
        else:
            msg += f"[{self._timestamp()}]   ▸ 票务: 维持当前价格\n"
        
        # 引援策略
        y_star = d.get('y_star', 0)
        if y_star >= 0.8:
            msg += f"[{self._timestamp()}]   ▸ 引援: 积极引进球星 (竞争力提升需求)\n"
        elif y_star >= 0.3:
            msg += f"[{self._timestamp()}]   ▸ 引援: 观望球星市场 (谨慎评估)\n"
        else:
            msg += f"[{self._timestamp()}]   ▸ 引援: 保持阵容稳定 (避免破坏化学反应)\n"
        
        msg += f"{sep}\n"
        self._write(msg)
    
    def state_transition(
        self,
        old_cash: float,
        new_cash: float,
        d_cash: float,
        old_debt: float,
        new_debt: float,
        d_debt: float,
        old_roster: int,
        new_roster: int,
        d_roster: int,
        old_salary: float,
        new_salary: float,
        d_salary: float,
        old_streak: int,
        new_streak: int,
        d_streak: int,
        old_days: int,
        new_days: int,
        d_days: int,
        old_wr: float,
        new_wr: float,
        d_wr: float,
    ):
        """状态转移日志"""
        msg = (
            f"[{self._timestamp()}] 【状态转移】 "
            f"现金${old_cash:.1f}M→${new_cash:.1f}M(Δ{d_cash:+.1f}M) | "
            f"债务${old_debt:.1f}M→${new_debt:.1f}M(Δ{d_debt:+.1f}M) | "
            f"阵容{old_roster}人→{new_roster}人(Δ{d_roster:+d}) | "
            f"薪资${old_salary:.1f}M→${new_salary:.1f}M(Δ{d_salary:+.1f}M) | "
            f"连胜{old_streak:+d}→{new_streak:+d}(Δ{d_streak:+d}) | "
            f"稳定{old_days}天→{new_days}天(Δ{d_days:+d}) | "
            f"胜率{old_wr:.1%}→{new_wr:.1%}(Δ{d_wr:+.1f}%)\n"
        )
        self._write(msg)
    
    # =========================================================================
    # 通用日志
    # =========================================================================
    
    def info(self, msg: str):
        """普通信息"""
        self._write(f"[{self._timestamp()}] {msg}\n")
    
    def warning(self, msg: str):
        """警告信息"""
        self._write(f"[{self._timestamp()}] ⚠ {msg}\n")
    
    def error(self, msg: str):
        """错误信息"""
        self._write(f"[{self._timestamp()}] ✗ 错误: {msg}\n")
    
    def summary(self, title: str, items: Dict[str, Any]):
        """输出摘要"""
        msg = f"[{self._timestamp()}] 【{title}】 " + " | ".join(f"{k}={v}" for k, v in items.items()) + "\n"
        self._write(msg)
    
    # =========================================================================
    # 生命周期
    # =========================================================================
    
    def close(self):
        """关闭日志器"""
        if self.file_handle:
            self.file_handle.close()
            self.file_handle = None
    
    def get_log_path(self) -> Optional[Path]:
        """获取日志文件路径"""
        return self.log_path
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


def create_grid_callback(
    logger: OptimizationLogger,
    config: Any,
    state: Any,
):
    """
    创建网格搜索回调函数
    
    用于在 engine.solve() 中传入 callback 参数，自动记录每个 w 值的结果。
    
    Args:
        logger: OptimizationLogger 实例
        config: UnifiedConfig 配置对象
        state: 当前状态对象
        
    Returns:
        回调函数
    """
    def callback(metrics: Dict[str, Any]):
        # 网格点
        logger.grid_point(metrics['w'], metrics['i'] + 1, metrics['n_total'])
        
        # 目标函数
        logger.objective(
            w=metrics['w'],
            e_profit=metrics['result'].expected_profit,
            cvar=metrics['result'].cvar_profit,
            worst=metrics['result'].worst_case_profit,
            objective=metrics['result'].objective_value,
        )
        
        # 绩效模型
        logger.performance(
            ts_raw=metrics['ts_raw'],
            c_chem=metrics['c_chem'],
            streak=state.chemistry.streak,
            days=state.chemistry.days_stable,
            wr=state.chemistry.win_rate_recent,
            dro_inj=metrics['dro_inj'],
            e_effect=metrics['e_effect'],
            coach=config.coach_score,
            ts_adj=metrics['ts_adj'],
            wins=metrics['wins'],
            s_sat=metrics['s_sat'],
        )
        
        # 财务模型
        logger.finance(
            revenue=metrics['revenue'],
            cost=metrics['cost'],
            profit=metrics['profit'],
            e_profit=metrics['result'].expected_profit,
            cvar=metrics['result'].cvar_profit,
        )
        
        # 约束检查
        logger.constraints(
            comp=metrics['constraint_comp'],
            s_sat=metrics['s_sat'],
            s_min=metrics['s_min'],
            salary=metrics['constraint_cap'],
            total_salary=metrics['total_salary'],
            cap=metrics['hard_cap'],
            roster=metrics['constraint_roster'],
            roster_size=metrics['roster_size'],
            min_roster=metrics['roster_min'],
            max_roster=metrics['roster_max'],
            cash=metrics['constraint_cash'],
            current_cash=metrics['current_cash'],
            min_cash=metrics['c_min'],
            debt=metrics['constraint_debt'],
            current_debt=metrics['current_debt'],
            max_debt=metrics['d_max'],
            all_satisfied=metrics['all_constraints_met'],
        )
        
        # 决策变量
        d = metrics['result'].decision
        logger.decision(
            p_reg=d.ticketing.p_reg,
            d_sea=d.ticketing.d_sea,
            m_prem=d.ticketing.m_prem,
            p_merc=d.merch.p_merc,
            n_spon=d.merch.n_spon,
            r_stream=d.merch.r_stream,
            n_ads=d.venue.n_ads,
            b_maint=d.venue.b_maint,
            y_star=1.0 if d.acquisition.y_star else 0.0,
            r_rookie=d.acquisition.r_rookie,
            n_st=d.trade.n_st,
            y_ext=d.contract.y_ext,
            n_min=d.contract.n_min,
        )
        
        # 结果状态
        logger.result(
            is_feasible=metrics['is_feasible'],
            is_best=metrics['is_new_best'],
        )
    
    return callback


def log_state_transition(
    logger: OptimizationLogger,
    old_state: Any,
    new_state: Any,
):
    """
    记录状态转移
    
    Args:
        logger: OptimizationLogger 实例
        old_state: 转移前状态
        new_state: 转移后状态
    """
    logger.state_transition(
        old_cash=old_state.finance.cash,
        new_cash=new_state.finance.cash,
        d_cash=new_state.finance.cash - old_state.finance.cash,
        old_debt=old_state.finance.debt,
        new_debt=new_state.finance.debt,
        d_debt=new_state.finance.debt - old_state.finance.debt,
        old_roster=len(old_state.roster),
        new_roster=len(new_state.roster),
        d_roster=len(new_state.roster) - len(old_state.roster),
        old_salary=old_state.total_salary,
        new_salary=new_state.total_salary,
        d_salary=new_state.total_salary - old_state.total_salary,
        old_streak=old_state.chemistry.streak,
        new_streak=new_state.chemistry.streak,
        d_streak=new_state.chemistry.streak - old_state.chemistry.streak,
        old_days=old_state.chemistry.days_stable,
        new_days=new_state.chemistry.days_stable,
        d_days=new_state.chemistry.days_stable - old_state.chemistry.days_stable,
        old_wr=old_state.chemistry.win_rate_recent,
        new_wr=new_state.chemistry.win_rate_recent,
        d_wr=(new_state.chemistry.win_rate_recent - old_state.chemistry.win_rate_recent) * 100,
    )


def log_best_decision(
    logger: OptimizationLogger,
    engine: Any,
    result: Any,
    ts_adj: float,
    wins: float,
    s_sat: float,
):
    """
    记录月度最优决策
    
    Args:
        logger: OptimizationLogger 实例
        engine: 优化引擎
        result: 求解结果
        ts_adj: 调整后实力
        wins: 预测胜场
        s_sat: 竞争力
    """
    d = result.decision
    logger.best_decision_summary(
        w_star=engine.w_star,
        objective=result.objective_value,
        e_profit=result.expected_profit,
        cvar=result.cvar_profit,
        worst=result.worst_case_profit,
        ts_adj=ts_adj,
        wins=wins,
        s_sat=s_sat,
        decision={
            'p_reg': d.ticketing.p_reg,
            'd_sea': d.ticketing.d_sea,
            'm_prem': d.ticketing.m_prem,
            'p_merc': d.merch.p_merc,
            'n_spon': d.merch.n_spon,
            'r_stream': d.merch.r_stream,
            'n_ads': d.venue.n_ads,
            'b_maint': d.venue.b_maint,
            'y_star': 1.0 if d.acquisition.y_star else 0.0,
            'r_rookie': d.acquisition.r_rookie,
            'n_st': d.trade.n_st,
            'y_ext': d.contract.y_ext,
            'n_min': d.contract.n_min,
        }
    )
