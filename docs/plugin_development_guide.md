# Plugin Development Guide

## 概述

Robot Test Automation Agent系统支持通过插件机制扩展功能。您可以开发以下三种类型的插件：

1. **Agent插件** - 添加新的Agent类型来处理特定任务
2. **资源解析器插件** - 支持新的API文档或关键字库格式
3. **修复策略插件** - 实现自定义的测试脚本修复策略

## 插件系统架构

### 核心组件

- `PluginBase` - 所有插件的基类
- `AgentPlugin` - Agent插件接口
- `ResourceParserPlugin` - 资源解析器插件接口
- `RepairStrategyPlugin` - 修复策略插件接口
- `PluginRegistry` - 插件注册表，管理所有已注册的插件
- `PluginLoader` - 插件加载器，从文件系统加载插件

### 插件生命周期

1. **开发** - 创建插件类，继承相应的插件接口
2. **加载** - 使用PluginLoader从文件加载插件
3. **注册** - 将插件注册到PluginRegistry
4. **使用** - 系统在运行时调用插件功能
5. **注销** - 可选，从注册表移除插件

## 开发Agent插件

### 接口定义

```python
from src.core.plugin_system import AgentPlugin
from src.core.models import Task, TaskResult

class MyAgentPlugin(AgentPlugin):
    @property
    def plugin_name(self) -> str:
        return "My Custom Agent"
    
    @property
    def plugin_version(self) -> str:
        return "1.0.0"
    
    @property
    def plugin_description(self) -> str:
        return "Description of what this agent does"
    
    def execute_task(self, task: Task) -> TaskResult:
        # 实现任务执行逻辑
        pass
```

### 必须实现的方法

- `plugin_name` - 插件名称
- `plugin_version` - 插件版本
- `execute_task(task)` - 执行任务的核心方法

### 示例：日志清理Agent

```python
from src.core.plugin_system import AgentPlugin
from src.core.models import Task, TaskResult
import os
import glob

class LogCleanupAgent(AgentPlugin):
    """清理旧日志文件的Agent"""
    
    @property
    def plugin_name(self) -> str:
        return "Log Cleanup Agent"
    
    @property
    def plugin_version(self) -> str:
        return "1.0.0"
    
    @property
    def plugin_description(self) -> str:
        return "Cleans up old log files to save disk space"
    
    def execute_task(self, task: Task) -> TaskResult:
        log_dir = task.payload.get('log_directory', './logs')
        days_old = task.payload.get('days_old', 7)
        
        try:
            # 查找旧日志文件
            import time
            current_time = time.time()
            deleted_count = 0
            
            for log_file in glob.glob(f"{log_dir}/*.log"):
                file_age = current_time - os.path.getmtime(log_file)
                if file_age > days_old * 86400:  # 转换为秒
                    os.remove(log_file)
                    deleted_count += 1
            
            return TaskResult(
                task_id=task.task_id,
                status='success',
                result={
                    'deleted_files': deleted_count,
                    'message': f'Deleted {deleted_count} old log files'
                }
            )
        except Exception as e:
            return TaskResult(
                task_id=task.task_id,
                status='error',
                error_message=str(e)
            )
```

## 开发资源解析器插件

### 接口定义

```python
from src.core.plugin_system import ResourceParserPlugin
from src.core.models import APISpec, KeywordSpec
from typing import List

class MyParserPlugin(ResourceParserPlugin):
    @property
    def plugin_name(self) -> str:
        return "My Custom Parser"
    
    @property
    def plugin_version(self) -> str:
        return "1.0.0"
    
    @property
    def supported_extensions(self) -> List[str]:
        return ['.custom', '.myformat']
    
    def parse_api_document(self, file_path: str) -> List[APISpec]:
        # 解析API文档
        pass
    
    def parse_keyword_library(self, file_path: str) -> List[KeywordSpec]:
        # 解析关键字库
        pass
```

### 必须实现的方法

- `plugin_name` - 插件名称
- `plugin_version` - 插件版本
- `supported_extensions` - 支持的文件扩展名列表
- `parse_api_document(file_path)` - 解析API文档
- `parse_keyword_library(file_path)` - 解析关键字库

### 示例：Swagger解析器

```python
from src.core.plugin_system import ResourceParserPlugin
from src.core.models import APISpec, Parameter, KeywordSpec
from typing import List
import yaml

class SwaggerParserPlugin(ResourceParserPlugin):
    """解析Swagger/OpenAPI格式的API文档"""
    
    @property
    def plugin_name(self) -> str:
        return "Swagger Parser"
    
    @property
    def plugin_version(self) -> str:
        return "1.0.0"
    
    @property
    def plugin_description(self) -> str:
        return "Parses Swagger/OpenAPI 2.0 and 3.0 specifications"
    
    @property
    def supported_extensions(self) -> List[str]:
        return ['.swagger', '.openapi']
    
    def parse_api_document(self, file_path: str) -> List[APISpec]:
        with open(file_path, 'r', encoding='utf-8') as f:
            spec = yaml.safe_load(f)
        
        api_specs = []
        paths = spec.get('paths', {})
        
        for path, methods in paths.items():
            for method, details in methods.items():
                if method.upper() not in ['GET', 'POST', 'PUT', 'DELETE', 'PATCH']:
                    continue
                
                # 解析参数
                parameters = []
                for param in details.get('parameters', []):
                    parameters.append(Parameter(
                        name=param.get('name', ''),
                        param_type=param.get('type', 'string'),
                        required=param.get('required', False),
                        description=param.get('description', '')
                    ))
                
                # 创建APISpec
                api_spec = APISpec(
                    endpoint=path,
                    method=method.upper(),
                    parameters=parameters,
                    response_schema=details.get('responses', {})
                )
                api_specs.append(api_spec)
        
        return api_specs
    
    def parse_keyword_library(self, file_path: str) -> List[KeywordSpec]:
        # Swagger文档不包含关键字
        return []
```

## 开发修复策略插件

### 接口定义

```python
from src.core.plugin_system import RepairStrategyPlugin
from src.core.models import FailureReport, ScriptPatch
from typing import List

class MyStrategyPlugin(RepairStrategyPlugin):
    @property
    def plugin_name(self) -> str:
        return "My Repair Strategy"
    
    @property
    def plugin_version(self) -> str:
        return "1.0.0"
    
    @property
    def strategy_name(self) -> str:
        return "my_strategy"
    
    def can_handle(self, failure_report: FailureReport) -> bool:
        # 判断是否可以处理该失败
        pass
    
    def generate_fix(self, failure_report: FailureReport, 
                    script_content: str,
                    available_keywords: List[str], 
                    available_apis: List[str]) -> ScriptPatch:
        # 生成修复补丁
        pass
```

### 必须实现的方法

- `plugin_name` - 插件名称
- `plugin_version` - 插件版本
- `strategy_name` - 策略名称
- `can_handle(failure_report)` - 判断是否可以处理该失败
- `generate_fix(...)` - 生成修复补丁

### 示例：变量未定义修复策略

```python
from src.core.plugin_system import RepairStrategyPlugin
from src.core.models import FailureReport, ScriptPatch, ErrorType, RepairStrategy
from typing import List
import re

class UndefinedVariableStrategyPlugin(RepairStrategyPlugin):
    """修复未定义变量错误"""
    
    @property
    def plugin_name(self) -> str:
        return "Undefined Variable Fix"
    
    @property
    def plugin_version(self) -> str:
        return "1.0.0"
    
    @property
    def plugin_description(self) -> str:
        return "Fixes undefined variable errors by adding variable definitions"
    
    @property
    def strategy_name(self) -> str:
        return "undefined_variable_fix"
    
    def can_handle(self, failure_report: FailureReport) -> bool:
        # 检查错误消息中是否包含"variable"和"not defined"
        error_msg = failure_report.error_message.lower()
        return 'variable' in error_msg and ('not defined' in error_msg or 'undefined' in error_msg)
    
    def generate_fix(self, failure_report: FailureReport, script_content: str,
                    available_keywords: List[str], available_apis: List[str]) -> ScriptPatch:
        lines = script_content.split('\n')
        failure_line = failure_report.failure_line
        
        # 提取未定义的变量名
        var_pattern = r'Variable\s+[\'"]?\$\{(\w+)\}[\'"]?\s+not\s+defined'
        match = re.search(var_pattern, failure_report.error_message, re.IGNORECASE)
        
        if match:
            var_name = match.group(1)
            
            # 在Variables部分添加变量定义
            # 查找*** Variables ***部分
            var_section_line = -1
            for i, line in enumerate(lines):
                if '*** Variables ***' in line or '*** Variable ***' in line:
                    var_section_line = i
                    break
            
            if var_section_line >= 0:
                # 在Variables部分后添加变量
                insert_line = var_section_line + 1
                new_content = f"${{{var_name}}}    default_value"
                
                return ScriptPatch(
                    strategy=RepairStrategy.KEYWORD_REPLACEMENT,
                    line_number=insert_line,
                    old_content='',
                    new_content=new_content,
                    explanation=f'Added definition for undefined variable ${{{var_name}}}'
                )
        
        # 如果无法修复，返回空补丁
        return ScriptPatch(
            strategy=RepairStrategy.KEYWORD_REPLACEMENT,
            line_number=failure_line,
            old_content='',
            new_content='',
            explanation='Could not determine how to fix undefined variable'
        )
```

## 插件加载和注册

### 方法1：手动注册

```python
from src.core.plugin_system import get_plugin_registry
from my_plugin import MyAgentPlugin

# 获取全局注册表
registry = get_plugin_registry()

# 创建插件实例
plugin = MyAgentPlugin()

# 注册插件
registry.register_agent('my_agent', plugin)
```

### 方法2：从文件加载

```python
from src.core.plugin_system import get_plugin_registry, PluginLoader

registry = get_plugin_registry()
loader = PluginLoader(registry)

# 加载单个插件文件
loader.load_plugin_from_file('plugins/my_plugin.py')

# 加载整个目录的插件
loader.load_plugins_from_directory('plugins/')
```

### 方法3：在系统初始化时加载

```python
# 在main.py或初始化代码中
from src.core.plugin_system import get_plugin_registry, PluginLoader

def initialize_plugins():
    registry = get_plugin_registry()
    loader = PluginLoader(registry)
    
    # 加载所有插件
    plugin_count = loader.load_plugins_from_directory('plugins/')
    print(f"Loaded {plugin_count} plugins")
    
    # 列出已注册的插件
    print("Registered agents:", registry.list_agents())
    print("Registered parsers:", registry.list_parsers())
    print("Registered strategies:", registry.list_strategies())
```

## 使用插件

### 使用Agent插件

```python
from src.core.plugin_system import get_plugin_registry
from src.core.models import Task

registry = get_plugin_registry()

# 获取Agent插件
agent = registry.get_agent('my_agent')

if agent:
    # 创建任务
    task = Task(
        task_id='task_001',
        task_type='custom_task',
        payload={'key': 'value'}
    )
    
    # 执行任务
    result = agent.execute_task(task)
    print(result.status, result.result)
```

### 使用资源解析器插件

系统会自动使用注册的解析器插件。当ResourceManager扫描文件时，会根据文件扩展名自动选择合适的解析器。

```python
from src.core.plugin_aware_resource_manager import PluginAwareResourceManager
from src.core.config import ResourceManagerConfig

# 创建支持插件的资源管理器
config = ResourceManagerConfig(
    api_doc_patterns=['**/*.swagger', '**/*.openapi'],
    keyword_patterns=['**/*.kw']
)

resource_manager = PluginAwareResourceManager('./project', config)
resource_manager.initialize()

# 系统会自动使用注册的解析器插件解析文件
```

### 使用修复策略插件

系统会自动使用注册的修复策略插件。当RepairAgent需要修复脚本时，会根据失败类型自动选择合适的策略。

```python
from src.agents.plugin_aware_repair_agent import PluginAwareRepairAgent

# 创建支持插件的修复Agent
repair_agent = PluginAwareRepairAgent(config, ai_client, resource_manager)

# 系统会自动使用注册的策略插件
```

## 最佳实践

### 1. 插件命名

- 使用描述性的名称
- 遵循Python命名规范
- 文件名使用小写和下划线

### 2. 版本管理

- 使用语义化版本号（major.minor.patch）
- 在插件描述中说明兼容的系统版本

### 3. 错误处理

- 在插件方法中添加适当的异常处理
- 记录详细的错误日志
- 返回有意义的错误消息

### 4. 性能考虑

- 避免在插件初始化时执行耗时操作
- 使用缓存减少重复计算
- 考虑并发安全性

### 5. 文档

- 为插件类添加详细的文档字符串
- 说明插件的用途、参数和返回值
- 提供使用示例

### 6. 测试

- 为插件编写单元测试
- 测试各种边界情况
- 验证与系统的集成

## 插件示例

完整的插件示例可以在`plugins/`目录中找到：

- `example_agent_plugin.py` - Agent插件示例
- `example_parser_plugin.py` - 资源解析器插件示例
- `example_strategy_plugin.py` - 修复策略插件示例

## 故障排除

### 插件未被加载

1. 检查插件文件是否在正确的目录
2. 确认插件类继承了正确的基类
3. 查看日志文件中的错误信息

### 插件执行失败

1. 检查插件方法的实现是否正确
2. 验证输入参数的格式
3. 添加调试日志输出

### 插件冲突

1. 确保插件ID唯一
2. 检查是否有多个插件处理相同的文件类型
3. 使用优先级机制（如果实现）

## 高级主题

### 插件配置

可以为插件添加配置支持：

```python
class ConfigurablePlugin(AgentPlugin):
    def __init__(self, config: dict):
        self.config = config
        self.timeout = config.get('timeout', 30)
        self.retry_count = config.get('retry_count', 3)
```

### 插件依赖

如果插件依赖其他库，在插件文档中说明：

```python
"""
Dependencies:
- requests >= 2.28.0
- beautifulsoup4 >= 4.11.0

Install with: pip install requests beautifulsoup4
"""
```

### 插件热加载

实现插件的动态加载和卸载：

```python
def reload_plugin(plugin_id: str):
    registry = get_plugin_registry()
    registry.unregister_agent(plugin_id)
    
    loader = PluginLoader(registry)
    loader.load_plugin_from_file(f'plugins/{plugin_id}.py')
```

## 贡献插件

如果您开发了有用的插件，欢迎贡献到项目中：

1. 确保插件遵循本指南的最佳实践
2. 添加完整的文档和测试
3. 提交Pull Request到项目仓库

## 支持

如有问题或建议，请：

1. 查看项目文档
2. 搜索已有的Issue
3. 创建新的Issue描述问题
