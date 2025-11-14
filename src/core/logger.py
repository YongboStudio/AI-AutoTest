"""结构化日志系统，支持多个日志文件和日志级别配置"""

import logging
import os
from datetime import datetime
from typing import Optional
from logging.handlers import TimedRotatingFileHandler


class LoggerManager:
    """日志管理器"""

    _loggers = {}

    @classmethod
    def get_logger(
        cls, name: str, log_file: Optional[str] = None, level: str = "INFO"
    ) -> logging.Logger:
        """获取或创建logger"""
        if name in cls._loggers:
            return cls._loggers[name]

        logger = logging.getLogger(name)
        logger.setLevel(getattr(logging, level.upper()))
        logger.propagate = False

        # 创建格式化器
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

        # 控制台处理器
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

        # 文件处理器
        if log_file:
            # 确保日志目录存在
            log_dir = os.path.dirname(log_file)
            if log_dir and not os.path.exists(log_dir):
                os.makedirs(log_dir, exist_ok=True)

            file_handler = TimedRotatingFileHandler(
                log_file, when="midnight", interval=1, backupCount=30, encoding="utf-8"
            )
            file_handler.setLevel(getattr(logging, level.upper()))
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)

        cls._loggers[name] = logger
        return logger

    @classmethod
    def setup_agent_logger(
        cls, agent_id: str, log_file: str, level: str = "INFO"
    ) -> logging.Logger:
        """为Agent设置专用logger"""
        return cls.get_logger(agent_id, log_file, level)
