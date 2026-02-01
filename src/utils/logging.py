"""
日志配置

支持中文日志输出。
"""

import logging
import sys
from typing import Optional
from pathlib import Path
from datetime import datetime


# 中文日志格式
CHINESE_FORMAT = "[%(asctime)s] %(levelname)s - %(name)s: %(message)s"
CHINESE_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


class ChineseFormatter(logging.Formatter):
    """支持中文的日志格式化器"""
    
    LEVEL_NAMES = {
        'DEBUG': '调试',
        'INFO': '信息',
        'WARNING': '警告',
        'ERROR': '错误',
        'CRITICAL': '严重',
    }
    
    def format(self, record):
        # 替换级别名称为中文
        record.levelname = self.LEVEL_NAMES.get(
            record.levelname, record.levelname
        )
        return super().format(record)


def setup_logging(
    level: int = logging.INFO,
    log_file: Optional[str] = None,
    chinese: bool = True,
) -> logging.Logger:
    """
    配置日志
    
    Args:
        level: 日志级别
        log_file: 日志文件路径
        chinese: 使用中文格式
        
    Returns:
        Logger: 根日志器
    """
    # 创建根日志器
    logger = logging.getLogger("nyk_adms")
    logger.setLevel(level)
    
    # 清除现有处理器
    logger.handlers.clear()
    
    # 选择格式化器
    if chinese:
        formatter = ChineseFormatter(
            CHINESE_FORMAT,
            datefmt=CHINESE_DATE_FORMAT
        )
    else:
        formatter = logging.Formatter(
            "[%(asctime)s] %(levelname)s - %(name)s: %(message)s"
        )
    
    # 控制台处理器
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # 文件处理器
    if log_file:
        Path(log_file).parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(
            log_file, encoding='utf-8'
        )
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger


def get_logger(name: str = "nyk_adms") -> logging.Logger:
    """
    获取日志器
    
    Args:
        name: 日志器名称
        
    Returns:
        Logger: 日志器
    """
    return logging.getLogger(name)


def log_optimization_start(
    logger: logging.Logger,
    t: int,
    state_summary: str,
) -> None:
    """
    记录优化开始
    
    Args:
        logger: 日志器
        t: 时间步
        state_summary: 状态摘要
    """
    logger.info(f"========== 第 {t} 期优化开始 ==========")
    logger.debug(f"状态: {state_summary}")


def log_optimization_result(
    logger: logging.Logger,
    t: int,
    objective: float,
    solve_time: float,
    status: str,
) -> None:
    """
    记录优化结果
    
    Args:
        logger: 日志器
        t: 时间步
        objective: 目标值
        solve_time: 求解时间
        status: 状态
    """
    logger.info(
        f"第 {t} 期完成: 目标={objective:.2f}, "
        f"耗时={solve_time:.3f}s, 状态={status}"
    )


def log_grid_search_progress(
    logger: logging.Logger,
    w: float,
    objective: float,
    best_w: float,
    best_obj: float,
) -> None:
    """
    记录网格搜索进度
    
    Args:
        logger: 日志器
        w: 当前 w 值
        objective: 目标值
        best_w: 最优 w 值
        best_obj: 最优目标值
    """
    logger.debug(
        f"网格搜索: w={w:.2f}, J={objective:.2f} "
        f"(当前最优: w*={best_w:.2f}, J*={best_obj:.2f})"
    )
