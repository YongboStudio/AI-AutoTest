"""Repair Agent - 修复Agent"""
import os
import shutil
import re
from typing import Optional, List, Dict, Any
from pathlib import Path

from .base_agent import BaseAgent
from ..core.models import (
    Task, TaskResult, FailureReport, RobotScript,
    RepairStrategy, ScriptPatch, ValidationResult, ErrorType
)
from ..core.ai_client import AIModelClient
from ..core.resource_manager import ResourceManager


class RepairAgent(BaseAgent):
    """修复Agent"""
    
    def __init__(self, agent_id: str = "repair_agent",
                 ai_client: Optional[AIModelClient] = None,
                 resource_manager: Optional[ResourceManager] = None,
                 log_file: Optional[str] = None):
        super().__init__(agent_id, log_file)
        self.ai_client = ai_client
        self.resource_manager = resource_manager
        
        # 错误类型到修复策略的映射
        self.error_strategy_map = {
            ErrorType.KEYWORD_ERROR: RepairStrategy.KEYWORD_REPLACEMENT,
            ErrorType.SYNTAX_ERROR: RepairStrategy.KEYWORD_REPLACEMENT,
            ErrorType.ASSERTION_ERROR: RepairStrategy.ASSERTION_UPDATE,
            ErrorType.API_ERROR: RepairStrategy.API_ENDPOINT_FIX,
            ErrorType.TIMEOUT_ERROR: RepairStrategy.TIMEOUT_ADJUSTMENT,
            ErrorType.ELEMENT_ERROR: RepairStrategy.ELEMENT_LOCATOR_FIX,
            ErrorType.UNKNOWN_ERROR: RepairStrategy.KEYWORD_REPLACEMENT
        }
    
    def execute_task(self, task: Task) -> TaskResult:
        """执行修复任务"""
        try:
            self.logger.info(f"Starting repair task {task.task_id}")
            
            # 从payload中提取参数
            failure_report_data = task.payload.get('failure_report')
            script_path = task.payload.get('script_path')
            
            if not failure_report_data:
                raise ValueError("failure_report is required in task payload")
            if not script_path:
                raise ValueError("script_path is required in task payload")
            
            # 转换为FailureReport对象
            if isinstance(failure_report_data, dict):
                failure_report = FailureReport.from_dict(failure_report_data)
            else:
                failure_report = failure_report_data
            
            # 步骤1: 分析失败
            self.logger.info("Step 1: Analyzing failure")
            repair_strategy = self.analyze_failure(failure_report, script_path)
            
            # 步骤2: 读取当前脚本
            robot_script = self._load_robot_script(script_path)
            
            # 步骤3: 生成修复方案
            self.logger.info("Step 2: Generating fix")
            script_patch = self.generate_fix(failure_report, robot_script, repair_strategy)
            
            # 步骤4: 应用补丁
            self.logger.info("Step 3: Applying patch")
            self.apply_patch(script_path, script_patch)
            
            # 步骤5: 验证修复
            self.logger.info("Step 4: Validating fix")
            validation_result = self.validate_fix(script_path, self.resource_manager)
            
            self.logger.info(f"Repair task completed. Validation: {validation_result.is_valid}")
            
            return TaskResult(
                task_id=task.task_id,
                status='success' if validation_result.is_valid else 'failure',
                result={
                    'repair_strategy': repair_strategy.value,
                    'script_patch': script_patch.to_dict(),
                    'validation_result': validation_result.to_dict()
                }
            )
            
        except Exception as e:
            self._log_error(e, "execute_task")
            return TaskResult(
                task_id=task.task_id,
                status='error',
                error_message=str(e)
            )
    
    def analyze_failure(self, failure_report: FailureReport, script_path: str) -> RepairStrategy:
        """分析失败并确定修复策略
        
        Args:
            failure_report: 失败报告
            script_path: 脚本路径
            
        Returns:
            RepairStrategy: 修复策略
        """
        self.logger.info(f"Analyzing failure for error type: {failure_report.error_type.value}")
        
        # 验证脚本文件存在
        if not os.path.exists(script_path):
            raise FileNotFoundError(f"Script file not found: {script_path}")
        
        # 读取当前脚本内容（用于日志记录）
        with open(script_path, 'r', encoding='utf-8') as f:
            script_content = f.read()
            self.logger.debug(f"Script length: {len(script_content)} characters")
        
        # 根据错误类型确定修复策略
        repair_strategy = self.error_strategy_map.get(
            failure_report.error_type,
            RepairStrategy.KEYWORD_REPLACEMENT
        )
        
        self.logger.info(f"Selected repair strategy: {repair_strategy.value}")
        
        return repair_strategy

    
    def _load_robot_script(self, script_path: str) -> RobotScript:
        """加载Robot脚本"""
        with open(script_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        return RobotScript(
            file_path=script_path,
            content=content
        )
    
    def generate_fix(self, failure_report: FailureReport, 
                    robot_script: RobotScript,
                    repair_strategy: RepairStrategy) -> ScriptPatch:
        """生成修复方案
        
        Args:
            failure_report: 失败报告
            robot_script: Robot脚本
            repair_strategy: 修复策略
            
        Returns:
            ScriptPatch: 脚本补丁
        """
        self.logger.info(f"Generating fix with strategy: {repair_strategy.value}")
        
        # 如果有AI客户端，使用AI生成修复方案
        if self.ai_client:
            try:
                self.logger.info("Using AI to suggest fix")
                
                # 获取可用资源
                keywords = []
                api_endpoints = []
                
                if self.resource_manager:
                    all_keywords = self.resource_manager.get_all_keywords()
                    keywords = [kw.name for kw in all_keywords]
                    
                    # 获取API端点
                    for api_doc in self.resource_manager.api_documents:
                        for endpoint in api_doc.endpoints:
                            api_endpoints.append(f"{endpoint.method} {endpoint.endpoint}")
                
                # 调用AI生成修复建议
                ai_suggestion = self.ai_client.suggest_fix(
                    failure_report=failure_report.to_dict(),
                    script=robot_script.content,
                    keywords=keywords,
                    api_endpoints=api_endpoints
                )
                
                # 解析AI返回的修复建议
                strategy_str = ai_suggestion.get('strategy', repair_strategy.value)
                try:
                    strategy = RepairStrategy(strategy_str)
                except ValueError:
                    strategy = repair_strategy
                
                script_patch = ScriptPatch(
                    strategy=strategy,
                    line_number=ai_suggestion.get('line_number', failure_report.failure_line),
                    old_content=ai_suggestion.get('old_content', ''),
                    new_content=ai_suggestion.get('new_content', ''),
                    explanation=ai_suggestion.get('explanation', '')
                )
                
                self.logger.info(f"AI generated fix for line {script_patch.line_number}")
                return script_patch
                
            except Exception as e:
                self.logger.warning(f"AI fix generation failed, using fallback: {e}")
                # 使用后备方案
                return self._generate_fallback_fix(failure_report, robot_script, repair_strategy)
        else:
            # 没有AI客户端，使用后备方案
            self.logger.info("No AI client available, using fallback fix generation")
            return self._generate_fallback_fix(failure_report, robot_script, repair_strategy)
    
    def _generate_fallback_fix(self, failure_report: FailureReport,
                               robot_script: RobotScript,
                               repair_strategy: RepairStrategy) -> ScriptPatch:
        """生成后备修复方案（不使用AI）"""
        self.logger.info("Generating fallback fix")
        
        script_lines = robot_script.content.split('\n')
        line_number = failure_report.failure_line
        
        # 确保行号有效
        if line_number <= 0 or line_number > len(script_lines):
            # 尝试查找失败关键字的位置
            for i, line in enumerate(script_lines, start=1):
                if failure_report.failure_keyword in line:
                    line_number = i
                    break
            
            if line_number <= 0 or line_number > len(script_lines):
                line_number = 1
        
        # 如果失败关键字存在，尝试找到包含它的行
        if failure_report.failure_keyword:
            for i, line in enumerate(script_lines, start=1):
                if failure_report.failure_keyword in line:
                    line_number = i
                    self.logger.info(f"Found failure keyword at line {line_number}")
                    break
        
        old_content = script_lines[line_number - 1] if line_number <= len(script_lines) else ""
        
        # 根据策略生成新内容
        new_content = old_content
        explanation = ""
        
        if repair_strategy == RepairStrategy.KEYWORD_REPLACEMENT:
            # 尝试替换关键字
            if failure_report.failure_keyword:
                # 简单的关键字替换逻辑
                new_content = old_content.replace(failure_report.failure_keyword, "Log    Keyword needs to be fixed")
                explanation = f"Replaced keyword '{failure_report.failure_keyword}' with placeholder"
            else:
                new_content = "    Log    Fix needed: " + failure_report.error_message[:50]
                explanation = "Added log statement for manual fix"
        
        elif repair_strategy == RepairStrategy.ASSERTION_UPDATE:
            # 更新断言
            new_content = old_content.replace("Should Be Equal", "Should Contain")
            explanation = "Changed assertion type"
        
        elif repair_strategy == RepairStrategy.TIMEOUT_ADJUSTMENT:
            # 增加超时时间
            timeout_match = re.search(r'timeout=(\d+)', old_content)
            if timeout_match:
                old_timeout = int(timeout_match.group(1))
                new_timeout = old_timeout * 2
                new_content = old_content.replace(f"timeout={old_timeout}", f"timeout={new_timeout}")
                explanation = f"Increased timeout from {old_timeout} to {new_timeout}"
            else:
                new_content = old_content + "    timeout=30s"
                explanation = "Added timeout parameter"
        
        else:
            # 默认：添加注释
            new_content = f"    # TODO: Fix {repair_strategy.value}\n{old_content}"
            explanation = f"Added TODO comment for {repair_strategy.value}"
        
        return ScriptPatch(
            strategy=repair_strategy,
            line_number=line_number,
            old_content=old_content,
            new_content=new_content,
            explanation=explanation
        )
    
    def apply_patch(self, script_path: str, script_patch: ScriptPatch) -> None:
        """应用脚本补丁
        
        Args:
            script_path: 脚本路径
            script_patch: 脚本补丁
        """
        self.logger.info(f"Applying patch to {script_path} at line {script_patch.line_number}")
        
        # 创建备份文件
        backup_path = script_path + ".backup"
        try:
            shutil.copy2(script_path, backup_path)
            self.logger.info(f"Created backup at {backup_path}")
        except Exception as e:
            self.logger.warning(f"Failed to create backup: {e}")
        
        # 读取原始脚本
        with open(script_path, 'r', encoding='utf-8') as f:
            script_lines = f.readlines()
        
        # 确保行号有效
        if script_patch.line_number <= 0 or script_patch.line_number > len(script_lines):
            raise ValueError(f"Invalid line number: {script_patch.line_number}")
        
        # 替换指定行
        line_index = script_patch.line_number - 1
        
        # 保留原始行的换行符
        if script_lines[line_index].endswith('\n'):
            new_line = script_patch.new_content + '\n'
        else:
            new_line = script_patch.new_content
        
        script_lines[line_index] = new_line
        
        # 写回修改后的脚本
        with open(script_path, 'w', encoding='utf-8') as f:
            f.writelines(script_lines)
        
        self.logger.info(f"Patch applied successfully. Old: '{script_patch.old_content.strip()}' -> New: '{script_patch.new_content.strip()}'")
    
    def validate_fix(self, fixed_script_path: str, 
                    resource_manager: Optional[ResourceManager]) -> ValidationResult:
        """验证修复后的脚本
        
        Args:
            fixed_script_path: 修复后的脚本路径
            resource_manager: 资源管理器
            
        Returns:
            ValidationResult: 验证结果
        """
        self.logger.info(f"Validating fixed script: {fixed_script_path}")
        
        errors = []
        warnings = []
        
        # 验证文件存在
        if not os.path.exists(fixed_script_path):
            errors.append(f"Script file not found: {fixed_script_path}")
            return ValidationResult(is_valid=False, errors=errors)
        
        # 读取脚本内容
        with open(fixed_script_path, 'r', encoding='utf-8') as f:
            script_content = f.read()
        
        # 1. 使用robot.parsing验证语法
        try:
            from robot.parsing import get_model
            
            model = get_model(fixed_script_path)
            self.logger.info("Script syntax is valid")
            
        except Exception as e:
            error_msg = f"Syntax validation failed: {str(e)}"
            self.logger.error(error_msg)
            errors.append(error_msg)
            # 语法错误是致命的，直接返回
            return ValidationResult(is_valid=False, errors=errors, warnings=warnings)
        
        # 2. 提取脚本中使用的关键字
        keywords_used = self._extract_keywords_from_script(script_content)
        self.logger.info(f"Found {len(keywords_used)} keywords in script")
        
        # 3. 验证关键字存在（如果有resource_manager）
        if resource_manager:
            for keyword in keywords_used:
                keyword_spec = resource_manager.get_keyword_by_name(keyword)
                if not keyword_spec:
                    # 检查是否是内置关键字
                    if not self._is_builtin_keyword(keyword):
                        warning_msg = f"Keyword not found in libraries: {keyword}"
                        self.logger.warning(warning_msg)
                        warnings.append(warning_msg)
        
        # 4. 提取API端点并验证（如果有resource_manager）
        if resource_manager:
            api_endpoints = self._extract_api_endpoints(script_content)
            self.logger.info(f"Found {len(api_endpoints)} API endpoints in script")
            
            for endpoint, method in api_endpoints:
                api_spec = resource_manager.get_api_by_endpoint(endpoint, method)
                if not api_spec:
                    warning_msg = f"API endpoint not found: {method} {endpoint}"
                    self.logger.warning(warning_msg)
                    warnings.append(warning_msg)
        
        # 判断是否有效
        is_valid = len(errors) == 0
        
        self.logger.info(f"Validation completed. Valid: {is_valid}, Errors: {len(errors)}, Warnings: {len(warnings)}")
        
        return ValidationResult(
            is_valid=is_valid,
            errors=errors,
            warnings=warnings
        )
    
    def _extract_keywords_from_script(self, script_content: str) -> List[str]:
        """从脚本中提取关键字"""
        keywords = []
        
        # 简单的关键字提取逻辑
        # 在*** Test Cases ***部分，每行开头的非空格内容可能是关键字
        in_test_cases = False
        
        for line in script_content.split('\n'):
            stripped = line.strip()
            
            if '*** Test Cases ***' in line:
                in_test_cases = True
                continue
            
            if in_test_cases and stripped.startswith('***'):
                in_test_cases = False
                continue
            
            if in_test_cases and stripped and not stripped.startswith('#'):
                # 如果行以空格开头，可能是关键字调用
                if line.startswith('    ') or line.startswith('\t'):
                    # 提取第一个单词作为关键字
                    parts = stripped.split()
                    if parts:
                        keyword = parts[0]
                        if keyword not in keywords:
                            keywords.append(keyword)
        
        return keywords
    
    def _is_builtin_keyword(self, keyword: str) -> bool:
        """检查是否是内置关键字"""
        builtin_keywords = [
            'Log', 'Set Variable', 'Should Be Equal', 'Should Contain',
            'Should Not Contain', 'Should Be True', 'Should Be False',
            'Sleep', 'Wait Until Keyword Succeeds', 'Run Keyword If',
            'Run Keyword Unless', 'Run Keywords', 'Comment', 'No Operation',
            'Pass Execution', 'Fail', 'Fatal Error', 'Set Test Variable',
            'Set Suite Variable', 'Set Global Variable', 'Get Variable Value',
            'Variable Should Exist', 'Variable Should Not Exist', 'Get Length',
            'Should Be Empty', 'Should Not Be Empty', 'Length Should Be',
            'Should Match', 'Should Not Match', 'Should Match Regexp',
            'Should Not Match Regexp', 'Get Time', 'Convert To Integer',
            'Convert To Number', 'Convert To String', 'Convert To Boolean',
            'Create List', 'Create Dictionary', 'Append To List', 'Get From List',
            'Set To Dictionary', 'Get From Dictionary', 'Remove From Dictionary'
        ]
        
        return keyword in builtin_keywords
    
    def _extract_api_endpoints(self, script_content: str) -> List[tuple]:
        """从脚本中提取API端点
        
        Returns:
            List[tuple]: (endpoint, method)的列表
        """
        endpoints = []
        
        # 使用正则表达式查找API调用
        # 常见模式: GET /api/users, POST /api/login等
        patterns = [
            r'(GET|POST|PUT|DELETE|PATCH)\s+(/[^\s]+)',
            r'endpoint[=\s]+([\'"])(/[^\'"]+)\1',
            r'url[=\s]+([\'"])([^\'"]*?/api/[^\'"]+)\1'
        ]
        
        for pattern in patterns:
            matches = re.finditer(pattern, script_content, re.IGNORECASE)
            for match in matches:
                if len(match.groups()) >= 2:
                    if pattern.startswith(r'(GET|POST'):
                        method = match.group(1).upper()
                        endpoint = match.group(2)
                    else:
                        method = 'GET'  # 默认方法
                        endpoint = match.group(2) if len(match.groups()) == 2 else match.group(1)
                    
                    endpoints.append((endpoint, method))
        
        return endpoints
