"""报告生成器模块"""
import json
import os
from datetime import datetime
from typing import Dict, Any, List, Optional
from pathlib import Path
from jinja2 import Environment, FileSystemLoader, select_autoescape

from src.core.models import (
    ExecutionResult,
    TestScenario,
    RobotScript,
    FailureReport,
    ScriptPatch
)


class ReportGenerator:
    """报告生成器类"""
    
    def __init__(self, output_dir: str = "./output/reports"):
        """
        初始化报告生成器
        
        Args:
            output_dir: 报告输出目录
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # 初始化Jinja2环境
        template_dir = Path(__file__).parent.parent.parent / "templates"
        self.jinja_env = Environment(
            loader=FileSystemLoader(str(template_dir)),
            autoescape=select_autoescape(['html', 'xml'])
        )
    
    def generate_json_report(
        self,
        execution_result: ExecutionResult,
        test_case: Optional[str] = None,
        test_scenario: Optional[TestScenario] = None,
        generated_script: Optional[RobotScript] = None,
        repair_actions: Optional[List[Dict[str, Any]]] = None,
        retry_count: int = 0,
        output_filename: Optional[str] = None
    ) -> str:
        """
        生成JSON格式的执行报告
        
        Args:
            execution_result: 执行结果对象
            test_case: 原始手工测试案例文本
            test_scenario: 解析后的测试场景
            generated_script: 生成的Robot脚本
            repair_actions: 修复操作列表
            retry_count: 重试次数
            output_filename: 输出文件名（可选）
            
        Returns:
            生成的报告文件路径
        """
        # 构建报告字典
        report_data = {
            "report_metadata": {
                "report_id": f"report_{execution_result.test_id}",
                "generated_at": datetime.now().isoformat(),
                "report_version": "1.0"
            },
            "test_case": {
                "original_text": test_case or "",
                "scenario": test_scenario.to_dict() if test_scenario else None
            },
            "generated_script": {
                "file_path": generated_script.file_path if generated_script else "",
                "content": generated_script.content if generated_script else "",
                "test_cases": [tc.to_dict() for tc in generated_script.test_cases] if generated_script else []
            },
            "execution_results": execution_result.to_dict(),
            "repair_actions": repair_actions or [],
            "statistics": {
                "start_time": execution_result.start_time.isoformat(),
                "end_time": execution_result.end_time.isoformat(),
                "duration": execution_result.duration,
                "status": execution_result.status,
                "retry_count": retry_count,
                "success_rate": 1.0 if execution_result.status == "PASS" else 0.0
            }
        }
        
        # 生成文件名
        if output_filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_filename = f"report_{execution_result.test_id}_{timestamp}.json"
        
        # 保存到文件
        output_path = self.output_dir / output_filename
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, indent=2, ensure_ascii=False)
        
        return str(output_path)
    
    def generate_html_report(
        self,
        execution_result: ExecutionResult,
        test_case: Optional[str] = None,
        test_scenario: Optional[TestScenario] = None,
        generated_script: Optional[RobotScript] = None,
        repair_actions: Optional[List[Dict[str, Any]]] = None,
        retry_count: int = 0,
        output_filename: Optional[str] = None
    ) -> str:
        """
        生成HTML格式的执行报告
        
        Args:
            execution_result: 执行结果对象
            test_case: 原始手工测试案例文本
            test_scenario: 解析后的测试场景
            generated_script: 生成的Robot脚本
            repair_actions: 修复操作列表
            retry_count: 重试次数
            output_filename: 输出文件名（可选）
            
        Returns:
            生成的报告文件路径
        """
        # 加载模板
        template = self.jinja_env.get_template('report_template.html')
        
        # 准备模板数据
        template_data = {
            "report_id": f"report_{execution_result.test_id}",
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "test_id": execution_result.test_id,
            "status": execution_result.status,
            "duration": execution_result.duration,
            "retry_count": retry_count,
            "success_rate": 1.0 if execution_result.status == "PASS" else 0.0,
            "start_time": execution_result.start_time.strftime("%Y-%m-%d %H:%M:%S"),
            "end_time": execution_result.end_time.strftime("%Y-%m-%d %H:%M:%S"),
            "test_case": test_case,
            "test_scenario": test_scenario,
            "generated_script": generated_script,
            "execution_result": execution_result,
            "repair_actions": repair_actions or []
        }
        
        # 渲染模板
        html_content = template.render(**template_data)
        
        # 生成文件名
        if output_filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_filename = f"report_{execution_result.test_id}_{timestamp}.html"
        
        # 保存到文件
        output_path = self.output_dir / output_filename
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        return str(output_path)
    
    def generate_reports(
        self,
        execution_result: ExecutionResult,
        test_case: Optional[str] = None,
        test_scenario: Optional[TestScenario] = None,
        generated_script: Optional[RobotScript] = None,
        repair_actions: Optional[List[Dict[str, Any]]] = None,
        retry_count: int = 0
    ) -> Dict[str, str]:
        """
        同时生成JSON和HTML格式的报告
        
        Args:
            execution_result: 执行结果对象
            test_case: 原始手工测试案例文本
            test_scenario: 解析后的测试场景
            generated_script: 生成的Robot脚本
            repair_actions: 修复操作列表
            retry_count: 重试次数
            
        Returns:
            包含JSON和HTML报告路径的字典
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        base_filename = f"report_{execution_result.test_id}_{timestamp}"
        
        json_path = self.generate_json_report(
            execution_result=execution_result,
            test_case=test_case,
            test_scenario=test_scenario,
            generated_script=generated_script,
            repair_actions=repair_actions,
            retry_count=retry_count,
            output_filename=f"{base_filename}.json"
        )
        
        html_path = self.generate_html_report(
            execution_result=execution_result,
            test_case=test_case,
            test_scenario=test_scenario,
            generated_script=generated_script,
            repair_actions=repair_actions,
            retry_count=retry_count,
            output_filename=f"{base_filename}.html"
        )
        
        return {
            "json": json_path,
            "html": html_path
        }
