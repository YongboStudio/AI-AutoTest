"""消息总线实现，支持Agent间异步通信"""
import uuid
import threading
import time
from abc import ABC, abstractmethod
from queue import Queue, Empty
from typing import Dict, Callable, Optional, Any
from datetime import datetime

from .models import Message, Task, TaskResult
from .logger import LoggerManager


class BaseMessageBus(ABC):
    """消息总线抽象基类"""
    
    @abstractmethod
    def publish(self, topic: str, message: Message) -> None:
        """发布消息到指定主题"""
        pass
    
    @abstractmethod
    def subscribe(self, topic: str, handler: Callable[[Message], None]) -> None:
        """订阅主题消息"""
        pass
    
    @abstractmethod
    def send_task(self, agent_id: str, task: Task) -> str:
        """发送任务到指定Agent，返回task_id"""
        pass
    
    @abstractmethod
    def get_result(self, task_id: str, timeout: int = 30) -> TaskResult:
        """获取任务结果（阻塞等待）"""
        pass
    
    @abstractmethod
    def register_agent(self, agent_id: str, agent: Any) -> None:
        """注册Agent到消息总线"""
        pass


class InMemoryMessageBus(BaseMessageBus):
    """内存消息总线实现"""
    
    def __init__(self, queue_size: int = 100):
        self.queue_size = queue_size
        self.task_queue = Queue(maxsize=queue_size)
        self.result_store: Dict[str, TaskResult] = {}
        self.result_events: Dict[str, threading.Event] = {}
        self.subscribers: Dict[str, list] = {}
        self.agents: Dict[str, Any] = {}
        self.logger = LoggerManager.get_logger("MessageBus")
        
        # 启动后台工作线程
        self.running = True
        self.worker_thread = threading.Thread(target=self._process_tasks, daemon=True)
        self.worker_thread.start()
        
        self.logger.info("InMemoryMessageBus initialized")
    
    def publish(self, topic: str, message: Message) -> None:
        """发布消息到指定主题"""
        if topic not in self.subscribers:
            self.logger.warning(f"No subscribers for topic: {topic}")
            return
        
        for handler in self.subscribers[topic]:
            try:
                handler(message)
            except Exception as e:
                self.logger.error(f"Error in message handler for topic {topic}: {e}")
    
    def subscribe(self, topic: str, handler: Callable[[Message], None]) -> None:
        """订阅主题消息"""
        if topic not in self.subscribers:
            self.subscribers[topic] = []
        self.subscribers[topic].append(handler)
        self.logger.info(f"Subscribed to topic: {topic}")
    
    def send_task(self, agent_id: str, task: Task) -> str:
        """发送任务到指定Agent，返回task_id"""
        if agent_id not in self.agents:
            raise ValueError(f"Agent not registered: {agent_id}")
        
        # 生成task_id（如果未提供）
        if not task.task_id:
            task.task_id = str(uuid.uuid4())
        
        # 创建结果等待事件
        self.result_events[task.task_id] = threading.Event()
        
        # 将任务放入队列
        task_item = (agent_id, task)
        self.task_queue.put(task_item)
        
        self.logger.info(f"Task {task.task_id} sent to agent {agent_id}")
        return task.task_id
    
    def get_result(self, task_id: str, timeout: int = 30) -> TaskResult:
        """获取任务结果（阻塞等待）"""
        if task_id not in self.result_events:
            raise ValueError(f"Task not found: {task_id}")
        
        # 等待结果
        event = self.result_events[task_id]
        if not event.wait(timeout):
            self.logger.error(f"Task {task_id} timeout after {timeout}s")
            return TaskResult(
                task_id=task_id,
                status='error',
                error_message=f"Task timeout after {timeout}s"
            )
        
        # 获取结果
        result = self.result_store.get(task_id)
        if result is None:
            self.logger.error(f"Task result not found: {task_id}")
            return TaskResult(
                task_id=task_id,
                status='error',
                error_message="Task result not found"
            )
        
        # 清理
        del self.result_events[task_id]
        del self.result_store[task_id]
        
        return result
    
    def register_agent(self, agent_id: str, agent: Any) -> None:
        """注册Agent到消息总线"""
        self.agents[agent_id] = agent
        self.logger.info(f"Agent registered: {agent_id}")
    
    def _process_tasks(self) -> None:
        """后台线程处理任务队列"""
        self.logger.info("Task processor thread started")
        
        while self.running:
            try:
                # 从队列获取任务（超时1秒）
                agent_id, task = self.task_queue.get(timeout=1)
                
                # 获取Agent
                agent = self.agents.get(agent_id)
                if agent is None:
                    self.logger.error(f"Agent not found: {agent_id}")
                    result = TaskResult(
                        task_id=task.task_id,
                        status='error',
                        error_message=f"Agent not found: {agent_id}"
                    )
                else:
                    # 执行任务
                    try:
                        self.logger.info(f"Executing task {task.task_id} on agent {agent_id}")
                        result = agent.execute_task(task)
                    except Exception as e:
                        self.logger.error(f"Error executing task {task.task_id}: {e}")
                        result = TaskResult(
                            task_id=task.task_id,
                            status='error',
                            error_message=str(e)
                        )
                
                # 存储结果并通知
                self.result_store[task.task_id] = result
                if task.task_id in self.result_events:
                    self.result_events[task.task_id].set()
                
                self.task_queue.task_done()
                
            except Empty:
                # 队列为空，继续等待
                continue
            except Exception as e:
                self.logger.error(f"Error in task processor: {e}")
        
        self.logger.info("Task processor thread stopped")
    
    def shutdown(self) -> None:
        """关闭消息总线"""
        self.logger.info("Shutting down message bus")
        self.running = False
        self.worker_thread.join(timeout=5)
