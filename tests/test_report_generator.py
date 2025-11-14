"""测试报告生成器"""
import pytest
import json
from pathlib import Path
from datetime import datetime, timedelta
from src.core.report_generator import ReportGenerator
from src.core.models import (
    ExecutionResult,
    TestLog,
    TestScenario,
    TestStep,
    RobotScript,
    RobotTestCase,
    RobotStep
)


@pytest.fixture
def report_generator(tmp_path):
    """创建报告生成器实例"""
    return ReportGenerator(output_dir=str(tmp_path / "reports"))


@pytest.fixture
def sample_execution_result():
    """创建示例执行结果"""
    start_time = datetime.now()
    end_time = start_time + timedelta(seconds=5.5)
    
    test_log = TestLog(
        output_xml="<robot><test name='Sample Test' status='PASS'/></robot>",
        log_html="<html><body>Test log</body></html>",
        report_html="<html><body>Test report</body></html>",
        stdout="Test execution started\nTest passed\n",
        stderr="",
        return_code=0
    )
    
    return ExecutionResult(
        test_id="test_001",
        status="PASS",
        start_time=start_time,
        end_time=end_time,
        duration=5.5,
        test_log=test_log,
        statistics={"total": 1, "passed": 1, "failed": 0}
    )


@pytest.fixture
def sample_test_scenario():
    """创建示例测试场景"""
    steps = [
        TestStep(
            step_number=1,
            action="打开登录页面",
            parameters={"url": "https://example.com/login"},
            expected_result="页面成功加载"
        ),
        TestStep(
            step_number=2,
            action="输入用户名",
            parameters={"username": "test_user"},
            expected_result="用户名输入框显示输入内容"
        )
    ]
    
    return TestScenario(
        scenario_id="scenario_001",
        title="用户登录功能测试",
        description="验证用户能够使用正确的用户名和密码成功登录系统",
        test_steps=steps,
        expected_results=["用户成功登录", "跳转到首页"]
    )


@pytest.fixture
def sample_robot_script():
    """创建示例Robot脚本"""
    content = """*** Test Cases ***
用户登录测试
    Open Browser    https://example.com/login    chrome
    Input Text    id=username    test_user
"""
    
    return RobotScript(
        file_path="./output/test_login.robot",
        content=content,
        test_cases=[],
        keywords=["Open Browser", "Input Text"],
        variables={}
    )


def test_generate_json_report(report_generator, sample_execution_result):
    """测试生成JSON报告"""
    json_path = report_generator.generate_json_report(
        execution_result=sample_execution_result,
        test_case="测试案例文本",
        retry_count=0
    )
    
    # 验证文件存在
    assert Path(json_path).exists()
    
    # 验证JSON内容
    with open(json_path, 'r', encoding='utf-8') as f:
        report_data = json.load(f)
    
    assert report_data["report_metadata"]["report_id"] == "report_test_001"
    assert report_data["test_case"]["original_text"] == "测试案例文本"
    assert report_data["execution_results"]["status"] == "PASS"
    assert report_data["statistics"]["retry_count"] == 0
    assert report_data["statistics"]["success_rate"] == 1.0


def test_generate_html_report(report_generator, sample_execution_result, sample_test_scenario):
    """测试生成HTML报告"""
    html_path = report_generator.generate_html_report(
        execution_result=sample_execution_result,
        test_case="测试案例文本",
        test_scenario=sample_test_scenario,
        retry_count=0
    )
    
    # 验证文件存在
    assert Path(html_path).exists()
    
    # 验证HTML内容包含关键信息
    with open(html_path, 'r', encoding='utf-8') as f:
        html_content = f.read()
    
    assert "测试执行报告" in html_content
    assert "report_test_001" in html_content
    assert "PASS" in html_content
    assert "用户登录功能测试" in html_content


def test_generate_reports(report_generator, sample_execution_result, sample_test_scenario, sample_robot_script):
    """测试同时生成JSON和HTML报告"""
    reports = report_generator.generate_reports(
        execution_result=sample_execution_result,
        test_case="测试案例文本",
        test_scenario=sample_test_scenario,
        generated_script=sample_robot_script,
        retry_count=1
    )
    
    # 验证返回的路径
    assert "json" in reports
    assert "html" in reports
    
    # 验证文件存在
    assert Path(reports["json"]).exists()
    assert Path(reports["html"]).exists()
    
    # 验证文件名包含相同的时间戳
    json_name = Path(reports["json"]).stem
    html_name = Path(reports["html"]).stem
    assert json_name == html_name


def test_generate_report_with_repair_actions(report_generator, sample_execution_result):
    """测试生成包含修复操作的报告"""
    repair_actions = [
        {
            "failure_report": {
                "error_type": "keyword_error",
                "error_message": "Keyword not found",
                "root_cause": "拼写错误"
            },
            "patch": {
                "strategy": "keyword_replacement",
                "line_number": 5,
                "old_content": "Click Buttom",
                "new_content": "Click Button"
            }
        }
    ]
    
    json_path = report_generator.generate_json_report(
        execution_result=sample_execution_result,
        repair_actions=repair_actions,
        retry_count=2
    )
    
    # 验证修复操作被包含在报告中
    with open(json_path, 'r', encoding='utf-8') as f:
        report_data = json.load(f)
    
    assert len(report_data["repair_actions"]) == 1
    assert report_data["repair_actions"][0]["failure_report"]["error_type"] == "keyword_error"
    assert report_data["statistics"]["retry_count"] == 2


def test_report_output_directory_creation(tmp_path):
    """测试输出目录自动创建"""
    output_dir = tmp_path / "custom" / "reports"
    report_gen = ReportGenerator(output_dir=str(output_dir))
    
    # 验证目录被创建
    assert output_dir.exists()
    assert output_dir.is_dir()
