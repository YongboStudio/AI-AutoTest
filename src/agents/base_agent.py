"""Base Agent抽象类"""
from abc import ABC, abstractmethod
from typing import Optional
import logging

from ..core.models import Task, TaskResult
from ..core.logger import LoggerManager


class BaseAgent(ABC):
    """Agent抽象基类"""
    
    def __init__(self, agent_id: str, log_file: Optional[str] = None):
        self.agent_id = agent_id
        self.logger = self._setup_logger(log_file)
        self.logger.info(f"Agent {agent_id} initialized")
    
    def _setup_logger(self, log_file: Optional[str]) -> logging.Logger:
        """设置logger"""
        if log_file:
            return LoggerManager.setup_agent_logger(self.agent_id, log_file)
        else:
            return LoggerManager.get_logger(self.agent_id)
    
    @abstractmethod
    def execute_task(self, task: Task) -> TaskResult:
        """执行任务（子类必须实现）"""
        pass
    
    def _log_error(self, error: Exception, context: str = "") -> None:
        """统一处理异常日志记录"""
        error_msg = f"Error in {self.agent_id}"
        if context:
            error_msg += f" ({context})"
        error_msg += f": {str(error)}"
        self.logger.error(error_msg, exc_info=True)
    
    def _execute_with_error_handling(self, task: Task) -> TaskResult:
        """带错误处理的任务执行包装"""
        try:
            self.logger.info(f"Executing task {task.task_id} of type {task.task_type}")
            result = self.execute_task(task)
            self.logger.info(f"Task {task.task_id} completed with status: {result.status}")
            return result
        except Exception as e:
            self._log_error(e, f"task {task.task_id}")
            return TaskResult(
                task_id=task.task_id,
                status='error',
                error_message=str(e)
            )
