"""报告生成器示例"""
import sys
from pathlib import Path
from datetime import datetime, timedelta

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.core.report_generator import ReportGenerator
from src.core.models import (
    ExecutionResult,
    TestLog,
    TestScenario,
    TestStep,
    RobotScript,
    RobotTestCase,
    RobotStep,
    FailureReport,
    ErrorType,
    ScriptPatch,
    RepairStrategy
)


def create_sample_execution_result(status: str = "PASS") -> ExecutionResult:
    """创建示例执行结果"""
    start_time = datetime.now()
    end_time = start_time + timedelta(seconds=5.5)
    
    test_log = TestLog(
        output_xml="<robot><test name='Sample Test' status='PASS'/></robot>",
        log_html="<html><body>Test log</body></html>",
        report_html="<html><body>Test report</body></html>",
        stdout="Test execution started\nTest passed\n",
        stderr="" if status == "PASS" else "Error: Keyword 'Invalid Keyword' not found",
        return_code=0 if status == "PASS" else 1
    )
    
    return ExecutionResult(
        test_id="test_001",
        status=status,
        start_time=start_time,
        end_time=end_time,
        duration=5.5,
        test_log=test_log,
        statistics={
            "total": 1,
            "passed": 1 if status == "PASS" else 0,
            "failed": 0 if status == "PASS" else 1
        }
    )


def create_sample_test_scenario() -> TestScenario:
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
        ),
        TestStep(
            step_number=3,
            action="输入密码",
            parameters={"password": "test_password"},
            expected_result="密码输入框显示掩码"
        ),
        TestStep(
            step_number=4,
            action="点击登录按钮",
            parameters={},
            expected_result="成功登录并跳转到首页"
        )
    ]
    
    return TestScenario(
        scenario_id="scenario_001",
        title="用户登录功能测试",
        description="验证用户能够使用正确的用户名和密码成功登录系统",
        test_steps=steps,
        expected_results=["用户成功登录", "跳转到首页", "显示用户信息"]
    )


def create_sample_robot_script() -> RobotScript:
    """创建示例Robot脚本"""
    content = """*** Settings ***
Library    SeleniumLibrary

*** Test Cases ***
用户登录测试
    [Tags]    login    smoke
    Open Browser    https://example.com/login    chrome
    Input Text    id=username    test_user
    Input Text    id=password    test_password
    Click Button    id=login-button
    Page Should Contain    Welcome
    Close Browser
"""
    
    test_case = RobotTestCase(
        name="用户登录测试",
        tags=["login", "smoke"],
        steps=[
            RobotStep(keyword="Open Browser", arguments=["https://example.com/login", "chrome"], line_number=6),
            RobotStep(keyword="Input Text", arguments=["id=username", "test_user"], line_number=7),
            RobotStep(keyword="Input Text", arguments=["id=password", "test_password"], line_number=8),
            RobotStep(keyword="Click Button", arguments=["id=login-button"], line_number=9),
            RobotStep(keyword="Page Should Contain", arguments=["Welcome"], line_number=10),
            RobotStep(keyword="Close Browser", arguments=[], line_number=11)
        ]
    )
    
    return RobotScript(
        file_path="./output/generated_tests/test_login.robot",
        content=content,
        test_cases=[test_case],
        keywords=["Open Browser", "Input Text", "Click Button", "Page Should Contain", "Close Browser"],
        variables={}
    )


def create_sample_repair_actions() -> list:
    """创建示例修复操作"""
    failure_report = FailureReport(
        error_type=ErrorType.KEYWORD_ERROR,
        error_message="No keyword with name 'Click Buttom' found.",
        stack_trace="",
        failure_line=9,
        failure_keyword="Click Buttom",
        root_cause="关键字名称拼写错误，应该是 'Click Button' 而不是 'Click Buttom'",
        recommended_actions=["将 'Click Buttom' 修正为 'Click Button'"]
    )
    
    patch = ScriptPatch(
        strategy=RepairStrategy.KEYWORD_REPLACEMENT,
        line_number=9,
        old_content="    Click Buttom    id=login-button",
        new_content="    Click Button    id=login-button",
        explanation="修正关键字拼写错误"
    )
    
    return [
        {
            "failure_report": failure_report.to_dict(),
            "patch": patch.to_dict(),
            "timestamp": datetime.now().isoformat()
        }
    ]


def main():
    """主函数"""
    print("=" * 60)
    print("报告生成器示例")
    print("=" * 60)
    
    # 创建报告生成器
    report_gen = ReportGenerator(output_dir="./output/reports")
    print(f"\n✓ 报告生成器已初始化，输出目录: {report_gen.output_dir}")
    
    # 示例1: 生成成功测试的报告
    print("\n" + "-" * 60)
    print("示例1: 生成成功测试的报告")
    print("-" * 60)
    
    execution_result = create_sample_execution_result(status="PASS")
    test_scenario = create_sample_test_scenario()
    robot_script = create_sample_robot_script()
    test_case = """测试场景：用户登录功能
步骤1：打开登录页面
步骤2：输入用户名 "test_user"
步骤3：输入密码 "test_password"
步骤4：点击登录按钮
预期结果：成功登录并跳转到首页"""
    
    reports = report_gen.generate_reports(
        execution_result=execution_result,
        test_case=test_case,
        test_scenario=test_scenario,
        generated_script=robot_script,
        repair_actions=None,
        retry_count=0
    )
    
    print(f"\n✓ JSON报告已生成: {reports['json']}")
    print(f"✓ HTML报告已生成: {reports['html']}")
    
    # 示例2: 生成失败测试的报告（包含修复操作）
    print("\n" + "-" * 60)
    print("示例2: 生成失败测试的报告（包含修复操作）")
    print("-" * 60)
    
    execution_result_fail = create_sample_execution_result(status="FAIL")
    repair_actions = create_sample_repair_actions()
    
    reports_fail = report_gen.generate_reports(
        execution_result=execution_result_fail,
        test_case=test_case,
        test_scenario=test_scenario,
        generated_script=robot_script,
        repair_actions=repair_actions,
        retry_count=2
    )
    
    print(f"\n✓ JSON报告已生成: {reports_fail['json']}")
    print(f"✓ HTML报告已生成: {reports_fail['html']}")
    
    # 示例3: 仅生成JSON报告
    print("\n" + "-" * 60)
    print("示例3: 仅生成JSON报告")
    print("-" * 60)
    
    json_path = report_gen.generate_json_report(
        execution_result=execution_result,
        test_case=test_case,
        retry_count=0
    )
    
    print(f"\n✓ JSON报告已生成: {json_path}")
    
    # 示例4: 仅生成HTML报告
    print("\n" + "-" * 60)
    print("示例4: 仅生成HTML报告")
    print("-" * 60)
    
    html_path = report_gen.generate_html_report(
        execution_result=execution_result,
        test_case=test_case,
        test_scenario=test_scenario,
        generated_script=robot_script,
        retry_count=0
    )
    
    print(f"\n✓ HTML报告已生成: {html_path}")
    
    print("\n" + "=" * 60)
    print("所有示例执行完成！")
    print("=" * 60)
    print(f"\n请查看 {report_gen.output_dir} 目录中的报告文件")


if __name__ == "__main__":
    main()
