"""Log Analysis Agent - 日志分析Agent"""
import xml.etree.ElementTree as ET
import re
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field

from .base_agent import BaseAgent
from ..core.models import (
    Task, TaskResult, TestLog, RobotScript, 
    ErrorType, FailureReport
)
from ..core.ai_client import AIModelClient


@dataclass
class ParsedLog:
    """解析后的日志"""
    test_cases: List[Dict[str, Any]] = field(default_factory=list)
    keyword_executions: List[Dict[str, Any]] = field(default_factory=list)
    statistics: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ErrorInfo:
    """错误信息"""
    error_message: str
    stack_trace: str = ""
    failed_test: str = ""
    failed_keyword: str = ""
    line_number: int = 0


@dataclass
class FailureLocation:
    """失败定位"""
    line_number: int
    keyword_name: str
    test_case_name: str


class LogAnalysisAgent(BaseAgent):
    """日志分析Agent"""
    
    def __init__(self, agent_id: str = "log_analysis_agent", 
                 ai_client: Optional[AIModelClient] = None,
                 log_file: Optional[str] = None):
        super().__init__(agent_id, log_file)
        self.ai_client = ai_client
    
    def execute_task(self, task: Task) -> TaskResult:
        """执行日志分析任务"""
        try:
            self.logger.info(f"Starting log analysis task {task.task_id}")
            
            # 从payload中提取参数
            test_log = task.payload.get('test_log')
            robot_script = task.payload.get('robot_script')
            
            if not test_log:
                raise ValueError("test_log is required in task payload")
            
            # 如果test_log是字典，转换为TestLog对象
            if isinstance(test_log, dict):
                from ..core.models import TestLog
                test_log = TestLog.from_dict(test_log)
            
            # 如果robot_script是字典，转换为RobotScript对象
            if robot_script and isinstance(robot_script, dict):
                from ..core.models import RobotScript
                robot_script = RobotScript.from_dict(robot_script)
            
            # 执行分析流程
            parsed_log = self.parse_robot_log(test_log)
            error_info = self.extract_error_info(parsed_log)
            error_type = self.classify_error_type(error_info)
            
            # 定位失败点
            failure_location = None
            if robot_script:
                failure_location = self.locate_failure_point(error_info, robot_script)
            
            # 生成失败报告
            failure_report = self.generate_failure_report(
                error_info, error_type, failure_location, 
                test_log, robot_script
            )
            
            self.logger.info(f"Log analysis completed: {error_type.value}")
            
            return TaskResult(
                task_id=task.task_id,
                status='success',
                result={'failure_report': failure_report.to_dict()}
            )
            
        except Exception as e:
            self._log_error(e, "execute_task")
            return TaskResult(
                task_id=task.task_id,
                status='error',
                error_message=str(e)
            )
    
    def parse_robot_log(self, test_log: TestLog) -> ParsedLog:
        """解析Robot Framework日志（output.xml）"""
        self.logger.info("Parsing Robot Framework log")
        
        parsed_log = ParsedLog()
        
        if not test_log.output_xml:
            self.logger.warning("No output.xml content available")
            return parsed_log
        
        try:
            # 解析XML
            root = ET.fromstring(test_log.output_xml)
            
            # 提取统计信息
            stats = root.find('.//statistics')
            if stats is not None:
                parsed_log.statistics = self._extract_statistics(stats)
            
            # 遍历所有测试用例
            for suite in root.findall('.//suite'):
                suite_name = suite.get('name', 'Unknown Suite')
                
                for test in suite.findall('.//test'):
                    test_info = self._extract_test_info(test, suite_name)
                    parsed_log.test_cases.append(test_info)
                    
                    # 提取关键字执行记录
                    for kw in test.findall('.//kw'):
                        kw_info = self._extract_keyword_info(kw, test_info['name'])
                        parsed_log.keyword_executions.append(kw_info)
            
            self.logger.info(f"Parsed {len(parsed_log.test_cases)} test cases, "
                           f"{len(parsed_log.keyword_executions)} keyword executions")
            
        except ET.ParseError as e:
            self.logger.error(f"Failed to parse XML: {e}")
            # 尝试从stderr或stdout中提取信息
            parsed_log.statistics = {
                'parse_error': str(e),
                'stderr': test_log.stderr[:500] if test_log.stderr else '',
                'stdout': test_log.stdout[:500] if test_log.stdout else ''
            }
        
        return parsed_log

    
    def _extract_statistics(self, stats_elem: ET.Element) -> Dict[str, Any]:
        """提取统计信息"""
        statistics = {}
        
        total = stats_elem.find('.//total')
        if total is not None:
            stat = total.find('.//stat')
            if stat is not None:
                statistics['total'] = {
                    'pass': int(stat.get('pass', 0)),
                    'fail': int(stat.get('fail', 0)),
                    'skip': int(stat.get('skip', 0))
                }
        
        return statistics
    
    def _extract_test_info(self, test_elem: ET.Element, suite_name: str) -> Dict[str, Any]:
        """提取测试用例信息"""
        test_name = test_elem.get('name', 'Unknown Test')
        
        # 提取状态
        status_elem = test_elem.find('./status')
        status = status_elem.get('status', 'UNKNOWN') if status_elem is not None else 'UNKNOWN'
        
        # 提取消息
        message = ''
        if status_elem is not None and status_elem.text:
            message = status_elem.text.strip()
        
        # 提取时间信息
        start_time = status_elem.get('starttime', '') if status_elem is not None else ''
        end_time = status_elem.get('endtime', '') if status_elem is not None else ''
        
        return {
            'suite': suite_name,
            'name': test_name,
            'status': status,
            'message': message,
            'start_time': start_time,
            'end_time': end_time
        }
    
    def _extract_keyword_info(self, kw_elem: ET.Element, test_name: str) -> Dict[str, Any]:
        """提取关键字执行信息"""
        kw_name = kw_elem.get('name', 'Unknown Keyword')
        kw_type = kw_elem.get('type', 'kw')
        library = kw_elem.get('library', '')
        
        # 提取状态
        status_elem = kw_elem.find('./status')
        status = status_elem.get('status', 'UNKNOWN') if status_elem is not None else 'UNKNOWN'
        
        # 提取消息
        messages = []
        for msg_elem in kw_elem.findall('.//msg'):
            msg_text = msg_elem.text if msg_elem.text else ''
            msg_level = msg_elem.get('level', 'INFO')
            if msg_text:
                messages.append({
                    'level': msg_level,
                    'text': msg_text.strip()
                })
        
        # 提取参数
        arguments = []
        for arg_elem in kw_elem.findall('./arguments/arg'):
            if arg_elem.text:
                arguments.append(arg_elem.text)
        
        return {
            'test': test_name,
            'name': kw_name,
            'type': kw_type,
            'library': library,
            'status': status,
            'arguments': arguments,
            'messages': messages
        }

    
    def extract_error_info(self, parsed_log: ParsedLog) -> ErrorInfo:
        """提取错误信息"""
        self.logger.info("Extracting error information")
        
        error_info = ErrorInfo(error_message="No error found")
        
        # 查找失败的测试用例
        for test_case in parsed_log.test_cases:
            if test_case['status'] == 'FAIL':
                error_info.failed_test = test_case['name']
                error_info.error_message = test_case.get('message', 'Test failed')
                self.logger.info(f"Found failed test: {error_info.failed_test}")
                break
        
        # 查找失败的关键字
        for kw_exec in parsed_log.keyword_executions:
            if kw_exec['status'] == 'FAIL':
                error_info.failed_keyword = kw_exec['name']
                
                # 提取错误消息
                for msg in kw_exec.get('messages', []):
                    if msg['level'] in ['FAIL', 'ERROR']:
                        if error_info.error_message == "No error found":
                            error_info.error_message = msg['text']
                        else:
                            error_info.error_message += f"\n{msg['text']}"
                
                self.logger.info(f"Found failed keyword: {error_info.failed_keyword}")
                break
        
        # 提取堆栈跟踪信息
        error_info.stack_trace = self._extract_stack_trace(parsed_log)
        
        return error_info
    
    def _extract_stack_trace(self, parsed_log: ParsedLog) -> str:
        """提取堆栈跟踪信息"""
        stack_trace_parts = []
        
        # 从关键字执行记录中构建堆栈跟踪
        for kw_exec in parsed_log.keyword_executions:
            if kw_exec['status'] == 'FAIL':
                trace_line = f"  {kw_exec['name']}"
                if kw_exec.get('arguments'):
                    args_str = ', '.join(kw_exec['arguments'])
                    trace_line += f"({args_str})"
                
                # 添加错误消息
                for msg in kw_exec.get('messages', []):
                    if msg['level'] in ['FAIL', 'ERROR']:
                        trace_line += f"\n    {msg['text']}"
                
                stack_trace_parts.append(trace_line)
        
        return '\n'.join(stack_trace_parts) if stack_trace_parts else ''

    
    def classify_error_type(self, error_info: ErrorInfo) -> ErrorType:
        """分类错误类型"""
        self.logger.info("Classifying error type")
        
        error_message = error_info.error_message.lower()
        
        # 定义错误模式字典
        error_patterns = {
            ErrorType.KEYWORD_ERROR: [
                r'no keyword with name',
                r'keyword .* not found',
                r'unknown keyword',
                r'keyword .* does not exist',
                r'invalid keyword',
            ],
            ErrorType.SYNTAX_ERROR: [
                r'syntax error',
                r'invalid syntax',
                r'parsing failed',
                r'unexpected token',
                r'invalid format',
            ],
            ErrorType.ASSERTION_ERROR: [
                r'assertion failed',
                r'should be equal',
                r'should contain',
                r'should not contain',
                r'expected .* but was',
                r'does not match',
                r'\d+\s*!=\s*\d+',  # Matches "1 != 2"
                r'.+\s*!=\s*.+',    # Matches any inequality
            ],
            ErrorType.API_ERROR: [
                r'connection refused',
                r'http error',
                r'status code',
                r'api error',
                r'request failed',
                r'response error',
            ],
            ErrorType.TIMEOUT_ERROR: [
                r'timeout',
                r'timed out',
                r'time limit exceeded',
                r'wait.*failed',
            ],
            ErrorType.ELEMENT_ERROR: [
                r'element not found',
                r'no element',
                r'locator.*not found',
                r'unable to locate',
                r'element.*does not exist',
            ],
        }
        
        # 使用正则表达式匹配错误类型
        for error_type, patterns in error_patterns.items():
            for pattern in patterns:
                if re.search(pattern, error_message, re.IGNORECASE):
                    self.logger.info(f"Classified as {error_type.value}")
                    return error_type
        
        # 如果无法匹配，返回UNKNOWN_ERROR
        self.logger.warning("Could not classify error type, returning UNKNOWN_ERROR")
        return ErrorType.UNKNOWN_ERROR

    
    def locate_failure_point(self, error_info: ErrorInfo, 
                            robot_script: RobotScript) -> Optional[FailureLocation]:
        """定位失败点"""
        self.logger.info("Locating failure point")
        
        if not error_info.failed_keyword:
            self.logger.warning("No failed keyword to locate")
            return None
        
        # 尝试从脚本内容中查找关键字位置
        script_lines = robot_script.content.split('\n')
        
        for line_num, line in enumerate(script_lines, start=1):
            # 检查行中是否包含失败的关键字
            # 去除前导空格后检查
            stripped_line = line.strip()
            
            # 关键字可能以不同形式出现
            if error_info.failed_keyword in line:
                self.logger.info(f"Found keyword at line {line_num}")
                
                return FailureLocation(
                    line_number=line_num,
                    keyword_name=error_info.failed_keyword,
                    test_case_name=error_info.failed_test
                )
        
        # 如果在脚本中找不到，尝试从RobotScript的test_cases中查找
        for test_case in robot_script.test_cases:
            if test_case.name == error_info.failed_test:
                for step in test_case.steps:
                    if step.keyword == error_info.failed_keyword and step.line_number > 0:
                        self.logger.info(f"Found keyword in test case at line {step.line_number}")
                        
                        return FailureLocation(
                            line_number=step.line_number,
                            keyword_name=error_info.failed_keyword,
                            test_case_name=error_info.failed_test
                        )
        
        # 如果仍然找不到，返回默认位置
        self.logger.warning("Could not locate exact line number")
        return FailureLocation(
            line_number=0,
            keyword_name=error_info.failed_keyword,
            test_case_name=error_info.failed_test
        )

    
    def generate_failure_report(self, error_info: ErrorInfo, error_type: ErrorType,
                               failure_location: Optional[FailureLocation],
                               test_log: TestLog, 
                               robot_script: Optional[RobotScript]) -> FailureReport:
        """生成失败报告"""
        self.logger.info("Generating failure report")
        
        # 基础失败报告
        failure_report = FailureReport(
            error_type=error_type,
            error_message=error_info.error_message,
            stack_trace=error_info.stack_trace,
            failure_line=failure_location.line_number if failure_location else 0,
            failure_keyword=error_info.failed_keyword,
            root_cause="",
            recommended_actions=[]
        )
        
        # 如果有AI客户端，使用AI进行深度分析
        if self.ai_client and robot_script:
            try:
                self.logger.info("Using AI to analyze failure")
                
                # 准备日志内容（限制长度）
                log_content = f"Output XML:\n{test_log.output_xml[:1000]}\n\n"
                if test_log.stderr:
                    log_content += f"Stderr:\n{test_log.stderr[:500]}\n\n"
                if test_log.stdout:
                    log_content += f"Stdout:\n{test_log.stdout[:500]}"
                
                # 调用AI分析
                ai_analysis = self.ai_client.analyze_failure(
                    script=robot_script.content,
                    log=log_content
                )
                
                # 更新失败报告
                if 'root_cause' in ai_analysis:
                    failure_report.root_cause = ai_analysis['root_cause']
                
                if 'recommended_actions' in ai_analysis:
                    failure_report.recommended_actions = ai_analysis['recommended_actions']
                
                # 如果AI提供了更准确的行号，使用AI的结果
                if 'failure_line' in ai_analysis and ai_analysis['failure_line'] > 0:
                    failure_report.failure_line = ai_analysis['failure_line']
                
                # 如果AI提供了更准确的关键字，使用AI的结果
                if 'failure_keyword' in ai_analysis and ai_analysis['failure_keyword']:
                    failure_report.failure_keyword = ai_analysis['failure_keyword']
                
                self.logger.info("AI analysis completed successfully")
                
            except Exception as e:
                self.logger.warning(f"AI analysis failed, using basic analysis: {e}")
                # 使用基础分析作为后备
                failure_report.root_cause = self._generate_basic_root_cause(error_info, error_type)
                failure_report.recommended_actions = self._generate_basic_recommendations(error_type)
        else:
            # 没有AI客户端，使用基础分析
            self.logger.info("No AI client available, using basic analysis")
            failure_report.root_cause = self._generate_basic_root_cause(error_info, error_type)
            failure_report.recommended_actions = self._generate_basic_recommendations(error_type)
        
        return failure_report
    
    def _generate_basic_root_cause(self, error_info: ErrorInfo, error_type: ErrorType) -> str:
        """生成基础根因分析"""
        if error_type == ErrorType.KEYWORD_ERROR:
            return f"关键字 '{error_info.failed_keyword}' 不存在或未正确导入。"
        elif error_type == ErrorType.SYNTAX_ERROR:
            return "脚本存在语法错误，无法正确解析。"
        elif error_type == ErrorType.ASSERTION_ERROR:
            return "断言失败，实际结果与预期结果不匹配。"
        elif error_type == ErrorType.API_ERROR:
            return "API调用失败，可能是网络问题或API端点错误。"
        elif error_type == ErrorType.TIMEOUT_ERROR:
            return "操作超时，可能需要增加等待时间。"
        elif error_type == ErrorType.ELEMENT_ERROR:
            return "无法找到指定的元素，可能是定位器错误或页面未加载完成。"
        else:
            return f"测试失败: {error_info.error_message}"
    
    def _generate_basic_recommendations(self, error_type: ErrorType) -> List[str]:
        """生成基础修复建议"""
        recommendations = {
            ErrorType.KEYWORD_ERROR: [
                "检查关键字名称是否正确",
                "确认关键字库已正确导入",
                "查看可用关键字列表"
            ],
            ErrorType.SYNTAX_ERROR: [
                "检查脚本语法",
                "确认缩进和格式正确",
                "使用Robot Framework语法检查工具"
            ],
            ErrorType.ASSERTION_ERROR: [
                "检查预期结果是否正确",
                "验证实际输出",
                "调整断言条件"
            ],
            ErrorType.API_ERROR: [
                "检查API端点是否正确",
                "验证网络连接",
                "检查API参数和认证信息"
            ],
            ErrorType.TIMEOUT_ERROR: [
                "增加超时时间",
                "检查操作是否能正常完成",
                "优化测试步骤"
            ],
            ErrorType.ELEMENT_ERROR: [
                "检查元素定位器",
                "增加等待时间",
                "确认页面已完全加载"
            ],
            ErrorType.UNKNOWN_ERROR: [
                "查看详细日志",
                "检查测试环境",
                "联系技术支持"
            ]
        }
        
        return recommendations.get(error_type, ["查看详细日志并手动分析"])
