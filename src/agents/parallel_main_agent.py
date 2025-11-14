"""并行主控Agent，支持多个测试案例同时处理"""
from typing import List, Dict, Any
from concurrent.futures import ThreadPoolExecutor, as_completed

from .main_agent import MainAgent
from ..core.models import ExecutionResult
from ..core.config import SystemConfig
from ..core.ai_client import AIModelClient
from ..core.resource_manager import ResourceManager
from ..core.message_bus import BaseMessageBus
from ..core.performance import ParallelExecutor, PerformanceMonitor
from ..core.logger import LoggerManager


class ParallelMainAgent(MainAgent):
    """并行主控Agent，支持批量处理测试案例"""
    
    def __init__(self, config: SystemConfig, 
                 ai_client: AIModelClient,
                 resource_manager: ResourceManager,
                 message_bus: BaseMessageBus,
                 max_workers: int = 4):
        super().__init__(config, ai_client, resource_manager, message_bus)
        
        self.max_workers = max_workers
        self.parallel_executor = ParallelExecutor(max_workers=max_workers)
        self.performance_monitor = PerformanceMonitor()
        
        self.logger = LoggerManager.get_logger("ParallelMainAgent")
        self.logger.info(f"ParallelMainAgent initialized with {max_workers} workers")
    
    def process_multiple_test_cases(self, test_cases: List[str]) -> List[ExecutionResult]:
        """并行处理多个测试案例
        
        Args:
            test_cases: 测试案例列表
            
        Returns:
            执行结果列表
        """
        if not test_cases:
            self.logger.warning("No test cases provided")
            return []
        
        self.logger.info(f"Processing {len(test_cases)} test cases in parallel")
        
        # 使用并行执行器处理
        results = self.parallel_executor.execute_parallel(
            self.process_manual_test_case,
            test_cases
        )
        
        # 统计结果
        passed = sum(1 for r in results if isinstance(r, ExecutionResult) and r.status == 'PASS')
        failed = sum(1 for r in results if isinstance(r, ExecutionResult) and r.status == 'FAIL')
        errors = sum(1 for r in results if isinstance(r, dict) and 'error' in r)
        
        self.logger.info(f"Batch processing completed: {passed} passed, {failed} failed, {errors} errors")
        
        # 记录性能指标
        self.performance_monitor.record('batch_size', len(test_cases))
        self.performance_monitor.record('batch_passed', passed)
        self.performance_monitor.record('batch_failed', failed)
        
        return results
    
    def process_test_cases_with_priority(self, test_cases: List[Dict[str, Any]]) -> List[ExecutionResult]:
        """按优先级处理测试案例
        
        Args:
            test_cases: 测试案例列表，每个元素包含 {'test_case': str, 'priority': int}
            
        Returns:
            执行结果列表
        """
        if not test_cases:
            return []
        
        # 按优先级排序（优先级高的先执行）
        sorted_cases = sorted(test_cases, key=lambda x: x.get('priority', 0), reverse=True)
        
        self.logger.info(f"Processing {len(sorted_cases)} test cases with priority")
        
        results = []
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures = {}
            
            for i, case_info in enumerate(sorted_cases):
                test_case = case_info.get('test_case', '')
                priority = case_info.get('priority', 0)
                
                future = executor.submit(self.process_manual_test_case, test_case)
                futures[future] = {'index': i, 'priority': priority, 'test_case': test_case}
            
            # 收集结果
            for future in as_completed(futures):
                case_info = futures[future]
                try:
                    result = future.result()
                    results.append({
                        'index': case_info['index'],
                        'priority': case_info['priority'],
                        'result': result
                    })
                    self.logger.info(f"Completed test case {case_info['index'] + 1} (priority: {case_info['priority']})")
                except Exception as e:
                    self.logger.error(f"Test case {case_info['index']} failed: {e}")
                    results.append({
                        'index': case_info['index'],
                        'priority': case_info['priority'],
                        'error': str(e)
                    })
        
        # 按原始索引排序
        results.sort(key=lambda x: x['index'])
        
        return [r.get('result') or r.get('error') for r in results]
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """获取性能统计信息"""
        return self.performance_monitor.get_all_stats()
    
    def shutdown(self) -> None:
        """关闭并行执行器"""
        self.parallel_executor.shutdown()
        self.logger.info("ParallelMainAgent shutdown")
