# Design Document

## Overview

本设计文档描述了Robot Test Automation Agent系统的技术架构和实现方案。该系统采用主Agent + 多子Agent的协同架构，实现从手工测试案例到RobotFramework自动化脚本的全流程自动化，包括脚本生成、执行、日志分析和自动修复。

系统核心特点：
- **全流程自动化**：无需人工干预，自动完成测试案例转换、执行、分析和修复
- **模块化设计**：各Agent职责单一，通过标准消息协议通信
- **AI驱动**：集成自定义AI模型API，实现智能脚本生成和修复
- **可扩展性**：支持插件式扩展，易于添加新的Agent类型

## Architecture

### 系统架构图

```mermaid
graph TB
    User[用户/手工测试案例] --> MainAgent[Main Agent<br/>主控调度器]
    
    MainAgent --> ResourceManager[Resource Manager<br/>资源管理器]
    MainAgent --> MessageBus[Message Bus<br/>消息总线]
    
    ResourceManager --> APIDoc[API文档索引]
    ResourceManager --> KeywordLib[关键字库索引]
    ResourceManager --> FileSystem[文件系统]
    
    MessageBus --> ExecutionAgent[Execution Agent<br/>执行代理]
    MessageBus --> LogAnalysisAgent[Log Analysis Agent<br/>日志分析代理]
    MessageBus --> RepairAgent[Repair Agent<br/>修复代理]
    
    ExecutionAgent --> RobotFramework[Robot Framework<br/>运行时]
    LogAnalysisAgent --> AIModel[AI Model API<br/>自定义模型]
    RepairAgent --> AIModel
    
    MainAgent --> ReportGenerator[Report Generator<br/>报告生成器]
    ReportGenerator --> Reports[执行报告<br/>JSON/HTML]
```

### 架构层次

系统采用分层架构设计：

1. **接口层**：接收用户输入的手工测试案例，提供CLI/API接口
2. **协调层**：Main Agent负责任务调度、状态管理和流程编排
3. **服务层**：各子Agent提供专门服务（执行、分析、修复）
4. **资源层**：Resource Manager管理项目资源（API文档、关键字库）
5. **基础设施层**：消息总线、日志系统、文件系统、AI模型接口

## Components and Interfaces

### 1. Main Agent（主控Agent）

**职责**：
- 接收和解析手工测试案例
- 协调各子Agent的工作流程
- 管理测试执行状态和重试逻辑
- 生成最终执行报告

**核心接口**：

```python
class MainAgent:
    def process_manual_test_case(self, test_case: str) -> ExecutionResult:
        """处理手工测试案例的主流程"""
        
    def parse_test_scenario(self, test_case: str) -> TestScenario:
        """解析测试场景，提取测试步骤"""
        
    def generate_robot_script(self, scenario: TestScenario) -> RobotScript:
        """基于场景和资源生成Robot脚本"""
        
    def dispatch_task(self, agent_type: str, task: Task) -> TaskResult:
        """分发任务到指定子Agent"""
        
    def manage_retry_logic(self, execution_result: ExecutionResult) -> bool:
        """管理失败重试逻辑（最多3次）"""
```

**状态机**：

```mermaid
stateDiagram-v2
    [*] --> Parsing: 接收测试案例
    Parsing --> ResourceLoading: 解析完成
    ResourceLoading --> ScriptGeneration: 资源加载完成
    ScriptGeneration --> Execution: 脚本生成完成
    Execution --> Success: 执行成功
    Execution --> Analysis: 执行失败
    Analysis --> Repair: 分析完成
    Repair --> Execution: 修复完成
    Repair --> ManualIntervention: 达到重试上限
    Success --> [*]: 生成报告
    ManualIntervention --> [*]: 人工介入
```

### 2. Resource Manager（资源管理器）

**职责**：
- 扫描和索引项目中的API文档
- 提取和索引RobotFramework关键字库
- 提供资源查询接口
- 缓存资源索引以提高性能

**核心接口**：

```python
class ResourceManager:
    def initialize(self, project_path: str) -> None:
        """初始化资源管理器，扫描项目目录"""
        
    def scan_api_documents(self) -> List[APIDocument]:
        """扫描API文档（JSON/YAML/Markdown）"""
        
    def scan_keyword_libraries(self) -> List[KeywordLibrary]:
        """扫描关键字库（.robot/.py文件）"""
        
    def get_api_by_endpoint(self, endpoint: str) -> Optional[APISpec]:
        """根据端点查询API规格"""
        
    def get_keyword_by_name(self, keyword_name: str) -> Optional[KeywordSpec]:
        """根据名称查询关键字规格"""
        
    def get_all_keywords(self) -> List[KeywordSpec]:
        """获取所有可用关键字"""
```

**数据结构**：

```python
@dataclass
class APIDocument:
    file_path: str
    format: str  # 'json', 'yaml', 'markdown'
    endpoints: List[APISpec]

@dataclass
class APISpec:
    endpoint: str
    method: str
    parameters: List[Parameter]
    response_schema: dict

@dataclass
class KeywordLibrary:
    file_path: str
    library_type: str  # 'robot', 'python'
    keywords: List[KeywordSpec]

@dataclass
class KeywordSpec:
    name: str
    arguments: List[str]
    documentation: str
    source_file: str
```

### 3. Execution Agent（执行Agent）

**职责**：
- 加载和验证Robot脚本
- 执行RobotFramework测试
- 捕获执行日志和结果
- 上报执行状态

**核心接口**：

```python
class ExecutionAgent:
    def execute_task(self, task: ExecutionTask) -> ExecutionResult:
        """执行测试任务的主入口"""
        
    def load_robot_script(self, script_path: str) -> RobotScript:
        """加载Robot脚本文件"""
        
    def validate_syntax(self, script: RobotScript) -> ValidationResult:
        """验证脚本语法"""
        
    def run_robot_test(self, script: RobotScript) -> TestResult:
        """运行Robot测试"""
        
    def capture_logs(self) -> TestLog:
        """捕获执行日志（stdout/stderr/output.xml）"""
```

**执行流程**：

```mermaid
sequenceDiagram
    participant MA as Main Agent
    participant EA as Execution Agent
    participant RF as Robot Framework
    participant FS as File System
    
    MA->>EA: dispatch_task(ExecutionTask)
    EA->>FS: load_robot_script()
    FS-->>EA: RobotScript
    EA->>EA: validate_syntax()
    EA->>RF: robot.run()
    RF->>RF: 执行测试用例
    RF-->>EA: 返回执行结果
    EA->>FS: 读取output.xml/log.html
    EA->>EA: capture_logs()
    EA-->>MA: ExecutionResult + TestLog
```

### 4. Log Analysis Agent（日志分析Agent）

**职责**：
- 解析测试执行日志
- 提取错误信息和堆栈跟踪
- 分类错误类型
- 定位失败的具体位置
- 生成结构化失败报告

**核心接口**：

```python
class LogAnalysisAgent:
    def analyze_task(self, task: AnalysisTask) -> AnalysisResult:
        """分析任务的主入口"""
        
    def parse_robot_log(self, log: TestLog) -> ParsedLog:
        """解析Robot Framework日志"""
        
    def extract_error_info(self, parsed_log: ParsedLog) -> ErrorInfo:
        """提取错误消息和堆栈跟踪"""
        
    def classify_error_type(self, error_info: ErrorInfo) -> ErrorType:
        """分类错误类型"""
        
    def locate_failure_point(self, error_info: ErrorInfo) -> FailureLocation:
        """定位失败的行号和关键字"""
        
    def generate_failure_report(self, analysis: dict) -> FailureReport:
        """生成结构化失败报告"""
```

**错误分类**：

```python
class ErrorType(Enum):
    SYNTAX_ERROR = "syntax_error"          # 语法错误
    KEYWORD_ERROR = "keyword_error"        # 关键字不存在或参数错误
    ASSERTION_ERROR = "assertion_error"    # 断言失败
    API_ERROR = "api_error"                # API调用失败
    TIMEOUT_ERROR = "timeout_error"        # 超时错误
    ELEMENT_ERROR = "element_error"        # 元素定位失败
    UNKNOWN_ERROR = "unknown_error"        # 未知错误

@dataclass
class FailureReport:
    error_type: ErrorType
    error_message: str
    stack_trace: str
    failure_line: int
    failure_keyword: str
    root_cause: str
    recommended_actions: List[str]
```

### 5. Repair Agent（修复Agent）

**职责**：
- 分析失败原因
- 生成修复方案
- 修改Robot脚本
- 验证修复后的脚本

**核心接口**：

```python
class RepairAgent:
    def repair_task(self, task: RepairTask) -> RepairResult:
        """修复任务的主入口"""
        
    def analyze_failure(self, failure_report: FailureReport, 
                       script: RobotScript) -> RepairStrategy:
        """分析失败并制定修复策略"""
        
    def generate_fix(self, strategy: RepairStrategy) -> ScriptPatch:
        """生成脚本修复补丁"""
        
    def apply_patch(self, script: RobotScript, patch: ScriptPatch) -> RobotScript:
        """应用补丁到脚本"""
        
    def validate_fix(self, fixed_script: RobotScript, 
                     resources: ProjectResources) -> ValidationResult:
        """验证修复后的脚本"""
```

**修复策略**：

```python
class RepairStrategy(Enum):
    KEYWORD_REPLACEMENT = "keyword_replacement"    # 替换关键字
    ARGUMENT_CORRECTION = "argument_correction"    # 修正参数
    ASSERTION_UPDATE = "assertion_update"          # 更新断言
    API_ENDPOINT_FIX = "api_endpoint_fix"         # 修复API端点
    TIMEOUT_ADJUSTMENT = "timeout_adjustment"      # 调整超时时间
    ELEMENT_LOCATOR_FIX = "element_locator_fix"   # 修复元素定位器

@dataclass
class ScriptPatch:
    strategy: RepairStrategy
    line_number: int
    old_content: str
    new_content: str
    explanation: str
```

### 6. Message Bus（消息总线）

**职责**：
- 实现Agent间异步通信
- 消息路由和分发
- 任务队列管理
- 支持发布-订阅模式

**核心接口**：

```python
class MessageBus:
    def publish(self, topic: str, message: Message) -> None:
        """发布消息到指定主题"""
        
    def subscribe(self, topic: str, handler: Callable) -> None:
        """订阅主题消息"""
        
    def send_task(self, agent_id: str, task: Task) -> str:
        """发送任务到指定Agent，返回task_id"""
        
    def get_result(self, task_id: str, timeout: int = 30) -> TaskResult:
        """获取任务结果（阻塞等待）"""
        
    def register_agent(self, agent_id: str, agent: BaseAgent) -> None:
        """注册Agent到消息总线"""
```

**消息格式**：

```python
@dataclass
class Message:
    message_id: str
    timestamp: datetime
    sender: str
    receiver: str
    message_type: str
    payload: dict

@dataclass
class Task:
    task_id: str
    task_type: str
    payload: dict
    priority: int = 0

@dataclass
class TaskResult:
    task_id: str
    status: str  # 'success', 'failure', 'error'
    result: dict
    error_message: Optional[str] = None
```

### 7. AI Model Client（AI模型客户端）

**职责**：
- 封装自定义AI模型API调用
- 处理认证和重试逻辑
- 格式化请求和解析响应

**核心接口**：

```python
class AIModelClient:
    def __init__(self, api_url: str, api_key: str):
        """初始化AI模型客户端"""
        
    def chat_completion(self, messages: List[dict], 
                       temperature: float = 0.7,
                       max_tokens: int = 2000) -> str:
        """调用chat completion接口"""
        
    def generate_robot_script(self, scenario: TestScenario, 
                             resources: ProjectResources) -> str:
        """生成Robot脚本"""
        
    def analyze_failure(self, log: TestLog, script: RobotScript) -> FailureReport:
        """分析失败日志"""
        
    def suggest_fix(self, failure_report: FailureReport, 
                   script: RobotScript) -> ScriptPatch:
        """建议修复方案"""
```

**API配置**：

```python
@dataclass
class AIModelConfig:
    api_url: str = "https://ark.cn-beijing.volces.com/v1/chat/completions"
    api_key: str = ""  # 从环境变量或配置文件读取
    model: str = "default"
    timeout: int = 30
    max_retries: int = 3
    retry_delay: float = 1.0  # 指数退避起始延迟
```

## Data Models

### 核心数据模型

```python
@dataclass
class TestScenario:
    """测试场景"""
    scenario_id: str
    title: str
    description: str
    test_steps: List[TestStep]
    expected_results: List[str]

@dataclass
class TestStep:
    """测试步骤"""
    step_number: int
    action: str
    parameters: dict
    expected_result: str

@dataclass
class RobotScript:
    """Robot脚本"""
    file_path: str
    content: str
    test_cases: List[RobotTestCase]
    keywords: List[str]
    variables: dict

@dataclass
class RobotTestCase:
    """Robot测试用例"""
    name: str
    tags: List[str]
    steps: List[RobotStep]

@dataclass
class RobotStep:
    """Robot步骤"""
    keyword: str
    arguments: List[str]
    line_number: int

@dataclass
class TestLog:
    """测试日志"""
    output_xml: str
    log_html: str
    report_html: str
    stdout: str
    stderr: str
    return_code: int

@dataclass
class ExecutionResult:
    """执行结果"""
    test_id: str
    status: str  # 'PASS', 'FAIL', 'ERROR'
    start_time: datetime
    end_time: datetime
    duration: float
    test_log: TestLog
    statistics: dict

@dataclass
class ProjectResources:
    """项目资源"""
    api_documents: List[APIDocument]
    keyword_libraries: List[KeywordLibrary]
    resource_files: List[str]
```

## Error Handling

### 错误处理策略

1. **分层错误处理**：
   - Agent层：捕获并记录Agent内部错误
   - 服务层：处理业务逻辑错误
   - 基础设施层：处理IO、网络等底层错误

2. **重试机制**：
   - AI模型API调用：最多重试3次，指数退避
   - 测试执行失败：最多重试3次（修复后重新执行）
   - 文件操作失败：立即失败，不重试

3. **错误上报**：
   - 所有错误记录到日志系统
   - 关键错误通过消息总线通知Main Agent
   - 达到重试上限后触发人工介入流程

### 异常类型定义

```python
class AgentException(Exception):
    """Agent基础异常"""
    pass

class ResourceNotFoundException(AgentException):
    """资源未找到异常"""
    pass

class ScriptGenerationException(AgentException):
    """脚本生成异常"""
    pass

class ExecutionException(AgentException):
    """执行异常"""
    pass

class AnalysisException(AgentException):
    """分析异常"""
    pass

class RepairException(AgentException):
    """修复异常"""
    pass

class AIModelException(AgentException):
    """AI模型调用异常"""
    pass
```

## Testing Strategy

### 测试层次

1. **单元测试**：
   - 测试各Agent的核心方法
   - 测试Resource Manager的资源扫描和索引
   - 测试AI Model Client的API调用
   - 覆盖率目标：80%

2. **集成测试**：
   - 测试Agent间消息通信
   - 测试完整的执行流程
   - 测试错误处理和重试逻辑

3. **端到端测试**：
   - 使用真实的手工测试案例
   - 验证完整的自动化流程
   - 验证生成的Robot脚本可执行性

### 测试数据准备

```python
# 测试用例示例
SAMPLE_MANUAL_TEST_CASE = """
测试场景：用户登录功能
步骤1：打开登录页面
步骤2：输入用户名 "test_user"
步骤3：输入密码 "test_password"
步骤4：点击登录按钮
预期结果：成功登录并跳转到首页
"""

# Mock API文档
SAMPLE_API_DOC = {
    "endpoint": "/api/login",
    "method": "POST",
    "parameters": [
        {"name": "username", "type": "string", "required": True},
        {"name": "password", "type": "string", "required": True}
    ],
    "response": {
        "success": {"token": "string", "user_id": "int"},
        "error": {"message": "string"}
    }
}

# Mock关键字库
SAMPLE_KEYWORDS = [
    "Open Browser",
    "Input Text",
    "Click Button",
    "Page Should Contain",
    "Close Browser"
]
```

## Configuration

### 系统配置文件

```yaml
# config.yaml
system:
  project_path: "./test_project"
  output_dir: "./output"
  log_level: "INFO"
  max_retry_attempts: 3

ai_model:
  api_url: "https://ark.cn-beijing.volces.com/v1/chat/completions"
  api_key: "${AI_MODEL_API_KEY}"  # 从环境变量读取
  model: "default"
  timeout: 30
  max_retries: 3

resource_manager:
  api_doc_patterns:
    - "**/*.json"
    - "**/*.yaml"
    - "**/api_docs/**/*.md"
  keyword_patterns:
    - "**/*.robot"
    - "**/keywords/**/*.py"
  cache_enabled: true
  cache_ttl: 3600

execution:
  robot_options:
    - "--outputdir"
    - "./output"
    - "--loglevel"
    - "DEBUG"

message_bus:
  type: "in_memory"  # 或 "redis", "rabbitmq"
  queue_size: 100

logging:
  main_agent_log: "./logs/main_agent.log"
  execution_agent_log: "./logs/execution_agent.log"
  analysis_agent_log: "./logs/analysis_agent.log"
  repair_agent_log: "./logs/repair_agent.log"
  rotation: "daily"
  retention_days: 30
```

## Deployment Considerations

### 部署架构

1. **单机部署**：
   - 所有Agent运行在同一进程
   - 使用内存消息总线
   - 适合开发和小规模测试

2. **分布式部署**：
   - 各Agent独立部署为微服务
   - 使用Redis/RabbitMQ作为消息总线
   - 支持水平扩展

### 性能优化

1. **资源索引缓存**：使用LRU缓存减少文件扫描
2. **并行执行**：支持多个测试案例并行处理
3. **异步通信**：Agent间使用异步消息通信
4. **连接池**：AI模型API使用HTTP连接池

### 安全考虑

1. **文件访问控制**：限制文件操作在项目目录内
2. **API认证**：AI模型API使用API Key认证
3. **敏感信息保护**：配置文件中的密钥使用环境变量
4. **日志脱敏**：日志中不记录敏感信息（密码、token等）

## Extension Points

### 插件化扩展

系统支持以下扩展点：

1. **自定义Agent**：
```python
class CustomAgent(BaseAgent):
    def execute_task(self, task: Task) -> TaskResult:
        # 自定义逻辑
        pass

# 注册到系统
message_bus.register_agent("custom_agent", CustomAgent())
```

2. **自定义资源解析器**：
```python
class CustomResourceParser(ResourceParser):
    def parse(self, file_path: str) -> Resource:
        # 自定义解析逻辑
        pass

# 注册解析器
resource_manager.register_parser(".custom", CustomResourceParser())
```

3. **自定义修复策略**：
```python
class CustomRepairStrategy(RepairStrategy):
    def generate_fix(self, failure_report: FailureReport) -> ScriptPatch:
        # 自定义修复逻辑
        pass

# 注册策略
repair_agent.register_strategy("custom_fix", CustomRepairStrategy())
```

## Implementation Roadmap

### Phase 1: 核心框架（2周）
- 实现Main Agent基础框架
- 实现消息总线
- 实现Resource Manager
- 实现配置管理和日志系统

### Phase 2: 基础Agent（3周）
- 实现Execution Agent
- 实现Log Analysis Agent
- 实现Repair Agent
- 集成AI模型API

### Phase 3: 完整流程（2周）
- 实现端到端测试流程
- 实现重试和错误处理逻辑
- 实现报告生成

### Phase 4: 优化和扩展（2周）
- 性能优化
- 添加更多修复策略
- 完善文档和示例
- 支持插件化扩展
