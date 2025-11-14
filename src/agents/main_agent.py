"""Main Agent（主控Agent）实现"""
import re
import uuid
import os
from typing import Optional, Dict, Any
from datetime import datetime

from .base_agent import BaseAgent
from ..core.models import (
    Task, TaskResult, TestScenario, TestStep, RobotScript,
    ExecutionResult, FailureReport, ErrorType, TestLog
)
from ..core.config import SystemConfig
from ..core.ai_client import AIModelClient
from ..core.resource_manager import ResourceManager
from ..core.message_bus import BaseMessageBus
from ..core.logger import LoggerManager


class MainAgent(BaseAgent):
    """主控Agent，负责任务分发和流程协调"""
    
    def __init__(self, config: SystemConfig, 
                 ai_client: AIModelClient,
                 resource_manager: ResourceManager,
                 message_bus: BaseMessageBus):
        super().__init__("main_agent", config.logging.main_agent_log)
        
        self.config = config
        self.ai_client = ai_client
        self.resource_manager = resource_manager
        self.message_bus = message_bus
        
        # 重试计数器
        self.retry_count = 0
        
        self.logger.info("MainAgent initialized")
    
    def execute_task(self, task: Task) -> TaskResult:
        """执行任务（BaseAgent要求实现）"""
        # Main Agent通常不通过消息总线接收任务
        # 而是直接调用process_manual_test_case
        return TaskResult(
            task_id=task.task_id,
            status='success',
            result={'message': 'Main agent task executed'}
        )
    
    def parse_test_scenario(self, test_case: str) -> TestScenario:
        """解析测试场景，提取测试步骤
        
        Args:
            test_case: 手工测试案例字符串
            
        Returns:
            TestScenario对象
        """
        self.logger.info("Parsing test scenario")
        
        # 生成场景ID
        scenario_id = str(uuid.uuid4())
        
        # 提取标题（第一行或"测试场景："后的内容）
        title = ""
        title_match = re.search(r'测试场景[：:]\s*(.+)', test_case)
        if title_match:
            title = title_match.group(1).strip()
        else:
            # 使用第一行作为标题
            lines = test_case.strip().split('\n')
            if lines:
                title = lines[0].strip()
        
        # 提取描述（标题之后，步骤之前的内容）
        description = ""
        desc_match = re.search(r'(?:描述|说明)[：:]\s*(.+?)(?=步骤|预期|$)', test_case, re.DOTALL)
        if desc_match:
            description = desc_match.group(1).strip()
        
        # 提取测试步骤
        test_steps = []
        step_pattern = r'步骤\s*(\d+)[：:]\s*(.+?)(?=步骤\s*\d+|预期结果|$)'
        step_matches = re.finditer(step_pattern, test_case, re.DOTALL)
        
        for match in step_matches:
            step_number = int(match.group(1))
            action = match.group(2).strip()
            
            # 尝试从action中提取参数
            parameters = {}
            # 提取引号中的参数
            param_matches = re.findall(r'["""\'](.*?)["""\']', action)
            if param_matches:
                for i, param in enumerate(param_matches):
                    parameters[f'param_{i+1}'] = param
            
            test_step = TestStep(
                step_number=step_number,
                action=action,
                parameters=parameters,
                expected_result=""
            )
            test_steps.append(test_step)
        
        # 提取预期结果
        expected_results = []
        expected_pattern = r'预期结果[：:]\s*(.+?)(?=\n\n|$)'
        expected_match = re.search(expected_pattern, test_case, re.DOTALL)
        if expected_match:
            expected_text = expected_match.group(1).strip()
            # 分割多个预期结果
            expected_results = [line.strip() for line in expected_text.split('\n') if line.strip()]
        
        # 如果正则提取失败，使用AI辅助解析
        if not test_steps:
            self.logger.info("Regex extraction failed, using AI to parse scenario")
            test_steps, expected_results = self._parse_with_ai(test_case)
        
        scenario = TestScenario(
            scenario_id=scenario_id,
            title=title or "未命名测试场景",
            description=description,
            test_steps=test_steps,
            expected_results=expected_results
        )
        
        self.logger.info(f"Parsed scenario: {scenario.title} with {len(test_steps)} steps")
        return scenario
    
    def _parse_with_ai(self, test_case: str) -> tuple:
        """使用AI辅助解析复杂场景
        
        Args:
            test_case: 测试案例文本
            
        Returns:
            (test_steps, expected_results) 元组
        """
        prompt = f"""请解析以下手工测试案例，提取测试步骤和预期结果。

测试案例：
{test_case}

请以JSON格式输出：
{{
    "steps": [
        {{"step_number": 1, "action": "步骤描述", "parameters": {{}}}},
        ...
    ],
    "expected_results": ["预期结果1", "预期结果2"]
}}
"""
        
        messages = [
            {'role': 'system', 'content': '你是一个测试案例解析专家。'},
            {'role': 'user', 'content': prompt}
        ]
        
        try:
            response = self.ai_client.chat_completion(messages, temperature=0.2)
            
            # 解析JSON响应
            import json
            if '```json' in response:
                json_start = response.find('```json') + 7
                json_end = response.find('```', json_start)
                response = response[json_start:json_end].strip()
            elif '```' in response:
                json_start = response.find('```') + 3
                json_end = response.find('```', json_start)
                response = response[json_start:json_end].strip()
            
            data = json.loads(response)
            
            # 构建TestStep对象
            test_steps = []
            for step_data in data.get('steps', []):
                test_step = TestStep(
                    step_number=step_data.get('step_number', 0),
                    action=step_data.get('action', ''),
                    parameters=step_data.get('parameters', {}),
                    expected_result=""
                )
                test_steps.append(test_step)
            
            expected_results = data.get('expected_results', [])
            
            return test_steps, expected_results
            
        except Exception as e:
            self.logger.error(f"AI parsing failed: {e}")
            # 返回空列表
            return [], []

    def generate_robot_script(self, scenario: TestScenario) -> RobotScript:
        """生成Robot Framework脚本
        
        Args:
            scenario: 测试场景对象
            
        Returns:
            RobotScript对象
        """
        self.logger.info(f"Generating Robot script for scenario: {scenario.title}")
        
        # 获取可用关键字
        all_keywords = self.resource_manager.get_all_keywords()
        keyword_names = [kw.name for kw in all_keywords]
        self.logger.info(f"Found {len(keyword_names)} available keywords")
        
        # 获取API文档
        api_docs = []
        for api_doc in self.resource_manager.api_documents:
            for endpoint in api_doc.endpoints:
                api_docs.append(f"{endpoint.method} {endpoint.endpoint}")
        self.logger.info(f"Found {len(api_docs)} API endpoints")
        
        # 构建场景描述
        scenario_text = f"""
测试场景: {scenario.title}
描述: {scenario.description}

测试步骤:
"""
        for step in scenario.test_steps:
            scenario_text += f"{step.step_number}. {step.action}\n"
        
        if scenario.expected_results:
            scenario_text += "\n预期结果:\n"
            for result in scenario.expected_results:
                scenario_text += f"- {result}\n"
        
        # 调用AI生成脚本
        try:
            script_content = self.ai_client.generate_robot_script(
                scenario=scenario_text,
                keywords=keyword_names,
                api_docs=api_docs
            )
            
            # 清理脚本内容（移除markdown代码块标记）
            if '```robot' in script_content:
                start = script_content.find('```robot') + 8
                end = script_content.find('```', start)
                script_content = script_content[start:end].strip()
            elif '```' in script_content:
                start = script_content.find('```') + 3
                end = script_content.find('```', start)
                script_content = script_content[start:end].strip()
            
            # 验证脚本语法
            validation_result = self._validate_robot_syntax(script_content)
            if not validation_result.is_valid:
                self.logger.warning(f"Generated script has syntax errors: {validation_result.errors}")
                # 尝试修复或重新生成
                # 这里简单记录警告，继续使用生成的脚本
            
            # 保存脚本到文件
            output_dir = os.path.join(self.config.output_dir, "generated_tests")
            os.makedirs(output_dir, exist_ok=True)
            
            # 生成文件名（使用场景ID）
            file_name = f"test_{scenario.scenario_id[:8]}.robot"
            file_path = os.path.join(output_dir, file_name)
            
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(script_content)
            
            self.logger.info(f"Robot script saved to: {file_path}")
            
            # 构建RobotScript对象
            robot_script = RobotScript(
                file_path=file_path,
                content=script_content,
                test_cases=[],  # 可以进一步解析提取测试用例
                keywords=[],
                variables={}
            )
            
            return robot_script
            
        except Exception as e:
            self.logger.error(f"Failed to generate Robot script: {e}")
            raise
    
    def _validate_robot_syntax(self, script_content: str) -> 'ValidationResult':
        """验证Robot脚本语法
        
        Args:
            script_content: 脚本内容
            
        Returns:
            ValidationResult对象
        """
        from ..core.models import ValidationResult
        
        try:
            # 尝试使用robot.parsing解析脚本
            # Robot Framework 7.x使用不同的API
            try:
                from robot.api import get_model
                from io import StringIO
                
                # 使用新的API解析
                model = get_model(StringIO(script_content))
                
            except ImportError:
                # 回退到旧版本API
                from robot.parsing.model import TestData
                from io import StringIO
                model = TestData(source=StringIO(script_content))
            
            # 如果没有异常，认为语法基本正确
            return ValidationResult(
                is_valid=True,
                errors=[],
                warnings=[]
            )
            
        except Exception as e:
            self.logger.error(f"Syntax validation failed: {e}")
            return ValidationResult(
                is_valid=False,
                errors=[str(e)],
                warnings=[]
            )

    def dispatch_task(self, agent_type: str, task_payload: Dict[str, Any]) -> TaskResult:
        """分发任务到指定Agent
        
        Args:
            agent_type: Agent类型（execution_agent, log_analysis_agent, repair_agent）
            task_payload: 任务负载数据
            
        Returns:
            TaskResult对象
        """
        # 生成唯一task_id
        task_id = str(uuid.uuid4())
        
        # 构建Task对象
        task = Task(
            task_id=task_id,
            task_type=agent_type,
            payload=task_payload,
            priority=0
        )
        
        self.logger.info(f"Dispatching task {task_id} to {agent_type}")
        
        try:
            # 发送任务到消息总线
            self.message_bus.send_task(agent_type, task)
            
            # 等待结果（超时30秒）
            result = self.message_bus.get_result(task_id, timeout=30)
            
            self.logger.info(f"Task {task_id} completed with status: {result.status}")
            return result
            
        except TimeoutError as e:
            self.logger.error(f"Task {task_id} timeout: {e}")
            return TaskResult(
                task_id=task_id,
                status='error',
                error_message=f"Task timeout after 30 seconds"
            )
        except Exception as e:
            self.logger.error(f"Task {task_id} failed: {e}")
            return TaskResult(
                task_id=task_id,
                status='error',
                error_message=str(e)
            )

    def manage_retry_logic(self, execution_result: ExecutionResult) -> bool:
        """管理重试逻辑
        
        Args:
            execution_result: 执行结果
            
        Returns:
            True表示继续重试，False表示停止重试
        """
        # 如果执行成功，重置重试计数
        if execution_result.status == 'PASS':
            self.retry_count = 0
            return False
        
        # 执行失败，递增重试计数
        self.retry_count += 1
        
        self.logger.info(f"Execution failed, retry count: {self.retry_count}/{self.config.max_retry_attempts}")
        
        # 检查是否达到最大重试次数
        if self.retry_count >= self.config.max_retry_attempts:
            self.logger.warning(
                f"Maximum retry attempts ({self.config.max_retry_attempts}) reached. "
                "Manual intervention required."
            )
            return False
        
        # 继续重试
        return True

    def process_manual_test_case(self, test_case: str) -> ExecutionResult:
        """处理手工测试案例的主流程
        
        Args:
            test_case: 手工测试案例字符串
            
        Returns:
            ExecutionResult对象
        """
        self.logger.info("=" * 80)
        self.logger.info("Starting manual test case processing")
        self.logger.info("=" * 80)
        
        # 重置重试计数
        self.retry_count = 0
        
        # 状态跟踪
        current_phase = "PARSING"
        scenario = None
        robot_script = None
        execution_result = None
        
        try:
            # ========== 步骤1: 解析测试场景 ==========
            current_phase = "PARSING"
            self.logger.info(f"Phase: {current_phase}")
            
            scenario = self.parse_test_scenario(test_case)
            self.logger.info(f"Parsed scenario: {scenario.title}")
            
            # ========== 步骤2: 生成Robot脚本 ==========
            current_phase = "GENERATING"
            self.logger.info(f"Phase: {current_phase}")
            
            robot_script = self.generate_robot_script(scenario)
            self.logger.info(f"Generated script: {robot_script.file_path}")
            
            # ========== 步骤3-7: 执行-分析-修复循环 ==========
            while True:
                # 步骤3: 执行测试
                current_phase = "EXECUTING"
                self.logger.info(f"Phase: {current_phase} (attempt {self.retry_count + 1})")
                
                execution_task_payload = {
                    'script_path': robot_script.file_path
                }
                
                exec_result = self.dispatch_task('execution_agent', execution_task_payload)
                
                if exec_result.status == 'error':
                    self.logger.error(f"Execution task failed: {exec_result.error_message}")
                    # 创建失败的ExecutionResult
                    execution_result = ExecutionResult(
                        test_id=scenario.scenario_id,
                        status='ERROR',
                        start_time=datetime.now(),
                        end_time=datetime.now(),
                        duration=0.0,
                        test_log=TestLog(),
                        statistics={'error': exec_result.error_message}
                    )
                    break
                
                # 从结果中提取ExecutionResult
                execution_result = ExecutionResult.from_dict(exec_result.result)
                
                # 检查执行状态
                if execution_result.status == 'PASS':
                    self.logger.info("Test execution PASSED!")
                    break
                
                # 步骤4: 执行失败，分析日志
                current_phase = "ANALYZING"
                self.logger.info(f"Phase: {current_phase}")
                
                analysis_task_payload = {
                    'script_path': robot_script.file_path,
                    'test_log': execution_result.test_log.to_dict()
                }
                
                analysis_result = self.dispatch_task('log_analysis_agent', analysis_task_payload)
                
                if analysis_result.status == 'error':
                    self.logger.error(f"Analysis task failed: {analysis_result.error_message}")
                    break
                
                # 从结果中提取FailureReport
                failure_report = FailureReport.from_dict(analysis_result.result)
                self.logger.info(f"Failure analysis: {failure_report.error_type.value} - {failure_report.root_cause}")
                
                # 步骤5: 修复脚本
                current_phase = "REPAIRING"
                self.logger.info(f"Phase: {current_phase}")
                
                repair_task_payload = {
                    'script_path': robot_script.file_path,
                    'failure_report': failure_report.to_dict()
                }
                
                repair_result = self.dispatch_task('repair_agent', repair_task_payload)
                
                if repair_result.status == 'error':
                    self.logger.error(f"Repair task failed: {repair_result.error_message}")
                    break
                
                self.logger.info("Script repaired successfully")
                
                # 步骤6: 判断是否继续重试
                should_retry = self.manage_retry_logic(execution_result)
                
                if not should_retry:
                    self.logger.warning("Stopping retry loop")
                    break
                
                # 步骤7: 继续重试（回到步骤3）
                self.logger.info("Retrying execution with repaired script")
            
            # ========== 步骤8: 生成最终结果 ==========
            current_phase = "COMPLETED"
            self.logger.info(f"Phase: {current_phase}")
            
            if execution_result is None:
                # 如果没有执行结果，创建一个错误结果
                execution_result = ExecutionResult(
                    test_id=scenario.scenario_id if scenario else "unknown",
                    status='ERROR',
                    start_time=datetime.now(),
                    end_time=datetime.now(),
                    duration=0.0,
                    test_log=TestLog(),
                    statistics={'error': 'Process failed before execution'}
                )
            
            # 添加统计信息
            execution_result.statistics['retry_count'] = self.retry_count
            execution_result.statistics['final_phase'] = current_phase
            
            self.logger.info("=" * 80)
            self.logger.info(f"Test case processing completed: {execution_result.status}")
            self.logger.info(f"Total retries: {self.retry_count}")
            self.logger.info("=" * 80)
            
            return execution_result
            
        except Exception as e:
            self.logger.error(f"Error in process_manual_test_case (phase: {current_phase}): {e}")
            self._log_error(e, f"phase {current_phase}")
            
            # 返回错误结果
            return ExecutionResult(
                test_id=scenario.scenario_id if scenario else "unknown",
                status='ERROR',
                start_time=datetime.now(),
                end_time=datetime.now(),
                duration=0.0,
                test_log=TestLog(),
                statistics={
                    'error': str(e),
                    'phase': current_phase,
                    'retry_count': self.retry_count
                }
            )
