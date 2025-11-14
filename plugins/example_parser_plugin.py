"""示例资源解析器插件"""
import json
from typing import List
from pathlib import Path

from src.core.plugin_system import ResourceParserPlugin
from src.core.models import APISpec, Parameter, KeywordSpec


class CustomAPIParserPlugin(ResourceParserPlugin):
    """自定义API文档解析器插件
    
    支持解析自定义格式的API文档
    """
    
    @property
    def plugin_name(self) -> str:
        return "自定义API解析器"
    
    @property
    def plugin_version(self) -> str:
        return "1.0.0"
    
    @property
    def plugin_description(self) -> str:
        return "用于自定义API文档格式的解析器"
    
    @property
    def supported_extensions(self) -> List[str]:
        return ['.api', '.custom']
    
    def parse_api_document(self, file_path: str) -> List[APISpec]:
        """解析自定义格式的API文档
        
        假设文件格式为JSON，包含以下结构：
        {
            "apis": [
                {
                    "endpoint": "/api/users",
                    "method": "GET",
                    "params": [{"name": "id", "type": "int", "required": true}],
                    "response": {...}
                }
            ]
        }
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            api_specs = []
            for api in data.get('apis', []):
                # 解析参数
                parameters = []
                for param in api.get('params', []):
                    parameters.append(Parameter(
                        name=param.get('name', ''),
                        param_type=param.get('type', 'string'),
                        required=param.get('required', False),
                        description=param.get('description', '')
                    ))
                
                # 创建APISpec
                api_spec = APISpec(
                    endpoint=api.get('endpoint', ''),
                    method=api.get('method', 'GET'),
                    parameters=parameters,
                    response_schema=api.get('response', {})
                )
                api_specs.append(api_spec)
            
            return api_specs
            
        except Exception as e:
            print(f"解析API文档 {file_path} 时出错: {e}")
            return []
    
    def parse_keyword_library(self, file_path: str) -> List[KeywordSpec]:
        """此解析器不支持关键字库解析"""
        return []


class CustomKeywordParserPlugin(ResourceParserPlugin):
    """自定义关键字库解析器插件
    
    支持解析自定义格式的关键字库
    """
    
    @property
    def plugin_name(self) -> str:
        return "自定义关键字解析器"
    
    @property
    def plugin_version(self) -> str:
        return "1.0.0"
    
    @property
    def plugin_description(self) -> str:
        return "用于自定义关键字库格式的解析器"
    
    @property
    def supported_extensions(self) -> List[str]:
        return ['.kw', '.keywords']
    
    def parse_api_document(self, file_path: str) -> List[APISpec]:
        """此解析器不支持API文档解析"""
        return []
    
    def parse_keyword_library(self, file_path: str) -> List[KeywordSpec]:
        """解析自定义格式的关键字库
        
        假设文件格式为JSON，包含以下结构：
        {
            "keywords": [
                {
                    "name": "Login User",
                    "args": ["username", "password"],
                    "doc": "Logs in a user with credentials"
                }
            ]
        }
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            keyword_specs = []
            for kw in data.get('keywords', []):
                keyword_spec = KeywordSpec(
                    name=kw.get('name', ''),
                    arguments=kw.get('args', []),
                    documentation=kw.get('doc', ''),
                    source_file=file_path
                )
                keyword_specs.append(keyword_spec)
            
            return keyword_specs
            
        except Exception as e:
            print(f"解析关键字库 {file_path} 时出错: {e}")
            return []
