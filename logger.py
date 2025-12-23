import logging
import os
from logging.handlers import RotatingFileHandler


def setup_logging(log_dir='logs', log_level=logging.INFO):
    """
    配置日志系统
    
    Args:
        log_dir: 日志文件存储目录
        log_level: 日志级别
        
    Returns:
        配置好的logger对象
    """
    # 确保日志目录存在
    os.makedirs(log_dir, exist_ok=True)
    
    # 创建logger
    logger = logging.getLogger('news_translator')
    logger.setLevel(log_level)
    
    # 避免重复添加处理器
    if not logger.handlers:
        # 创建日志格式
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(module)s - %(message)s'
        )
        
        # 控制台处理器
        console_handler = logging.StreamHandler()
        console_handler.setLevel(log_level)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
        
        # 文件处理器（支持日志轮转）
        log_file = os.path.join(log_dir, 'news_translator.log')
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=5               # 保留5个备份文件
        )
        file_handler.setLevel(log_level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger


# 创建全局logger对象
def get_logger():
    """
    获取配置好的logger对象
    
    Returns:
        logger对象
    """
    return logging.getLogger('news_translator')


# 导出常用的日志函数
def debug(msg, *args, **kwargs):
    get_logger().debug(msg, *args, **kwargs)


def info(msg, *args, **kwargs):
    get_logger().info(msg, *args, **kwargs)


def warning(msg, *args, **kwargs):
    get_logger().warning(msg, *args, **kwargs)


def error(msg, *args, **kwargs):
    get_logger().error(msg, *args, **kwargs)


def critical(msg, *args, **kwargs):
    get_logger().critical(msg, *args, **kwargs)


# 初始化日志系统
# 注意：在主程序中调用setup_logging进行配置