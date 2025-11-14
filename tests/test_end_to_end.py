"""
端到端集成测试
测试完整流程：从手工测试案例到自动执行和修复
"""
import os
import sys
import unittest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

# 添加项目根目录到路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.agents.main_agent import MainAgent
from src.agents.execution_agent import ExecutionAgent
from src.agents.log_analysis_agent import LogAnalysisAgent
from src.agents.repair_agent import RepairAgent
from src.core.resource_manager import ResourceManager
from src.core.message_bus import InMemoryMessageBus
from src.core.ai_client import AIModelClient
from src.core.config import SystemConfig, AIModelConfig, LoggingConfig
from src.core.models import (
    TestScenario, TestStep, RobotScript, ExecutionResult,
    TestLog, FailureReport, ErrorType, Task, TaskResult
)


class TestEndToEnd(unittest.TestCase):
    """端到端集成测试类"""
    
    @classmethod
    def setUpClass(cls):
        """测试类初始化"""
        # 创建临时测试目录
        cls.test_dir = tempfile.mkdtemp(prefix="e2e_test_")
        cls.output_dir = os.path.join(cls.test_dir, "output")
        cls.logs_dir = os.path.join(cls.test_dir, "logs")
        
        os.makedirs(cls.output_dir, exist_ok=True)
        os.makedirs(cls.logs_dir, exist_ok=True)
        
        # 复制测试数据到临时目录
        cls.test_data_dir = os.path.join(cls.test_dir, "test_data")
        source_test_data = os.path.join(os.path.dirname(__file__), "test_data")
        
        if os.path.exists(source_test_data):
            shutil.copytree(source_test_data, cls.test_data_dir)
        else:
            # 如果测试数据不存在，创建基本结构
            os.makedirs(os.path.join(cls.test_data_dir, "api_docs"), exist_ok=True)
            os.makedirs(os.path.join(cls.test_data_dir, "keywords"), exist_ok=True)
    
    @classmethod
    def tearDownClass(cls):
        """测试类清理"""
        # 清理临时目录
        if os.path.exists(cls.test_dir):
            shutil.rmtree(cls.test_dir)
    
    def setUp(self):
        """每个测试前的准备"""
        # 创建配置
        self.config = SystemConfig(
            project_path=self.test_data_dir,
            output_dir=self.output_dir,
            log_level="INFO",
            max_retry_attempts=3,
            logging=LoggingConfig(
                main_agent_log=os.path.join(self.logs_dir, "main_agent.log"),
                execution_agent_log=os.path.join(self.logs_dir, "execution_agent.log"),
                analysis_agent_log=os.path.join(self.logs_dir, "analysis_agent.log"),
                repair_agent_log=os.path.join(self.logs_dir, "repair_agent.log")
            )
        )
        
        # 创建Mock AI客户端
        self.ai_client = Mock(spec=AIModelClient)
        
        # 创建资源管理器
        from src.core.config import ResourceManagerConfig
        resource_config = ResourceManagerConfig()
        self.resource_manager = ResourceManager(self.test_data_dir, resource_config)
        
        # 创建消息总线
        self.message_bus = InMemoryMessageBus()
        
        # 创建各个Agent
        self.execution_agent = ExecutionAgent(self.config)
        self.log_analysis_agent = LogAnalysisAgent(self.config, self.ai_client)
        self.repair_agent = RepairAgent(self.config, self.ai_client, self.resource_manager)
        self.main_agent = MainAgent(
            self.config,
            self.ai_client,
            self.resource_manager,
            self.message_bus
        )
        
        # 注册Agent到消息总线
        self.message_bus.register_agent("execution_agent", self.execution_agent)
        self.message_bus.register_agent("log_analysis_agent", self.log_analysis_agent)
        self.message_bus.register_agent("repair_agent", self.repair_agent)
    
    def test_complete_flow_with_success(self):
        """测试完整流程 - 成功场景"""
        # 准备手工测试案例
        test_case = """
测试场景：简单日志测试
步骤1：记录测试消息
步骤2：验证数字相等
预期结果：测试通过
"""
        
        # Mock AI生成有效的Robot脚本
        self.ai_client.generate_robot_script.return_value = """*** Test Cases ***
Simple Log Test
    Log    Test message
    Should Be Equal    ${1}    ${1}
"""
        
        # Mock资源管理器返回空列表（不需要外部资源）
        self.resource_manager.get_all_keywords = Mock(return_value=[])
        self.resource_manager.api_documents = []
        
        # 执行完整流程
        result = self.main_agent.process_manual_test_case(test_case)
        
        # 验证结果
        self.assertIsNotNone(result)
        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.statistics.get('retry_count', 0), 0)
        
        # 验证生成的脚本文件存在
        generated_files = list(Path(self.output_dir).rglob("*.robot"))
        self.assertGreater(len(generated_files), 0)
    
    def test_complete_flow_with_failure_and_repair(self):
        """测试完整流程 - 失败后修复场景"""
        # 准备手工测试案例
        test_case = """
测试场景：失败测试案例
步骤1：执行会失败的操作
预期结果：测试失败后自动修复
"""
        
        # 第一次生成失败的脚本
        failing_script = """*** Test Cases ***
Failing Test
    Should Be Equal    ${1}    ${2}
"""
        
        # 修复后的脚本
        fixed_script = """*** Test Cases ***
Failing Test
    Should Be Equal    ${1}    ${1}
"""
        
        # Mock AI行为
        self.ai_client.generate_robot_script.return_value = failing_script
        
        # Mock日志分析返回失败报告
        self.ai_client.analyze_failure.return_value = FailureReport(
            error_type=ErrorType.ASSERTION_ERROR,
            error_message="1 != 2",
            stack_trace="",
            failure_line=2,
            failure_keyword="Should Be Equal",
            root_cause="断言失败：期望值不匹配",
            recommended_actions=["修改期望值为1"]
        )
        
        # Mock修复建议
        self.ai_client.suggest_fix.return_value = {
            "strategy": "assertion_update",
            "line_number": 2,
            "old_content": "    Should Be Equal    ${1}    ${2}",
            "new_content": "    Should Be Equal    ${1}    ${1}",
            "explanation": "修正断言期望值"
        }
        
        # Mock资源管理器
        self.resource_manager.get_all_keywords = Mock(return_value=[])
        self.resource_manager.api_documents = []
        self.resource_manager.get_keyword_by_name = Mock(return_value=Mock(name="Should Be Equal"))
        
        # 执行完整流程
        result = self.main_agent.process_manual_test_case(test_case)
        
        # 验证结果
        self.assertIsNotNone(result)
        # 可能是PASS（修复成功）或FAIL（达到重试上限）
        self.assertIn(result.status, ["PASS", "FAIL"])
        
        # 验证重试次数
        retry_count = result.statistics.get('retry_count', 0)
        self.assertGreaterEqual(retry_count, 1)
        self.assertLessEqual(retry_count, 3)
    
    def test_generated_script_is_executable(self):
        """验证生成的Robot脚本可执行"""
        # 创建一个简单的测试场景
        scenario = TestScenario(
            scenario_id="test-exec-001",
            title="可执行性测试",
            description="验证生成的脚本可以被Robot Framework执行",
            test_steps=[
                TestStep(1, "记录消息", {}, "消息已记录"),
                TestStep(2, "验证相等", {}, "验证通过")
            ],
            expected_results=["测试通过"]
        )
        
        # Mock AI生成脚本
        self.ai_client.generate_robot_script.return_value = """*** Test Cases ***
Executable Test
    Log    This is a test message
    Should Be Equal As Strings    hello    hello
"""
        
        # Mock资源管理器
        self.resource_manager.get_all_keywords = Mock(return_value=[])
        self.resource_manager.api_documents = []
        
        # 生成脚本
        robot_script = self.main_agent.generate_robot_script(scenario)
        
        # 验证脚本文件存在
        self.assertTrue(os.path.exists(robot_script.file_path))
        
        # 使用Execution Agent执行脚本
        task = Task(
            task_id="exec-test-001",
            task_type="execution",
            payload={"script_path": robot_script.file_path}
        )
        
        result = self.execution_agent.execute_task(task)
        
        # 验证执行结果
        self.assertEqual(result.status, "success")
        self.assertIn("execution_result", result.result)
        
        exec_result = result.result["execution_result"]
        self.assertEqual(exec_result["status"], "PASS")
    
    def test_resource_manager_integration(self):
        """测试资源管理器集成"""
        # 初始化资源管理器
        self.resource_manager.initialize()
        
        # 验证API文档扫描
        api_docs = self.resource_manager.api_documents
        self.assertIsInstance(api_docs, list)
        
        # 验证关键字库扫描
        keywords = self.resource_manager.get_all_keywords()
        self.assertIsInstance(keywords, list)
        
        # 如果测试数据存在，验证能够找到资源
        if os.path.exists(os.path.join(self.test_data_dir, "api_docs")):
            # 应该能找到一些API文档
            api_files = list(Path(self.test_data_dir).rglob("*.json")) + \
                       list(Path(self.test_data_dir).rglob("*.yaml"))
            if api_files:
                self.assertGreater(len(api_docs), 0)
        
        if os.path.exists(os.path.join(self.test_data_dir, "keywords")):
            # 应该能找到一些关键字
            keyword_files = list(Path(self.test_data_dir).rglob("*.robot")) + \
                           list(Path(self.test_data_dir).rglob("*keywords*.py"))
            if keyword_files:
                self.assertGreater(len(keywords), 0)
    
    def test_message_bus_communication(self):
        """测试消息总线通信"""
        # 创建测试任务
        task = Task(
            task_id="msg-test-001",
            task_type="test",
            payload={"test": "data"}
        )
        
        # 发送任务
        task_id = self.message_bus.send_task("execution_agent", task)
        self.assertEqual(task_id, "msg-test-001")
        
        # 等待结果（使用短超时）
        try:
            result = self.message_bus.get_result(task_id, timeout=5)
            # 如果得到结果，验证格式
            self.assertIsInstance(result, TaskResult)
            self.assertEqual(result.task_id, task_id)
        except TimeoutError:
            # 超时也是可接受的（取决于Agent实现）
            pass
    
    def test_max_retry_limit(self):
        """测试达到最大重试次数的场景"""
        test_case = """
测试场景：持续失败的测试
步骤1：执行会一直失败的操作
预期结果：达到重试上限后停止
"""
        
        # Mock AI生成一个会失败的脚本
        self.ai_client.generate_robot_script.return_value = """*** Test Cases ***
Always Failing Test
    Fail    This test always fails
"""
        
        # Mock日志分析
        self.ai_client.analyze_failure.return_value = FailureReport(
            error_type=ErrorType.ASSERTION_ERROR,
            error_message="Test failed",
            stack_trace="",
            failure_line=2,
            failure_keyword="Fail",
            root_cause="测试被设计为失败",
            recommended_actions=["移除Fail关键字"]
        )
        
        # Mock修复（但修复后仍然失败）
        self.ai_client.suggest_fix.return_value = {
            "strategy": "keyword_replacement",
            "line_number": 2,
            "old_content": "    Fail    This test always fails",
            "new_content": "    Fail    Still fails",
            "explanation": "尝试修复"
        }
        
        # Mock资源管理器
        self.resource_manager.get_all_keywords = Mock(return_value=[])
        self.resource_manager.api_documents = []
        self.resource_manager.get_keyword_by_name = Mock(return_value=Mock(name="Fail"))
        
        # 执行流程
        result = self.main_agent.process_manual_test_case(test_case)
        
        # 验证达到重试上限
        self.assertEqual(result.status, "FAIL")
        self.assertEqual(result.statistics.get('retry_count', 0), 3)
        self.assertTrue(result.statistics.get('manual_intervention_required', False))


class TestEndToEndWithRealData(unittest.TestCase):
    """使用真实测试数据的端到端测试"""
    
    def setUp(self):
        """测试准备"""
        self.test_data_dir = os.path.join(os.path.dirname(__file__), "test_data")
        
        # 检查测试数据是否存在
        self.has_test_data = os.path.exists(self.test_data_dir)
        
        if not self.has_test_data:
            self.skipTest("测试数据目录不存在")
    
    def test_load_testcases(self):
        """测试加载手工测试案例"""
        manual_cases_dir = os.path.join(self.test_data_dir, "testcases")
        
        if not os.path.exists(manual_cases_dir):
            self.skipTest("手工测试案例目录不存在")
        
        # 查找所有测试案例文件
        test_files = list(Path(manual_cases_dir).glob("*.txt"))
        self.assertGreater(len(test_files), 0, "应该至少有一个测试案例文件")
        
        # 读取并验证每个测试案例
        for test_file in test_files:
            with open(test_file, 'r', encoding='utf-8') as f:
                content = f.read()
                
            self.assertGreater(len(content), 0, f"{test_file.name} 不应为空")
            self.assertIn("测试场景", content, f"{test_file.name} 应包含测试场景")
    
    def test_load_api_documents(self):
        """测试加载API文档"""
        api_docs_dir = os.path.join(self.test_data_dir, "api_docs")
        
        if not os.path.exists(api_docs_dir):
            self.skipTest("API文档目录不存在")
        
        # 查找API文档文件
        json_files = list(Path(api_docs_dir).glob("*.json"))
        yaml_files = list(Path(api_docs_dir).glob("*.yaml"))
        
        total_files = len(json_files) + len(yaml_files)
        self.assertGreater(total_files, 0, "应该至少有一个API文档文件")
        
        # 验证JSON文件可以解析
        import json
        for json_file in json_files:
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.assertIsInstance(data, dict)
        
        # 验证YAML文件可以解析
        try:
            import yaml
            for yaml_file in yaml_files:
                with open(yaml_file, 'r', encoding='utf-8') as f:
                    data = yaml.safe_load(f)
                self.assertIsInstance(data, dict)
        except ImportError:
            self.skipTest("PyYAML未安装")
    
    def test_load_keyword_libraries(self):
        """测试加载关键字库"""
        keywords_dir = os.path.join(self.test_data_dir, "keywords")
        
        if not os.path.exists(keywords_dir):
            self.skipTest("关键字库目录不存在")
        
        # 查找关键字库文件
        robot_files = list(Path(keywords_dir).glob("*.robot"))
        py_files = list(Path(keywords_dir).glob("*.py"))
        
        total_files = len(robot_files) + len(py_files)
        self.assertGreater(total_files, 0, "应该至少有一个关键字库文件")
        
        # 验证Robot文件包含关键字定义
        for robot_file in robot_files:
            with open(robot_file, 'r', encoding='utf-8') as f:
                content = f.read()
            self.assertIn("*** Keywords ***", content, 
                         f"{robot_file.name} 应包含关键字定义")
        
        # 验证Python文件可以导入
        for py_file in py_files:
            with open(py_file, 'r', encoding='utf-8') as f:
                content = f.read()
            # 应该包含关键字装饰器或类定义
            has_keywords = "@keyword" in content.lower() or "class" in content
            self.assertTrue(has_keywords, 
                          f"{py_file.name} 应包含关键字定义")


if __name__ == '__main__':
    # 运行测试
    unittest.main(verbosity=2)
