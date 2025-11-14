"""测试插件系统"""
import pytest
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.core.plugin_system import (
    PluginRegistry, PluginLoader, AgentPlugin, ResourceParserPlugin, RepairStrategyPlugin
)
from src.core.models import Task, TaskResult, FailureReport, ErrorType, ScriptPatch, RepairStrategy


class TestAgentPlugin(AgentPlugin):
    """测试用Agent插件"""
    
    @property
    def plugin_name(self) -> str:
        return "Test Agent"
    
    @property
    def plugin_version(self) -> str:
        return "1.0.0"
    
    def execute_task(self, task: Task) -> TaskResult:
        return TaskResult(
            task_id=task.task_id,
            status='success',
            result={'test': 'passed'}
        )


class TestParserPlugin(ResourceParserPlugin):
    """测试用解析器插件"""
    
    @property
    def plugin_name(self) -> str:
        return "Test Parser"
    
    @property
    def plugin_version(self) -> str:
        return "1.0.0"
    
    @property
    def supported_extensions(self) -> list:
        return ['.test']
    
    def parse_api_document(self, file_path: str) -> list:
        return []
    
    def parse_keyword_library(self, file_path: str) -> list:
        return []


class TestStrategyPlugin(RepairStrategyPlugin):
    """测试用修复策略插件"""
    
    @property
    def plugin_name(self) -> str:
        return "Test Strategy"
    
    @property
    def plugin_version(self) -> str:
        return "1.0.0"
    
    @property
    def strategy_name(self) -> str:
        return "test_strategy"
    
    def can_handle(self, failure_report: FailureReport) -> bool:
        return failure_report.error_type == ErrorType.SYNTAX_ERROR
    
    def generate_fix(self, failure_report: FailureReport, script_content: str,
                    available_keywords: list, available_apis: list) -> ScriptPatch:
        return ScriptPatch(
            strategy=RepairStrategy.KEYWORD_REPLACEMENT,
            line_number=1,
            old_content='old',
            new_content='new',
            explanation='test fix'
        )


def test_plugin_registry():
    """测试插件注册表"""
    registry = PluginRegistry()
    
    # 注册Agent插件
    agent = TestAgentPlugin()
    registry.register_agent('test_agent', agent)
    
    # 验证注册
    assert registry.get_agent('test_agent') is not None
    assert len(registry.list_agents()) == 1
    
    # 注册解析器插件
    parser = TestParserPlugin()
    registry.register_parser('test_parser', parser)
    
    # 验证注册
    assert registry.get_parser('test_parser') is not None
    assert registry.get_parser_by_extension('.test') is not None
    assert len(registry.list_parsers()) == 1
    
    # 注册策略插件
    strategy = TestStrategyPlugin()
    registry.register_strategy('test_strategy', strategy)
    
    # 验证注册
    assert registry.get_strategy('test_strategy') is not None
    assert len(registry.list_strategies()) == 1


def test_agent_plugin_execution():
    """测试Agent插件执行"""
    registry = PluginRegistry()
    agent = TestAgentPlugin()
    registry.register_agent('test_agent', agent)
    
    # 创建任务
    task = Task(
        task_id='test_001',
        task_type='test',
        payload={'data': 'test'}
    )
    
    # 执行任务
    retrieved_agent = registry.get_agent('test_agent')
    result = retrieved_agent.execute_task(task)
    
    assert result.status == 'success'
    assert result.result['test'] == 'passed'


def test_strategy_plugin_matching():
    """测试修复策略插件匹配"""
    registry = PluginRegistry()
    strategy = TestStrategyPlugin()
    registry.register_strategy('test_strategy', strategy)
    
    # 创建失败报告
    failure_report = FailureReport(
        error_type=ErrorType.SYNTAX_ERROR,
        error_message='Syntax error',
        stack_trace='',
        failure_line=10,
        failure_keyword='',
        root_cause='Test error',
        recommended_actions=[]
    )
    
    # 查找匹配的策略
    matched_strategy = registry.get_strategy_for_failure(failure_report)
    
    assert matched_strategy is not None
    assert matched_strategy.strategy_name == 'test_strategy'


def test_plugin_unregister():
    """测试插件注销"""
    registry = PluginRegistry()
    
    # 注册插件
    agent = TestAgentPlugin()
    registry.register_agent('test_agent', agent)
    assert len(registry.list_agents()) == 1
    
    # 注销插件
    result = registry.unregister_agent('test_agent')
    assert result is True
    assert len(registry.list_agents()) == 0
    
    # 尝试注销不存在的插件
    result = registry.unregister_agent('nonexistent')
    assert result is False


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
