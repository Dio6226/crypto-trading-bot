"""
日志系统配置
"""

import logging
import colorlog
from logging.handlers import RotatingFileHandler
import os


def setup_logger(log_file: str = "./logs/trading.log", level: str = "INFO"):
    """
    配置日志系统
    
    Args:
        log_file: 日志文件路径
        level: 日志级别
    """
    # 创建logs目录
    os.makedirs(os.path.dirname(log_file), exist_ok=True)
    
    # 日志级别
    log_level = getattr(logging, level.upper(), logging.INFO)
    
    # 创建logger
    logger = logging.getLogger()
    logger.setLevel(log_level)
    
    # 清除现有handlers
    logger.handlers.clear()
    
    # 控制台handler（彩色）
    console_handler = colorlog.StreamHandler()
    console_handler.setLevel(log_level)
    
    console_format = colorlog.ColoredFormatter(
        '%(log_color)s%(asctime)s | %(levelname)-8s | %(message)s',
        datefmt='%H:%M:%S',
        log_colors={
            'DEBUG': 'cyan',
            'INFO': 'green',
            'WARNING': 'yellow',
            'ERROR': 'red',
            'CRITICAL': 'red,bg_white',
        }
    )
    console_handler.setFormatter(console_format)
    logger.addHandler(console_handler)
    
    # 文件handler
    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=10*1024*1024,  # 10MB
        backupCount=5,
        encoding='utf-8'
    )
    file_handler.setLevel(log_level)
    
    file_format = logging.Formatter(
        '%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler.setFormatter(file_format)
    logger.addHandler(file_handler)
    
    return logger
