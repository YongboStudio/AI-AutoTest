"""性能优化模块，提供缓存、并行执行等功能"""
import time
import hashlib
import pickle
from typing import Any, Callable, Optional, Dict, List
from functools import wraps
from concurrent.futures import ThreadPoolExecutor, Future, as_completed
from threading import Lock
from datetime import datetime, timedelta

from .logger import LoggerManager


class CacheEntry:
    """缓存条目"""
    
    def __init__(self, value: Any, ttl: Optional[int] = None):
        self.value = value
        self.created_at = datetime.now()
        self.ttl = ttl  # 秒
        self.access_count = 0
        self.last_accessed = datetime.now()
    
    def is_expired(self) -> bool:
        """检查是否过期"""
        if self.ttl is None:
            return False
        return datetime.now() > self.created_at + timedelta(seconds=self.ttl)
    
    def access(self) -> Any:
        """访问缓存值"""
        self.access_count += 1
        self.last_accessed = datetime.now()
        return self.value


class SmartCache:
    """智能缓存，支持TTL、LRU、访问统计"""
    
    def __init__(self, max_size: int = 1000, default_ttl: Optional[int] = None):
        self.max_size = max_size
        self.default_ttl = default_ttl
        self.cache: Dict[str, CacheEntry] = {}
        self.lock = Lock()
        self.logger = LoggerManager.get_logger("SmartCache")
        
        # 统计信息
        self.hits = 0
        self.misses = 0
    
    def _generate_key(self, func_name: str, args: tuple, kwargs: dict) -> str:
        """生成缓存键"""
        # 使用函数名和参数生成唯一键
        key_data = f"{func_name}:{args}:{sorted(kwargs.items())}"
        return hashlib.md5(key_data.encode()).hexdigest()
    
    def get(self, key: str) -> Optional[Any]:
        """获取缓存值"""
        with self.lock:
            entry = self.cache.get(key)
            
            if entry is None:
                self.misses += 1
                return None
            
            # 检查是否过期
            if entry.is_expired():
                del self.cache[key]
                self.misses += 1
                return None
            
            self.hits += 1
            return entry.access()
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """设置缓存值"""
        with self.lock:
            # 如果缓存已满，移除最少访问的条目
            if len(self.cache) >= self.max_size:
                self._evict_lru()
            
            ttl = ttl if ttl is not None else self.default_ttl
            self.cache[key] = CacheEntry(value, ttl)
    
    def _evict_lru(self) -> None:
        """移除最少最近使用的条目"""
        if not self.cache:
            return
        
        # 找到最少访问的条目
        lru_key = min(
            self.cache.keys(),
            key=lambda k: (self.cache[k].access_count, self.cache[k].last_accessed)
        )
        del self.cache[lru_key]
        self.logger.debug(f"Evicted LRU entry: {lru_key}")
    
    def clear(self) -> None:
        """清空缓存"""
        with self.lock:
            self.cache.clear()
            self.hits = 0
            self.misses = 0
            self.logger.info("Cache cleared")
    
    def get_stats(self) -> Dict[str, Any]:
        """获取缓存统计信息"""
        with self.lock:
            total_requests = self.hits + self.misses
            hit_rate = self.hits / total_requests if total_requests > 0 else 0
            
            return {
                'size': len(self.cache),
                'max_size': self.max_size,
                'hits': self.hits,
                'misses': self.misses,
                'hit_rate': hit_rate,
                'total_requests': total_requests
            }


def smart_cache(ttl: Optional[int] = None, cache_instance: Optional[SmartCache] = None):
    """智能缓存装饰器
    
    Args:
        ttl: 缓存过期时间（秒）
        cache_instance: 使用的缓存实例，如果为None则创建新实例
    """
    # 如果没有提供缓存实例，创建一个全局实例
    if cache_instance is None:
        cache_instance = SmartCache()
    
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            # 生成缓存键
            key = cache_instance._generate_key(func.__name__, args, kwargs)
            
            # 尝试从缓存获取
            cached_value = cache_instance.get(key)
            if cached_value is not None:
                return cached_value
            
            # 执行函数
            result = func(*args, **kwargs)
            
            # 存入缓存
            cache_instance.set(key, result, ttl)
            
            return result
        
        # 添加缓存控制方法
        wrapper.cache_clear = cache_instance.clear
        wrapper.cache_stats = cache_instance.get_stats
        
        return wrapper
    
    return decorator


class ParallelExecutor:
    """并行执行器，支持多个测试案例同时处理"""
    
    def __init__(self, max_workers: int = 4):
        self.max_workers = max_workers
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
        self.logger = LoggerManager.get_logger("ParallelExecutor")
        self.logger.info(f"ParallelExecutor initialized with {max_workers} workers")
    
    def execute_parallel(self, func: Callable, tasks: List[Any]) -> List[Any]:
        """并行执行多个任务
        
        Args:
            func: 要执行的函数
            tasks: 任务列表（每个任务是func的参数）
            
        Returns:
            结果列表
        """
        if not tasks:
            return []
        
        self.logger.info(f"Executing {len(tasks)} tasks in parallel")
        start_time = time.time()
        
        # 提交所有任务
        futures: Dict[Future, int] = {}
        for i, task in enumerate(tasks):
            future = self.executor.submit(func, task)
            futures[future] = i
        
        # 收集结果
        results = [None] * len(tasks)
        completed = 0
        
        for future in as_completed(futures):
            task_index = futures[future]
            try:
                result = future.result()
                results[task_index] = result
                completed += 1
                self.logger.debug(f"Task {task_index + 1}/{len(tasks)} completed")
            except Exception as e:
                self.logger.error(f"Task {task_index} failed: {e}")
                results[task_index] = {'error': str(e)}
        
        elapsed = time.time() - start_time
        self.logger.info(f"Completed {completed}/{len(tasks)} tasks in {elapsed:.2f}s")
        
        return results
    
    def shutdown(self, wait: bool = True) -> None:
        """关闭执行器"""
        self.executor.shutdown(wait=wait)
        self.logger.info("ParallelExecutor shutdown")


class AIResponseCache:
    """AI响应缓存，避免重复调用相同的AI请求"""
    
    def __init__(self, max_size: int = 100, ttl: int = 3600):
        self.cache = SmartCache(max_size=max_size, default_ttl=ttl)
        self.logger = LoggerManager.get_logger("AIResponseCache")
    
    def _generate_request_key(self, messages: List[Dict], temperature: float, 
                             max_tokens: int) -> str:
        """生成请求键"""
        # 将消息内容序列化
        messages_str = str(messages)
        key_data = f"{messages_str}:{temperature}:{max_tokens}"
        return hashlib.md5(key_data.encode()).hexdigest()
    
    def get(self, messages: List[Dict], temperature: float, max_tokens: int) -> Optional[str]:
        """获取缓存的响应"""
        key = self._generate_request_key(messages, temperature, max_tokens)
        result = self.cache.get(key)
        
        if result:
            self.logger.debug("AI response cache hit")
        else:
            self.logger.debug("AI response cache miss")
        
        return result
    
    def set(self, messages: List[Dict], temperature: float, max_tokens: int, 
            response: str) -> None:
        """缓存响应"""
        key = self._generate_request_key(messages, temperature, max_tokens)
        self.cache.set(key, response)
        self.logger.debug("AI response cached")
    
    def clear(self) -> None:
        """清空缓存"""
        self.cache.clear()
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        return self.cache.get_stats()


class BatchRequestQueue:
    """批量请求队列，用于批量处理AI请求"""
    
    def __init__(self, batch_size: int = 5, max_wait_time: float = 1.0):
        self.batch_size = batch_size
        self.max_wait_time = max_wait_time
        self.queue: List[Dict[str, Any]] = []
        self.lock = Lock()
        self.logger = LoggerManager.get_logger("BatchRequestQueue")
    
    def add_request(self, request_id: str, messages: List[Dict], 
                   temperature: float, max_tokens: int) -> None:
        """添加请求到队列"""
        with self.lock:
            self.queue.append({
                'request_id': request_id,
                'messages': messages,
                'temperature': temperature,
                'max_tokens': max_tokens,
                'timestamp': time.time()
            })
    
    def get_batch(self) -> List[Dict[str, Any]]:
        """获取一批请求"""
        with self.lock:
            if not self.queue:
                return []
            
            # 检查是否达到批量大小或等待时间
            should_process = (
                len(self.queue) >= self.batch_size or
                (self.queue and time.time() - self.queue[0]['timestamp'] >= self.max_wait_time)
            )
            
            if should_process:
                batch = self.queue[:self.batch_size]
                self.queue = self.queue[self.batch_size:]
                self.logger.debug(f"Processing batch of {len(batch)} requests")
                return batch
            
            return []
    
    def clear(self) -> None:
        """清空队列"""
        with self.lock:
            self.queue.clear()


class PerformanceMonitor:
    """性能监控器，记录和分析性能指标"""
    
    def __init__(self):
        self.metrics: Dict[str, List[float]] = {}
        self.lock = Lock()
        self.logger = LoggerManager.get_logger("PerformanceMonitor")
    
    def record(self, metric_name: str, value: float) -> None:
        """记录性能指标"""
        with self.lock:
            if metric_name not in self.metrics:
                self.metrics[metric_name] = []
            self.metrics[metric_name].append(value)
    
    def get_stats(self, metric_name: str) -> Optional[Dict[str, float]]:
        """获取指标统计信息"""
        with self.lock:
            values = self.metrics.get(metric_name)
            
            if not values:
                return None
            
            return {
                'count': len(values),
                'min': min(values),
                'max': max(values),
                'avg': sum(values) / len(values),
                'total': sum(values)
            }
    
    def get_all_stats(self) -> Dict[str, Dict[str, float]]:
        """获取所有指标统计"""
        with self.lock:
            return {
                name: self.get_stats(name)
                for name in self.metrics.keys()
            }
    
    def clear(self) -> None:
        """清空所有指标"""
        with self.lock:
            self.metrics.clear()


def timed(monitor: Optional[PerformanceMonitor] = None, metric_name: Optional[str] = None):
    """计时装饰器，记录函数执行时间
    
    Args:
        monitor: 性能监控器实例
        metric_name: 指标名称，如果为None则使用函数名
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            result = func(*args, **kwargs)
            elapsed = time.time() - start_time
            
            # 记录到监控器
            if monitor:
                name = metric_name or func.__name__
                monitor.record(name, elapsed)
            
            return result
        
        return wrapper
    
    return decorator
