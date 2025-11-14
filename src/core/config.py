"""配置管理模块，支持从YAML文件和环境变量读取配置"""
import os
import yaml
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class AIModelConfig:
    """AI模型配置"""
    api_url: str = "https://ark.cn-beijing.volces.com/v1/chat/completions"
    api_key: str = ""
    model: str = "default"
    timeout: int = 30
    max_retries: int = 10


@dataclass
class ResourceManagerConfig:
    """资源管理器配置"""
    api_doc_patterns: List[str] = field(default_factory=lambda: [
        "**/*.json", "**/*.yaml", "**/api_docs/**/*.md"
    ])
    keyword_patterns: List[str] = field(default_factory=lambda: [
        "**/*.robot", "**/keywords/**/*.py"
    ])
    cache_enabled: bool = True
    cache_ttl: int = 3600


@dataclass
class ExecutionConfig:
    """执行配置"""
    robot_options: List[str] = field(default_factory=lambda: [
        "--outputdir", "./output", "--loglevel", "DEBUG"
    ])


@dataclass
class LoggingConfig:
    """日志配置"""
    main_agent_log: str = "./logs/main_agent.log"
    execution_agent_log: str = "./logs/execution_agent.log"
    analysis_agent_log: str = "./logs/analysis_agent.log"
    repair_agent_log: str = "./logs/repair_agent.log"
    rotation: str = "daily"
    retention_days: int = 30


@dataclass
class SystemConfig:
    """系统配置"""
    project_path: str = "./test_project"
    output_dir: str = "./output"
    log_level: str = "INFO"
    max_retry_attempts: int = 3
    ai_model: AIModelConfig = field(default_factory=AIModelConfig)
    resource_manager: ResourceManagerConfig = field(default_factory=ResourceManagerConfig)
    execution: ExecutionConfig = field(default_factory=ExecutionConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)


class ConfigManager:
    """配置管理器"""
    
    def __init__(self, config_path: Optional[str] = None):
        self.config_path = config_path or "config.yaml"
        self.config: Optional[SystemConfig] = None
    
    def load_config(self) -> SystemConfig:
        """加载配置，优先从YAML文件读取，然后从环境变量覆盖"""
        config_dict = {}
        
        # 从YAML文件加载
        if os.path.exists(self.config_path):
            with open(self.config_path, 'r', encoding='utf-8') as f:
                config_dict = yaml.safe_load(f) or {}
        
        # 从环境变量覆盖
        config_dict = self._override_from_env(config_dict)
        
        # 构建配置对象
        self.config = self._build_config(config_dict)
        return self.config
    
    def _override_from_env(self, config_dict: dict) -> dict:
        """从环境变量覆盖配置"""
        # AI模型API Key
        if 'AI_MODEL_API_KEY' in os.environ:
            if 'ai_model' not in config_dict:
                config_dict['ai_model'] = {}
            config_dict['ai_model']['api_key'] = os.environ['AI_MODEL_API_KEY']
        
        # 项目路径
        if 'PROJECT_PATH' in os.environ:
            if 'system' not in config_dict:
                config_dict['system'] = {}
            config_dict['system']['project_path'] = os.environ['PROJECT_PATH']
        
        # 日志级别
        if 'LOG_LEVEL' in os.environ:
            if 'system' not in config_dict:
                config_dict['system'] = {}
            config_dict['system']['log_level'] = os.environ['LOG_LEVEL']
        
        return config_dict
    
    def _build_config(self, config_dict: dict) -> SystemConfig:
        """构建配置对象"""
        system_dict = config_dict.get('system', {})
        ai_model_dict = config_dict.get('ai_model', {})
        resource_dict = config_dict.get('resource_manager', {})
        execution_dict = config_dict.get('execution', {})
        logging_dict = config_dict.get('logging', {})
        
        return SystemConfig(
            project_path=system_dict.get('project_path', './test_project'),
            output_dir=system_dict.get('output_dir', './output'),
            log_level=system_dict.get('log_level', 'INFO'),
            max_retry_attempts=system_dict.get('max_retry_attempts', 3),
            ai_model=AIModelConfig(
                api_url=ai_model_dict.get('api_url', 'https://ark.cn-beijing.volces.com/v1/chat/completions'),
                api_key=ai_model_dict.get('api_key', ''),
                model=ai_model_dict.get('model', 'default'),
                timeout=ai_model_dict.get('timeout', 30),
                max_retries=ai_model_dict.get('max_retries', 3)
            ),
            resource_manager=ResourceManagerConfig(
                api_doc_patterns=resource_dict.get('api_doc_patterns', [
                    "**/*.json", "**/*.yaml", "**/api_docs/**/*.md"
                ]),
                keyword_patterns=resource_dict.get('keyword_patterns', [
                    "**/*.robot", "**/keywords/**/*.py"
                ]),
                cache_enabled=resource_dict.get('cache_enabled', True),
                cache_ttl=resource_dict.get('cache_ttl', 3600)
            ),
            execution=ExecutionConfig(
                robot_options=execution_dict.get('robot_options', [
                    "--outputdir", "./output", "--loglevel", "DEBUG"
                ])
            ),
            logging=LoggingConfig(
                main_agent_log=logging_dict.get('main_agent_log', './logs/main_agent.log'),
                execution_agent_log=logging_dict.get('execution_agent_log', './logs/execution_agent.log'),
                analysis_agent_log=logging_dict.get('analysis_agent_log', './logs/analysis_agent.log'),
                repair_agent_log=logging_dict.get('repair_agent_log', './logs/repair_agent.log'),
                rotation=logging_dict.get('rotation', 'daily'),
                retention_days=logging_dict.get('retention_days', 30)
            )
        )
    
    def get_config(self) -> SystemConfig:
        """获取配置，如果未加载则先加载"""
        if self.config is None:
            return self.load_config()
        return self.config
