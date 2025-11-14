"""核心数据模型定义"""
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import List, Optional, Dict, Any
from enum import Enum


# ============ 测试场景相关模型 ============

@dataclass
class TestStep:
    """测试步骤"""
    step_number: int
    action: str
    parameters: Dict[str, Any] = field(default_factory=dict)
    expected_result: str = ""
    
    def to_dict(self) -> dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: dict) -> 'TestStep':
        return cls(**data)


@dataclass
class TestScenario:
    """测试场景"""
    scenario_id: str
    title: str
    description: str
    test_steps: List[TestStep] = field(default_factory=list)
    expected_results: List[str] = field(default_factory=list)
    
    def to_dict(self) -> dict:
        data = asdict(self)
        data['test_steps'] = [step.to_dict() for step in self.test_steps]
        return data
    
    @classmethod
    def from_dict(cls, data: dict) -> 'TestScenario':
        steps = [TestStep.from_dict(s) for s in data.get('test_steps', [])]
        return cls(
            scenario_id=data['scenario_id'],
            title=data['title'],
            description=data['description'],
            test_steps=steps,
            expected_results=data.get('expected_results', [])
        )


# ============ Robot脚本相关模型 ============

@dataclass
class RobotStep:
    """Robot步骤"""
    keyword: str
    arguments: List[str] = field(default_factory=list)
    line_number: int = 0
    
    def to_dict(self) -> dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: dict) -> 'RobotStep':
        return cls(**data)


@dataclass
class RobotTestCase:
    """Robot测试用例"""
    name: str
    tags: List[str] = field(default_factory=list)
    steps: List[RobotStep] = field(default_factory=list)
    
    def to_dict(self) -> dict:
        data = asdict(self)
        data['steps'] = [step.to_dict() for step in self.steps]
        return data
    
    @classmethod
    def from_dict(cls, data: dict) -> 'RobotTestCase':
        steps = [RobotStep.from_dict(s) for s in data.get('steps', [])]
        return cls(
            name=data['name'],
            tags=data.get('tags', []),
            steps=steps
        )


@dataclass
class RobotScript:
    """Robot脚本"""
    file_path: str
    content: str
    test_cases: List[RobotTestCase] = field(default_factory=list)
    keywords: List[str] = field(default_factory=list)
    variables: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> dict:
        data = asdict(self)
        data['test_cases'] = [tc.to_dict() for tc in self.test_cases]
        return data
    
    @classmethod
    def from_dict(cls, data: dict) -> 'RobotScript':
        test_cases = [RobotTestCase.from_dict(tc) for tc in data.get('test_cases', [])]
        return cls(
            file_path=data['file_path'],
            content=data['content'],
            test_cases=test_cases,
            keywords=data.get('keywords', []),
            variables=data.get('variables', {})
        )


# ============ 验证结果模型 ============

@dataclass
class ValidationResult:
    """验证结果"""
    is_valid: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    
    def to_dict(self) -> dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: dict) -> 'ValidationResult':
        return cls(
            is_valid=data['is_valid'],
            errors=data.get('errors', []),
            warnings=data.get('warnings', [])
        )


# ============ 测试日志和执行结果模型 ============

@dataclass
class TestLog:
    """测试日志"""
    output_xml: str = ""
    log_html: str = ""
    report_html: str = ""
    stdout: str = ""
    stderr: str = ""
    return_code: int = 0
    
    def to_dict(self) -> dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: dict) -> 'TestLog':
        return cls(**data)


@dataclass
class ExecutionResult:
    """执行结果"""
    test_id: str
    status: str  # 'PASS', 'FAIL', 'ERROR'
    start_time: datetime
    end_time: datetime
    duration: float
    test_log: TestLog
    statistics: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> dict:
        data = asdict(self)
        data['start_time'] = self.start_time.isoformat()
        data['end_time'] = self.end_time.isoformat()
        data['test_log'] = self.test_log.to_dict()
        return data
    
    @classmethod
    def from_dict(cls, data: dict) -> 'ExecutionResult':
        return cls(
            test_id=data['test_id'],
            status=data['status'],
            start_time=datetime.fromisoformat(data['start_time']),
            end_time=datetime.fromisoformat(data['end_time']),
            duration=data['duration'],
            test_log=TestLog.from_dict(data['test_log']),
            statistics=data.get('statistics', {})
        )


# ============ API文档和关键字库模型 ============

@dataclass
class Parameter:
    """参数定义"""
    name: str
    type: str
    required: bool = False
    description: str = ""
    
    def to_dict(self) -> dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: dict) -> 'Parameter':
        return cls(**data)


@dataclass
class APISpec:
    """API规格"""
    endpoint: str
    method: str
    parameters: List[Parameter] = field(default_factory=list)
    response_schema: Dict[str, Any] = field(default_factory=dict)
    description: str = ""
    
    def to_dict(self) -> dict:
        data = asdict(self)
        data['parameters'] = [p.to_dict() for p in self.parameters]
        return data
    
    @classmethod
    def from_dict(cls, data: dict) -> 'APISpec':
        params = [Parameter.from_dict(p) for p in data.get('parameters', [])]
        return cls(
            endpoint=data['endpoint'],
            method=data['method'],
            parameters=params,
            response_schema=data.get('response_schema', {}),
            description=data.get('description', '')
        )


@dataclass
class APIDocument:
    """API文档"""
    file_path: str
    format: str  # 'json', 'yaml', 'markdown'
    endpoints: List[APISpec] = field(default_factory=list)
    
    def to_dict(self) -> dict:
        data = asdict(self)
        data['endpoints'] = [ep.to_dict() for ep in self.endpoints]
        return data
    
    @classmethod
    def from_dict(cls, data: dict) -> 'APIDocument':
        endpoints = [APISpec.from_dict(ep) for ep in data.get('endpoints', [])]
        return cls(
            file_path=data['file_path'],
            format=data['format'],
            endpoints=endpoints
        )


@dataclass
class KeywordSpec:
    """关键字规格"""
    name: str
    arguments: List[str] = field(default_factory=list)
    documentation: str = ""
    source_file: str = ""
    
    def to_dict(self) -> dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: dict) -> 'KeywordSpec':
        return cls(**data)


@dataclass
class KeywordLibrary:
    """关键字库"""
    file_path: str
    library_type: str  # 'robot', 'python'
    keywords: List[KeywordSpec] = field(default_factory=list)
    
    def to_dict(self) -> dict:
        data = asdict(self)
        data['keywords'] = [kw.to_dict() for kw in self.keywords]
        return data
    
    @classmethod
    def from_dict(cls, data: dict) -> 'KeywordLibrary':
        keywords = [KeywordSpec.from_dict(kw) for kw in data.get('keywords', [])]
        return cls(
            file_path=data['file_path'],
            library_type=data['library_type'],
            keywords=keywords
        )


# ============ 消息和任务模型 ============

@dataclass
class Message:
    """消息"""
    message_id: str
    timestamp: datetime
    sender: str
    receiver: str
    message_type: str
    payload: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> dict:
        data = asdict(self)
        data['timestamp'] = self.timestamp.isoformat()
        return data
    
    @classmethod
    def from_dict(cls, data: dict) -> 'Message':
        return cls(
            message_id=data['message_id'],
            timestamp=datetime.fromisoformat(data['timestamp']),
            sender=data['sender'],
            receiver=data['receiver'],
            message_type=data['message_type'],
            payload=data.get('payload', {})
        )


@dataclass
class Task:
    """任务"""
    task_id: str
    task_type: str
    payload: Dict[str, Any] = field(default_factory=dict)
    priority: int = 0
    
    def to_dict(self) -> dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: dict) -> 'Task':
        return cls(**data)


@dataclass
class TaskResult:
    """任务结果"""
    task_id: str
    status: str  # 'success', 'failure', 'error'
    result: Dict[str, Any] = field(default_factory=dict)
    error_message: Optional[str] = None
    
    def to_dict(self) -> dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: dict) -> 'TaskResult':
        return cls(**data)


# ============ 失败分析和修复模型 ============

class ErrorType(Enum):
    """错误类型"""
    SYNTAX_ERROR = "syntax_error"
    KEYWORD_ERROR = "keyword_error"
    ASSERTION_ERROR = "assertion_error"
    API_ERROR = "api_error"
    TIMEOUT_ERROR = "timeout_error"
    ELEMENT_ERROR = "element_error"
    UNKNOWN_ERROR = "unknown_error"


@dataclass
class FailureReport:
    """失败报告"""
    error_type: ErrorType
    error_message: str
    stack_trace: str = ""
    failure_line: int = 0
    failure_keyword: str = ""
    root_cause: str = ""
    recommended_actions: List[str] = field(default_factory=list)
    
    def to_dict(self) -> dict:
        data = asdict(self)
        data['error_type'] = self.error_type.value
        return data
    
    @classmethod
    def from_dict(cls, data: dict) -> 'FailureReport':
        error_type = ErrorType(data['error_type']) if isinstance(data['error_type'], str) else data['error_type']
        return cls(
            error_type=error_type,
            error_message=data['error_message'],
            stack_trace=data.get('stack_trace', ''),
            failure_line=data.get('failure_line', 0),
            failure_keyword=data.get('failure_keyword', ''),
            root_cause=data.get('root_cause', ''),
            recommended_actions=data.get('recommended_actions', [])
        )


class RepairStrategy(Enum):
    """修复策略"""
    KEYWORD_REPLACEMENT = "keyword_replacement"
    ARGUMENT_CORRECTION = "argument_correction"
    ASSERTION_UPDATE = "assertion_update"
    API_ENDPOINT_FIX = "api_endpoint_fix"
    TIMEOUT_ADJUSTMENT = "timeout_adjustment"
    ELEMENT_LOCATOR_FIX = "element_locator_fix"


@dataclass
class ScriptPatch:
    """脚本补丁"""
    strategy: RepairStrategy
    line_number: int
    old_content: str
    new_content: str
    explanation: str = ""
    
    def to_dict(self) -> dict:
        data = asdict(self)
        data['strategy'] = self.strategy.value
        return data
    
    @classmethod
    def from_dict(cls, data: dict) -> 'ScriptPatch':
        strategy = RepairStrategy(data['strategy']) if isinstance(data['strategy'], str) else data['strategy']
        return cls(
            strategy=strategy,
            line_number=data['line_number'],
            old_content=data['old_content'],
            new_content=data['new_content'],
            explanation=data.get('explanation', '')
        )
