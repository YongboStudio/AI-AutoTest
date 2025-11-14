"""插件系统，支持Agent、资源解析器和修复策略的插件化扩展"""
from abc import ABC, abstractmethod
from typing import Dict, Type, Optional, List, Any, Callable
from pathlib import Path
import importlib.util
import inspect

from .logger import LoggerManager
from .models import Task, TaskResult, APISpec, KeywordSpec, FailureReport, ScriptPatch


class PluginBase(ABC):
    """插件基类"""
    
    @property
    @abstractmethod
    def plugin_name(self) -> str:
        """插件名称"""
        pass
    
    @property
    @abstractmethod
    def plugin_version(self) -> str:
        """插件版本"""
        pass
    
    @property
    def plugin_description(self) -> str:
        """插件描述"""
        return ""


class AgentPlugin(PluginBase):
    """Agent插件接口"""
    
    @abstractmethod
    def execute_task(self, task: Task) -> TaskResult:
        """执行任务"""
        pass


class ResourceParserPlugin(PluginBase):
    """资源解析器插件接口"""
    
    @property
    @abstractmethod
    def supported_extensions(self) -> List[str]:
        """支持的文件扩展名列表"""
        pass
    
    @abstractmethod
    def parse_api_document(self, file_path: str) -> List[APISpec]:
        """解析API文档"""
        pass
    
    @abstractmethod
    def parse_keyword_library(self, file_path: str) -> List[KeywordSpec]:
        """解析关键字库"""
        pass


class RepairStrategyPlugin(PluginBase):
    """修复策略插件接口"""
    
    @property
    @abstractmethod
    def strategy_name(self) -> str:
        """策略名称"""
        pass
    
    @abstractmethod
    def can_handle(self, failure_report: FailureReport) -> bool:
        """判断是否可以处理该失败"""
        pass
    
    @abstractmethod
    def generate_fix(self, failure_report: FailureReport, script_content: str,
                    available_keywords: List[str], available_apis: List[str]) -> ScriptPatch:
        """生成修复补丁"""
        pass


class PluginRegistry:
    """插件注册表"""
    
    def __init__(self):
        self.logger = LoggerManager.get_logger("PluginRegistry")
        
        # 各类插件注册表
        self.agent_plugins: Dict[str, AgentPlugin] = {}
        self.parser_plugins: Dict[str, ResourceParserPlugin] = {}
        self.strategy_plugins: Dict[str, RepairStrategyPlugin] = {}
        
        self.logger.info("PluginRegistry initialized")
    
    def register_agent(self, agent_id: str, agent: AgentPlugin) -> None:
        """注册Agent插件
        
        Args:
            agent_id: Agent唯一标识
            agent: Agent插件实例
        """
        if agent_id in self.agent_plugins:
            self.logger.warning(f"Agent plugin '{agent_id}' already registered, overwriting")
        
        self.agent_plugins[agent_id] = agent
        self.logger.info(f"Registered agent plugin: {agent_id} ({agent.plugin_name} v{agent.plugin_version})")
    
    def register_parser(self, parser_id: str, parser: ResourceParserPlugin) -> None:
        """注册资源解析器插件
        
        Args:
            parser_id: 解析器唯一标识
            parser: 解析器插件实例
        """
        if parser_id in self.parser_plugins:
            self.logger.warning(f"Parser plugin '{parser_id}' already registered, overwriting")
        
        self.parser_plugins[parser_id] = parser
        self.logger.info(f"Registered parser plugin: {parser_id} ({parser.plugin_name} v{parser.plugin_version})")
        self.logger.info(f"  Supported extensions: {', '.join(parser.supported_extensions)}")
    
    def register_strategy(self, strategy_id: str, strategy: RepairStrategyPlugin) -> None:
        """注册修复策略插件
        
        Args:
            strategy_id: 策略唯一标识
            strategy: 策略插件实例
        """
        if strategy_id in self.strategy_plugins:
            self.logger.warning(f"Strategy plugin '{strategy_id}' already registered, overwriting")
        
        self.strategy_plugins[strategy_id] = strategy
        self.logger.info(f"Registered strategy plugin: {strategy_id} ({strategy.plugin_name} v{strategy.plugin_version})")
    
    def get_agent(self, agent_id: str) -> Optional[AgentPlugin]:
        """获取Agent插件"""
        return self.agent_plugins.get(agent_id)
    
    def get_parser(self, parser_id: str) -> Optional[ResourceParserPlugin]:
        """获取解析器插件"""
        return self.parser_plugins.get(parser_id)
    
    def get_parser_by_extension(self, extension: str) -> Optional[ResourceParserPlugin]:
        """根据文件扩展名获取解析器"""
        for parser in self.parser_plugins.values():
            if extension.lower() in parser.supported_extensions:
                return parser
        return None
    
    def get_strategy(self, strategy_id: str) -> Optional[RepairStrategyPlugin]:
        """获取修复策略插件"""
        return self.strategy_plugins.get(strategy_id)
    
    def get_strategy_for_failure(self, failure_report: FailureReport) -> Optional[RepairStrategyPlugin]:
        """根据失败报告获取合适的修复策略"""
        for strategy in self.strategy_plugins.values():
            if strategy.can_handle(failure_report):
                return strategy
        return None
    
    def list_agents(self) -> List[Dict[str, str]]:
        """列出所有注册的Agent插件"""
        return [
            {
                'id': agent_id,
                'name': agent.plugin_name,
                'version': agent.plugin_version,
                'description': agent.plugin_description
            }
            for agent_id, agent in self.agent_plugins.items()
        ]
    
    def list_parsers(self) -> List[Dict[str, Any]]:
        """列出所有注册的解析器插件"""
        return [
            {
                'id': parser_id,
                'name': parser.plugin_name,
                'version': parser.plugin_version,
                'description': parser.plugin_description,
                'extensions': parser.supported_extensions
            }
            for parser_id, parser in self.parser_plugins.items()
        ]
    
    def list_strategies(self) -> List[Dict[str, str]]:
        """列出所有注册的修复策略插件"""
        return [
            {
                'id': strategy_id,
                'name': strategy.plugin_name,
                'version': strategy.plugin_version,
                'description': strategy.plugin_description,
                'strategy_name': strategy.strategy_name
            }
            for strategy_id, strategy in self.strategy_plugins.items()
        ]
    
    def unregister_agent(self, agent_id: str) -> bool:
        """注销Agent插件"""
        if agent_id in self.agent_plugins:
            del self.agent_plugins[agent_id]
            self.logger.info(f"Unregistered agent plugin: {agent_id}")
            return True
        return False
    
    def unregister_parser(self, parser_id: str) -> bool:
        """注销解析器插件"""
        if parser_id in self.parser_plugins:
            del self.parser_plugins[parser_id]
            self.logger.info(f"Unregistered parser plugin: {parser_id}")
            return True
        return False
    
    def unregister_strategy(self, strategy_id: str) -> bool:
        """注销修复策略插件"""
        if strategy_id in self.strategy_plugins:
            del self.strategy_plugins[strategy_id]
            self.logger.info(f"Unregistered strategy plugin: {strategy_id}")
            return True
        return False


class PluginLoader:
    """插件加载器，从文件系统加载插件"""
    
    def __init__(self, registry: PluginRegistry):
        self.registry = registry
        self.logger = LoggerManager.get_logger("PluginLoader")
    
    def load_plugin_from_file(self, file_path: str) -> Optional[PluginBase]:
        """从Python文件加载插件
        
        Args:
            file_path: 插件文件路径
            
        Returns:
            插件实例，如果加载失败返回None
        """
        try:
            # 加载模块
            spec = importlib.util.spec_from_file_location("plugin_module", file_path)
            if spec is None or spec.loader is None:
                self.logger.error(f"Failed to load plugin spec from {file_path}")
                return None
            
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            
            # 查找插件类
            plugin_classes = []
            for name, obj in inspect.getmembers(module, inspect.isclass):
                # 检查是否是插件类（继承自PluginBase但不是PluginBase本身）
                if (issubclass(obj, PluginBase) and 
                    obj not in [PluginBase, AgentPlugin, ResourceParserPlugin, RepairStrategyPlugin]):
                    plugin_classes.append(obj)
            
            if not plugin_classes:
                self.logger.warning(f"No plugin class found in {file_path}")
                return None
            
            # 实例化第一个找到的插件类
            plugin_class = plugin_classes[0]
            plugin = plugin_class()
            
            self.logger.info(f"Loaded plugin: {plugin.plugin_name} from {file_path}")
            return plugin
            
        except Exception as e:
            self.logger.error(f"Failed to load plugin from {file_path}: {e}")
            return None
    
    def load_plugins_from_directory(self, directory: str) -> int:
        """从目录加载所有插件
        
        Args:
            directory: 插件目录路径
            
        Returns:
            成功加载的插件数量
        """
        plugin_dir = Path(directory)
        if not plugin_dir.exists() or not plugin_dir.is_dir():
            self.logger.warning(f"Plugin directory not found: {directory}")
            return 0
        
        self.logger.info(f"Loading plugins from directory: {directory}")
        
        loaded_count = 0
        for file_path in plugin_dir.glob("*.py"):
            if file_path.name.startswith("_"):
                continue
            
            plugin = self.load_plugin_from_file(str(file_path))
            if plugin:
                # 自动注册插件
                self._auto_register_plugin(plugin, file_path.stem)
                loaded_count += 1
        
        self.logger.info(f"Loaded {loaded_count} plugins from {directory}")
        return loaded_count
    
    def _auto_register_plugin(self, plugin: PluginBase, plugin_id: str) -> None:
        """自动注册插件到注册表"""
        if isinstance(plugin, AgentPlugin):
            self.registry.register_agent(plugin_id, plugin)
        elif isinstance(plugin, ResourceParserPlugin):
            self.registry.register_parser(plugin_id, plugin)
        elif isinstance(plugin, RepairStrategyPlugin):
            self.registry.register_strategy(plugin_id, plugin)
        else:
            self.logger.warning(f"Unknown plugin type: {type(plugin)}")


# 全局插件注册表实例
_global_registry: Optional[PluginRegistry] = None


def get_plugin_registry() -> PluginRegistry:
    """获取全局插件注册表"""
    global _global_registry
    if _global_registry is None:
        _global_registry = PluginRegistry()
    return _global_registry
