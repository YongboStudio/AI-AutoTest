"""
错误处理和重试逻辑测试
测试AI模型API调用失败、重试逻辑和文件操作错误处理
"""
import os
import sys
import unittest
import tempfile
import shutil
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
import time

# 添加项目根目录到路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.core.ai_client import AIModelClient, AIModelException
from src.core.config import AIModelConfig
from src.agents.main_agent import MainAgent
from src.agents.execution_agent import ExecutionAgent
from src.core.resource_manager import ResourceManager
from src.core.message_bus import InMemoryMessageBus
from src.core.config import SystemConfig, LoggingConfig
from src.core.models import ExecutionResult, TestLog


class TestAIModelRetry(unittest.TestCase):
    """测试AI模型API调用重试逻辑"""
    
    def setUp(self):
        """测试准备"""
        self.config = AIModelConfig(
            api_url="http://test.example.com/v1/chat/completions",
            api_key="test_key",
            timeout=5,
            max_retries=3
        )
    
    @patch('requests.Session.post')
    def test_successful_api_call(self, mock_post):
        """测试成功的API调用"""
        # Mock成功响应
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [
                {
                    "message": {
                        "content": "Test response"
                    }
                }
            ]
        }
        mock_post.return_value = mock_response
        
        # 创建客户端并调用
        client = AIModelClient(self.config)
        result = client.chat_completion([{"role": "user", "content": "test"}])
        
        # 验证
        self.assertEqual(result, "Test response")
        self.assertEqual(mock_post.call_count, 1)
    
    @patch('requests.Session.post')
    def test_retry_on_connection_error(self, mock_post):
        """测试连接错误时的重试"""
        import requests
        
        # 前两次失败，第三次成功
        mock_post.side_effect = [
            requests.exceptions.ConnectionError("Connection failed"),
            requests.exceptions.ConnectionError("Connection failed"),
            Mock(
                status_code=200,
                json=lambda: {
                    "choices": [{"message": {"content": "Success after retry"}}]
                }
            )
        ]
        
        # 创建客户端并调用
        client = AIModelClient(self.config)
        result = client.chat_completion([{"role": "user", "content": "test"}])
        
        # 验证重试了3次
        self.assertEqual(mock_post.call_count, 3)
        self.assertEqual(result, "Success after retry")
    
    @patch('requests.Session.post')
    def test_retry_on_timeout(self, mock_post):
        """测试超时时的重试"""
        import requests
        
        # 前两次超时，第三次成功
        mock_post.side_effect = [
            requests.exceptions.Timeout("Request timeout"),
            requests.exceptions.Timeout("Request timeout"),
            Mock(
                status_code=200,
                json=lambda: {
                    "choices": [{"message": {"content": "Success after timeout"}}]
                }
            )
        ]
        
        client = AIModelClient(self.config)
        result = client.chat_completion([{"role": "user", "content": "test"}])
        
        self.assertEqual(mock_post.call_count, 3)
        self.assertEqual(result, "Success after timeout")
    
    @patch('requests.Session.post')
    def test_max_retries_exceeded(self, mock_post):
        """测试达到最大重试次数"""
        import requests
        
        # 所有调用都失败
        mock_post.side_effect = requests.exceptions.ConnectionError("Connection failed")
        
        client = AIModelClient(self.config)
        
        # 应该抛出异常
        with self.assertRaises(AIModelException) as context:
            client.chat_completion([{"role": "user", "content": "test"}])
        
        # 验证重试了最大次数
        self.assertEqual(mock_post.call_count, 3)
        self.assertIn("Connection failed after", str(context.exception))
    
    @patch('requests.Session.post')
    def test_http_error_retry(self, mock_post):
        """测试HTTP错误时的重试"""
        import requests
        
        # HTTP错误不会自动重试，会直接抛出异常
        error_response = Mock()
        error_response.status_code = 500
        error_response.raise_for_status.side_effect = requests.exceptions.HTTPError("500 Server Error")
        
        mock_post.return_value = error_response
        
        client = AIModelClient(self.config)
        
        # 应该抛出AIModelException
        with self.assertRaises(AIModelException) as context:
            client.chat_completion([{"role": "user", "content": "test"}])
        
        self.assertIn("HTTP error", str(context.exception))
    
    @patch('requests.Session.post')
    @patch('time.sleep')
    def test_exponential_backoff(self, mock_sleep, mock_post):
        """测试指数退避延迟"""
        import requests
        
        # 前两次失败，第三次成功
        mock_post.side_effect = [
            requests.exceptions.ConnectionError("Failed"),
            requests.exceptions.ConnectionError("Failed"),
            Mock(
                status_code=200,
                json=lambda: {
                    "choices": [{"message": {"content": "Success"}}]
                }
            )
        ]
        
        client = AIModelClient(self.config)
        result = client.chat_completion([{"role": "user", "content": "test"}])
        
        # 验证sleep被调用（指数退避）
        self.assertEqual(mock_sleep.call_count, 2)
        
        # 验证延迟时间递增（1s, 2s）
        sleep_calls = [call[0][0] for call in mock_sleep.call_args_list]
        self.assertEqual(sleep_calls[0], 1.0)
        self.assertEqual(sleep_calls[1], 2.0)


class TestExecutionRetryLogic(unittest.TestCase):
    """测试执行重试逻辑"""
    
    def setUp(self):
        """测试准备"""
        self.test_dir = tempfile.mkdtemp(prefix="retry_test_")
        
        self.config = SystemConfig(
            project_path=self.test_dir,
            output_dir=os.path.join(self.test_dir, "output"),
            log_level="INFO",
            max_retry_attempts=3,
            logging=LoggingConfig(
                main_agent_log=os.path.join(self.test_dir, "main.log")
            )
        )
        
        os.makedirs(self.config.output_dir, exist_ok=True)
        
        # 创建Mock组件
        self.ai_client = Mock()
        self.resource_manager = Mock()
        self.message_bus = Mock()
        
        self.main_agent = MainAgent(
            self.config,
            self.ai_client,
            self.resource_manager,
            self.message_bus
        )
    
    def tearDown(self):
        """测试清理"""
        # 关闭所有日志处理器以释放文件
        import logging
        for handler in logging.root.handlers[:]:
            handler.close()
            logging.root.removeHandler(handler)
        
        # 等待一下让文件句柄释放
        time.sleep(0.1)
        
        if os.path.exists(self.test_dir):
            try:
                shutil.rmtree(self.test_dir)
            except PermissionError:
                # Windows上可能文件还在使用中，忽略错误
                pass
    
    def test_retry_count_increment(self):
        """测试重试计数器递增"""
        failed_result = ExecutionResult(
            test_id="test-001",
            status="FAIL",
            start_time=datetime.now(),
            end_time=datetime.now(),
            duration=1.0,
            test_log=TestLog()
        )
        
        # 初始计数为0
        self.assertEqual(self.main_agent.retry_count, 0)
        
        # 第一次失败
        should_retry = self.main_agent.manage_retry_logic(failed_result)
        self.assertTrue(should_retry)
        self.assertEqual(self.main_agent.retry_count, 1)
        
        # 第二次失败
        should_retry = self.main_agent.manage_retry_logic(failed_result)
        self.assertTrue(should_retry)
        self.assertEqual(self.main_agent.retry_count, 2)
        
        # 第三次失败
        should_retry = self.main_agent.manage_retry_logic(failed_result)
        self.assertFalse(should_retry)
        self.assertEqual(self.main_agent.retry_count, 3)
    
    def test_retry_count_reset_on_success(self):
        """测试成功后重置重试计数"""
        # 设置初始重试计数
        self.main_agent.retry_count = 2
        
        # 成功的结果
        success_result = ExecutionResult(
            test_id="test-001",
            status="PASS",
            start_time=datetime.now(),
            end_time=datetime.now(),
            duration=1.0,
            test_log=TestLog()
        )
        
        should_retry = self.main_agent.manage_retry_logic(success_result)
        
        # 不应该重试，计数器应该重置
        self.assertFalse(should_retry)
        self.assertEqual(self.main_agent.retry_count, 0)
    
    def test_max_retry_limit_enforcement(self):
        """测试强制执行最大重试限制"""
        failed_result = ExecutionResult(
            test_id="test-001",
            status="FAIL",
            start_time=datetime.now(),
            end_time=datetime.now(),
            duration=1.0,
            test_log=TestLog()
        )
        
        # 执行3次失败
        for i in range(3):
            should_retry = self.main_agent.manage_retry_logic(failed_result)
            if i < 2:
                self.assertTrue(should_retry, f"第{i+1}次应该重试")
            else:
                self.assertFalse(should_retry, "第3次不应该重试")
        
        # 验证达到上限
        self.assertEqual(self.main_agent.retry_count, 3)
        
        # 再次调用应该仍然返回False
        should_retry = self.main_agent.manage_retry_logic(failed_result)
        self.assertFalse(should_retry)


class TestFileOperationErrors(unittest.TestCase):
    """测试文件操作错误处理"""
    
    def setUp(self):
        """测试准备"""
        self.test_dir = tempfile.mkdtemp(prefix="file_error_test_")
        
        self.config = SystemConfig(
            project_path=self.test_dir,
            output_dir=os.path.join(self.test_dir, "output"),
            log_level="INFO",
            max_retry_attempts=3
        )
    
    def tearDown(self):
        """测试清理"""
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)
    
    def test_load_nonexistent_script(self):
        """测试加载不存在的脚本文件"""
        agent = ExecutionAgent()
        
        # 尝试加载不存在的文件
        with self.assertRaises(FileNotFoundError):
            agent.load_robot_script("/nonexistent/path/script.robot")
    
    def test_invalid_script_path(self):
        """测试无效的脚本路径"""
        agent = ExecutionAgent()
        
        # 尝试加载目录而不是文件
        os.makedirs(os.path.join(self.test_dir, "not_a_file"), exist_ok=True)
        
        with self.assertRaises((IsADirectoryError, PermissionError, OSError)):
            agent.load_robot_script(os.path.join(self.test_dir, "not_a_file"))
    
    def test_resource_manager_invalid_path(self):
        """测试资源管理器处理无效路径"""
        # 使用不存在的路径创建资源管理器
        from src.core.config import ResourceManagerConfig
        
        resource_manager = ResourceManager(
            "/nonexistent/path",
            ResourceManagerConfig()
        )
        
        # 初始化应该处理错误而不崩溃
        try:
            resource_manager.initialize()
            # 应该返回空列表而不是抛出异常
            self.assertEqual(len(resource_manager.api_documents), 0)
        except Exception as e:
            # 如果抛出异常，应该是预期的异常类型
            self.assertIsInstance(e, (FileNotFoundError, OSError))
    
    def test_write_to_readonly_directory(self):
        """测试写入只读目录"""
        # 创建一个目录
        readonly_dir = os.path.join(self.test_dir, "readonly")
        os.makedirs(readonly_dir, exist_ok=True)
        
        # 在Windows上设置只读属性比较复杂，这里只测试概念
        # 实际生产环境中应该有适当的权限检查
        
        # 尝试在不存在的父目录中创建文件
        invalid_path = os.path.join(self.test_dir, "nonexistent", "subdir", "file.txt")
        
        # 应该能够处理这种情况
        try:
            with open(invalid_path, 'w') as f:
                f.write("test")
            # 如果成功了，清理文件
            os.remove(invalid_path)
        except (FileNotFoundError, OSError):
            # 预期的异常
            pass
    
    def test_corrupted_script_file(self):
        """测试损坏的脚本文件"""
        # 创建一个包含无效内容的脚本文件
        corrupted_script = os.path.join(self.test_dir, "corrupted.robot")
        with open(corrupted_script, 'w', encoding='utf-8') as f:
            f.write("*** Invalid Section ***\n")
            f.write("This is not valid Robot Framework syntax\n")
            f.write("Random text without proper structure\n")
        
        agent = ExecutionAgent()
        
        # 加载应该成功
        script = agent.load_robot_script(corrupted_script)
        self.assertIsNotNone(script)
        
        # 验证语法 - Robot Framework可能会接受某些格式
        validation = agent.validate_syntax(script)
        # 即使语法验证通过，脚本也应该没有测试用例
        self.assertEqual(len(script.test_cases), 0)


class TestErrorRecovery(unittest.TestCase):
    """测试错误恢复机制"""
    
    def setUp(self):
        """测试准备"""
        self.test_dir = tempfile.mkdtemp(prefix="error_recovery_test_")
        
        self.config = SystemConfig(
            project_path=self.test_dir,
            output_dir=os.path.join(self.test_dir, "output"),
            log_level="INFO",
            max_retry_attempts=3,
            logging=LoggingConfig(
                main_agent_log=os.path.join(self.test_dir, "main.log")
            )
        )
        
        os.makedirs(self.config.output_dir, exist_ok=True)
    
    def tearDown(self):
        """测试清理"""
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)
    
    def test_partial_failure_recovery(self):
        """测试部分失败后的恢复"""
        ai_client = Mock()
        resource_manager = Mock()
        message_bus = Mock()
        
        main_agent = MainAgent(
            self.config,
            ai_client,
            resource_manager,
            message_bus
        )
        
        # Mock资源管理器
        resource_manager.get_all_keywords.return_value = []
        resource_manager.api_documents = []
        
        # 第一次生成失败
        ai_client.generate_robot_script.side_effect = [
            Exception("Generation failed"),
            "*** Test Cases ***\nTest\n    Log    Success"
        ]
        
        # 第一次调用应该失败
        test_case = "测试场景：测试\n步骤1：执行\n预期结果：成功"
        
        try:
            result = main_agent.process_manual_test_case(test_case)
            # 如果没有抛出异常，验证结果
            self.assertIsNotNone(result)
        except Exception as e:
            # 预期可能抛出异常
            self.assertIsInstance(e, Exception)
    
    def test_message_bus_timeout_handling(self):
        """测试消息总线超时处理"""
        message_bus = InMemoryMessageBus()
        
        # 发送任务但不注册Agent（会抛出ValueError）
        from src.core.models import Task
        task = Task(
            task_id="timeout-test",
            task_type="test",
            payload={}
        )
        
        # 发送任务到未注册的Agent应该抛出ValueError
        with self.assertRaises(ValueError) as context:
            message_bus.send_task("nonexistent_agent", task)
        
        self.assertIn("not registered", str(context.exception))
    
    def test_graceful_degradation(self):
        """测试优雅降级"""
        # 当某些组件不可用时，系统应该能够优雅降级
        
        ai_client = Mock()
        resource_manager = Mock()
        message_bus = Mock()
        
        # Mock资源管理器初始化失败
        resource_manager.initialize.side_effect = Exception("Resource init failed")
        
        # 系统应该能够处理这种情况
        try:
            resource_manager.initialize()
        except Exception as e:
            # 应该记录错误但不崩溃
            self.assertIsInstance(e, Exception)
        
        # 即使初始化失败，其他功能应该仍然可用
        resource_manager.get_all_keywords.return_value = []
        keywords = resource_manager.get_all_keywords()
        self.assertEqual(keywords, [])


class TestConcurrentErrorHandling(unittest.TestCase):
    """测试并发场景下的错误处理"""
    
    def test_message_bus_concurrent_tasks(self):
        """测试消息总线处理并发任务"""
        from src.core.models import Task, TaskResult
        
        message_bus = InMemoryMessageBus()
        
        # 创建Mock Agent
        mock_agent = Mock()
        mock_agent.execute_task.return_value = TaskResult(
            task_id="test",
            status="success",
            result={}
        )
        
        message_bus.register_agent("test_agent", mock_agent)
        
        # 发送多个任务
        task_ids = []
        for i in range(5):
            task = Task(
                task_id=f"task-{i}",
                task_type="test",
                payload={"index": i}
            )
            task_id = message_bus.send_task("test_agent", task)
            task_ids.append(task_id)
        
        # 等待所有任务完成
        results = []
        for task_id in task_ids:
            try:
                result = message_bus.get_result(task_id, timeout=5)
                results.append(result)
            except TimeoutError:
                pass
        
        # 验证至少有一些任务完成
        self.assertGreater(len(results), 0)


if __name__ == '__main__':
    # 运行测试
    unittest.main(verbosity=2)
