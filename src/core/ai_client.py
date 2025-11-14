"""AI模型客户端，封装自定义AI模型API调用"""
import time
import requests
from typing import List, Dict, Any, Optional

from .config import AIModelConfig
from .logger import LoggerManager


class AIModelException(Exception):
    """AI模型调用异常"""
    pass


class AIModelClient:
    """AI模型客户端"""
    
    def __init__(self, config: AIModelConfig):
        self.config = config
        self.logger = LoggerManager.get_logger("AIModelClient")
        
        # 创建HTTP会话（连接池）
        self.session = requests.Session()
        self.session.headers.update({
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {config.api_key}'
        })
        
        self.logger.info(f"AIModelClient initialized with URL: {config.api_url}")
    
    def _make_request(self, endpoint: str, payload: dict) -> dict:
        """发送HTTP POST请求，支持重试"""
        url = f"{self.config.api_url.rstrip('/')}/{endpoint.lstrip('/')}"
        
        for attempt in range(self.config.max_retries):
            try:
                self.logger.debug(f"Making request to {url} (attempt {attempt + 1}/{self.config.max_retries})")
                
                response = self.session.post(
                    url,
                    json=payload,
                    timeout=self.config.timeout
                )
                
                # 检查HTTP状态码
                response.raise_for_status()
                
                # 解析响应
                return response.json()
                
            except requests.exceptions.ConnectionError as e:
                self.logger.warning(f"Connection error (attempt {attempt + 1}): {e}")
                if attempt < self.config.max_retries - 1:
                    delay = 2 ** attempt  # 指数退避: 1s, 2s, 4s
                    time.sleep(delay)
                else:
                    raise AIModelException(f"Connection failed after {self.config.max_retries} attempts: {e}")
            
            except requests.exceptions.Timeout as e:
                self.logger.warning(f"Request timeout (attempt {attempt + 1}): {e}")
                if attempt < self.config.max_retries - 1:
                    delay = 2 ** attempt
                    time.sleep(delay)
                else:
                    raise AIModelException(f"Request timeout after {self.config.max_retries} attempts: {e}")
            
            except requests.exceptions.HTTPError as e:
                self.logger.error(f"HTTP error: {e}")
                # HTTP错误不重试
                raise AIModelException(f"HTTP error: {e}")
            
            except Exception as e:
                self.logger.error(f"Unexpected error: {e}")
                raise AIModelException(f"Unexpected error: {e}")
        
        raise AIModelException("Request failed")
    
    def chat_completion(self, messages: List[Dict[str, str]], 
                       temperature: float = 0.7,
                       max_tokens: int = 2000) -> str:
        """调用chat completion接口"""
        payload = {
            'model': self.config.model,
            'messages': messages,
            'temperature': temperature,
            'max_tokens': max_tokens
        }
        
        try:
            response = self._make_request('', payload)
            
            # 解析OpenAI兼容格式
            if 'choices' in response and len(response['choices']) > 0:
                content = response['choices'][0].get('message', {}).get('content', '')
                self.logger.debug(f"Received response: {content[:100]}...")
                return content
            else:
                self.logger.error(f"Invalid response format: {response}")
                raise AIModelException("Invalid response format")
        
        except AIModelException:
            raise
        except Exception as e:
            self.logger.error(f"Error in chat_completion: {e}")
            raise AIModelException(f"Chat completion failed: {e}")
    
    def generate_robot_script(self, scenario: str, keywords: List[str], 
                             api_docs: List[str]) -> str:
        """生成Robot Framework脚本"""
        from ..utils.prompts import build_generate_script_prompt
        
        prompt = build_generate_script_prompt(scenario, keywords, api_docs)
        messages = [
            {'role': 'system', 'content': '你是一个Robot Framework测试脚本生成专家。'},
            {'role': 'user', 'content': prompt}
        ]
        
        self.logger.info("Generating Robot script")
        return self.chat_completion(messages, temperature=0.3, max_tokens=3000)
    
    def analyze_failure(self, script: str, log: str) -> Dict[str, Any]:
        """分析测试失败"""
        import json
        from ..utils.prompts import build_analyze_failure_prompt
        
        prompt = build_analyze_failure_prompt(script, log)
        messages = [
            {'role': 'system', 'content': '你是一个测试失败分析专家。'},
            {'role': 'user', 'content': prompt}
        ]
        
        self.logger.info("Analyzing test failure")
        response = self.chat_completion(messages, temperature=0.2, max_tokens=1500)
        
        # 尝试解析JSON响应
        try:
            # 提取JSON部分（可能包含在markdown代码块中）
            if '```json' in response:
                json_start = response.find('```json') + 7
                json_end = response.find('```', json_start)
                response = response[json_start:json_end].strip()
            elif '```' in response:
                json_start = response.find('```') + 3
                json_end = response.find('```', json_start)
                response = response[json_start:json_end].strip()
            
            return json.loads(response)
        except json.JSONDecodeError as e:
            self.logger.error(f"Failed to parse JSON response: {e}")
            # 返回默认结构
            return {
                'error_type': 'unknown_error',
                'failure_line': 0,
                'failure_keyword': '',
                'root_cause': response,
                'recommended_actions': []
            }
    
    def suggest_fix(self, failure_report: Dict[str, Any], script: str,
                   keywords: List[str], api_endpoints: List[str]) -> Dict[str, Any]:
        """建议修复方案"""
        import json
        from ..utils.prompts import build_suggest_fix_prompt
        
        prompt = build_suggest_fix_prompt(failure_report, script, keywords, api_endpoints)
        messages = [
            {'role': 'system', 'content': '你是一个测试脚本修复专家。'},
            {'role': 'user', 'content': prompt}
        ]
        
        self.logger.info("Suggesting fix")
        response = self.chat_completion(messages, temperature=0.2, max_tokens=1500)
        
        # 尝试解析JSON响应
        try:
            # 提取JSON部分
            if '```json' in response:
                json_start = response.find('```json') + 7
                json_end = response.find('```', json_start)
                response = response[json_start:json_end].strip()
            elif '```' in response:
                json_start = response.find('```') + 3
                json_end = response.find('```', json_start)
                response = response[json_start:json_end].strip()
            
            return json.loads(response)
        except json.JSONDecodeError as e:
            self.logger.error(f"Failed to parse JSON response: {e}")
            # 返回默认结构
            return {
                'strategy': 'keyword_replacement',
                'line_number': failure_report.get('failure_line', 0),
                'old_content': '',
                'new_content': response,
                'explanation': 'AI generated fix'
            }
    
    def close(self) -> None:
        """关闭HTTP会话"""
        self.session.close()
        self.logger.info("AIModelClient closed")
