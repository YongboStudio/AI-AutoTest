"""Main Agent测试"""
import unittest
import os
import sys
from unittest.mock import Mock, MagicMock, patch
from datetime import datetime

# 添加项目根目录到路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.agents.main_agent import MainAgent
from src.core.models import (
    TestScenario, TestStep, RobotScript, ExecutionResult, 
    TestLog, FailureReport, ErrorType, Task, TaskResult
)
from src.core.config import SystemConfig, AIModelConfig, LoggingConfig


class TestMainAgent(unittest.TestCase):
    """Main Agent测试类"""
    
    def setUp(self):
        """测试前准备"""
        # 创建mock配置
        self.config = SystemConfig(
            project_path="./test_project",
            output_dir="./test_output",
            log_level="INFO",
            max_retry_attempts=3,
            logging=LoggingConfig(
                main_agent_log="./logs/test_main_agent.log"
            )
        )
        
        # 创建mock对象
        self.ai_client = Mock()
        self.resource_manager = Mock()
        self.message_bus = Mock()
        
        # 创建Main Agent
        self.main_agent = MainAgent(
            self.config,
            self.ai_client,
            self.resource_manager,
            self.message_bus
        )
    
    def test_parse_test_scenario_basic(self):
        """测试基本场景解析"""
        test_case = """
测试场景：用户登录功能

步骤1：打开登录页面
步骤2：输入用户名 "test_user"
步骤3：输入密码 "test_password"
步骤4：点击登录按钮

预期结果：成功登录并跳转到首页
"""
        
        scenario = self.main_agent.parse_test_scenario(test_case)
        
        # 验证解析结果
        self.assertIsNotNone(scenario)
        self.assertEqual(scenario.title, "用户登录功能")
        self.assertEqual(len(scenario.test_steps), 4)
        self.assertEqual(scenario.test_steps[0].step_number, 1)
        self.assertEqual(scenario.test_steps[0].action, "打开登录页面")
        self.assertIn("test_user", scenario.test_steps[1].action)
        self.assertTrue(len(scenario.expected_results) > 0)
    
    def test_parse_test_scenario_with_ai_fallback(self):
        """测试AI辅助解析"""
        # 准备一个格式不规范的测试案例
        test_case = "测试登录功能，用户输入账号密码后点击登录"
        
        # Mock AI响应
        self.ai_client.chat_completion.return_value = """
```json
{
    "steps": [
        {"step_number": 1, "action": "输入账号", "parameters": {}},
        {"step_number": 2, "action": "输入密码", "parameters": {}},
        {"step_number": 3, "action": "点击登录", "parameters": {}}
    ],
    "expected_results": ["登录成功"]
}
```
"""
        
        scenario = self.main_agent.parse_test_scenario(test_case)
        
        # 验证AI被调用
        self.ai_client.chat_completion.assert_called_once()
        
        # 验证解析结果
        self.assertIsNotNone(scenario)
        self.assertEqual(len(scenario.test_steps), 3)
    
    def test_generate_robot_script(self):
        """测试Robot脚本生成"""
        # 准备测试场景
        scenario = TestScenario(
            scenario_id="test-123",
            title="登录测试",
            description="测试登录功能",
            test_steps=[
                TestStep(1, "打开登录页面", {}, ""),
                TestStep(2, "输入用户名", {"param_1": "test_user"}, "")
            ],
            expected_results=["登录成功"]
        )
        
        # Mock资源管理器
        self.resource_manager.get_all_keywords.return_value = [
            Mock(name="Open Browser"),
            Mock(name="Input Text")
        ]
        self.resource_manager.api_documents = []
        
        # Mock AI生成脚本
        self.ai_client.generate_robot_script.return_value = """
*** Test Cases ***
Login Test
    Open Browser    http://example.com
    Input Text    username    test_user
"""
        
        # 创建输出目录
        os.makedirs("./test_output/generated_tests", exist_ok=True)
        
        # 生成脚本
        robot_script = self.main_agent.generate_robot_script(scenario)
        
        # 验证结果
        self.assertIsNotNone(robot_script)
        self.assertTrue(os.path.exists(robot_script.file_path))
        self.assertIn("*** Test Cases ***", robot_script.content)
        
        # 清理
        if os.path.exists(robot_script.file_path):
            os.remove(robot_script.file_path)
    
    def test_dispatch_task(self):
        """测试任务分发"""
        # Mock消息总线
        self.message_bus.send_task.return_value = "task-123"
        self.message_bus.get_result.return_value = TaskResult(
            task_id="task-123",
            status="success",
            result={"message": "Task completed"}
        )
        
        # 分发任务
        result = self.main_agent.dispatch_task(
            "execution_agent",
            {"script_path": "/path/to/script.robot"}
        )
        
        # 验证
        self.assertEqual(result.status, "success")
        self.message_bus.send_task.assert_called_once()
        self.message_bus.get_result.assert_called_once()
    
    def test_manage_retry_logic(self):
        """测试重试逻辑"""
        # 创建失败的执行结果
        failed_result = ExecutionResult(
            test_id="test-123",
            status="FAIL",
            start_time=datetime.now(),
            end_time=datetime.now(),
            duration=1.0,
            test_log=TestLog()
        )
        
        # 第一次失败，应该重试
        self.main_agent.retry_count = 0
        should_retry = self.main_agent.manage_retry_logic(failed_result)
        self.assertTrue(should_retry)
        self.assertEqual(self.main_agent.retry_count, 1)
        
        # 第二次失败，应该重试
        should_retry = self.main_agent.manage_retry_logic(failed_result)
        self.assertTrue(should_retry)
        self.assertEqual(self.main_agent.retry_count, 2)
        
        # 第三次失败，不应该重试（达到上限3）
        should_retry = self.main_agent.manage_retry_logic(failed_result)
        self.assertFalse(should_retry)
        self.assertEqual(self.main_agent.retry_count, 3)
        
        # 成功的结果应该重置计数器
        passed_result = ExecutionResult(
            test_id="test-123",
            status="PASS",
            start_time=datetime.now(),
            end_time=datetime.now(),
            duration=1.0,
            test_log=TestLog()
        )
        should_retry = self.main_agent.manage_retry_logic(passed_result)
        self.assertFalse(should_retry)
        self.assertEqual(self.main_agent.retry_count, 0)
    
    def test_process_manual_test_case_success(self):
        """测试成功的完整流程"""
        test_case = """
测试场景：简单测试
步骤1：执行操作
预期结果：成功
"""
        
        # Mock各个步骤
        self.resource_manager.get_all_keywords.return_value = []
        self.resource_manager.api_documents = []
        
        self.ai_client.generate_robot_script.return_value = "*** Test Cases ***\nTest\n    Log    Hello"
        
        # Mock执行成功
        success_result = ExecutionResult(
            test_id="test-123",
            status="PASS",
            start_time=datetime.now(),
            end_time=datetime.now(),
            duration=1.0,
            test_log=TestLog()
        )
        
        self.message_bus.send_task.return_value = "task-123"
        self.message_bus.get_result.return_value = TaskResult(
            task_id="task-123",
            status="success",
            result=success_result.to_dict()
        )
        
        # 创建输出目录
        os.makedirs("./test_output/generated_tests", exist_ok=True)
        
        # 执行流程
        result = self.main_agent.process_manual_test_case(test_case)
        
        # 验证
        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.statistics['retry_count'], 0)


if __name__ == '__main__':
    unittest.main()
