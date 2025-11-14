"""测试Log Analysis Agent的基本功能"""
import os
import sys

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.agents.log_analysis_agent import LogAnalysisAgent, ParsedLog, ErrorInfo
from src.core.models import Task, TestLog, RobotScript, ErrorType


def test_parse_robot_log():
    """测试解析Robot日志"""
    # 创建示例output.xml
    sample_xml = """<?xml version="1.0" encoding="UTF-8"?>
<robot generator="Robot 6.0">
    <suite name="Test Suite">
        <test name="Test Case 1">
            <kw name="Log" library="BuiltIn">
                <arg>Hello World</arg>
                <msg level="INFO">Hello World</msg>
                <status status="PASS"/>
            </kw>
            <status status="PASS"/>
        </test>
        <test name="Test Case 2">
            <kw name="Should Be Equal" library="BuiltIn">
                <arg>1</arg>
                <arg>2</arg>
                <msg level="FAIL">1 != 2</msg>
                <status status="FAIL"/>
            </kw>
            <status status="FAIL">1 != 2</status>
        </test>
    </suite>
    <statistics>
        <total>
            <stat pass="1" fail="1" skip="0">All Tests</stat>
        </total>
    </statistics>
</robot>
"""
    
    agent = LogAnalysisAgent()
    test_log = TestLog(output_xml=sample_xml)
    
    parsed_log = agent.parse_robot_log(test_log)
    
    assert len(parsed_log.test_cases) == 2
    assert parsed_log.test_cases[0]['status'] == 'PASS'
    assert parsed_log.test_cases[1]['status'] == 'FAIL'
    assert len(parsed_log.keyword_executions) == 2
    print("✓ test_parse_robot_log passed")


def test_extract_error_info():
    """测试提取错误信息"""
    # 创建ParsedLog
    parsed_log = ParsedLog(
        test_cases=[
            {
                'name': 'Test Case 1',
                'status': 'PASS',
                'message': ''
            },
            {
                'name': 'Test Case 2',
                'status': 'FAIL',
                'message': 'Assertion failed: 1 != 2'
            }
        ],
        keyword_executions=[
            {
                'name': 'Log',
                'status': 'PASS',
                'messages': []
            },
            {
                'name': 'Should Be Equal',
                'status': 'FAIL',
                'messages': [
                    {'level': 'FAIL', 'text': '1 != 2'}
                ]
            }
        ]
    )
    
    agent = LogAnalysisAgent()
    error_info = agent.extract_error_info(parsed_log)
    
    assert error_info.failed_test == 'Test Case 2'
    assert error_info.failed_keyword == 'Should Be Equal'
    assert '1 != 2' in error_info.error_message
    print("✓ test_extract_error_info passed")


def test_classify_error_type():
    """测试错误分类"""
    agent = LogAnalysisAgent()
    
    # 测试关键字错误
    error_info = ErrorInfo(error_message="No keyword with name 'Invalid Keyword' found")
    error_type = agent.classify_error_type(error_info)
    assert error_type == ErrorType.KEYWORD_ERROR
    print("  ✓ Keyword error classified correctly")
    
    # 测试断言错误
    error_info = ErrorInfo(error_message="Assertion failed: expected 1 but was 2")
    error_type = agent.classify_error_type(error_info)
    assert error_type == ErrorType.ASSERTION_ERROR
    print("  ✓ Assertion error classified correctly")
    
    # 测试API错误
    error_info = ErrorInfo(error_message="HTTP Error 404: Connection refused")
    error_type = agent.classify_error_type(error_info)
    assert error_type == ErrorType.API_ERROR
    print("  ✓ API error classified correctly")
    
    # 测试超时错误
    error_info = ErrorInfo(error_message="Operation timed out after 30 seconds")
    error_type = agent.classify_error_type(error_info)
    assert error_type == ErrorType.TIMEOUT_ERROR
    print("  ✓ Timeout error classified correctly")
    
    print("✓ test_classify_error_type passed")


def test_locate_failure_point():
    """测试失败定位"""
    agent = LogAnalysisAgent()
    
    # 创建测试脚本
    script_content = """*** Test Cases ***
Test Case 1
    Log    Hello
    Should Be Equal    1    2
    Log    World
"""
    
    robot_script = RobotScript(
        file_path='test.robot',
        content=script_content
    )
    
    error_info = ErrorInfo(
        error_message="Assertion failed",
        failed_keyword="Should Be Equal",
        failed_test="Test Case 1"
    )
    
    location = agent.locate_failure_point(error_info, robot_script)
    
    assert location is not None
    assert location.keyword_name == "Should Be Equal"
    assert location.test_case_name == "Test Case 1"
    assert location.line_number > 0
    print(f"✓ test_locate_failure_point passed (line: {location.line_number})")


def test_generate_failure_report():
    """测试生成失败报告"""
    agent = LogAnalysisAgent()  # 不使用AI客户端
    
    error_info = ErrorInfo(
        error_message="Assertion failed: 1 != 2",
        failed_keyword="Should Be Equal",
        failed_test="Test Case 1",
        stack_trace="  Should Be Equal(1, 2)\n    1 != 2"
    )
    
    error_type = ErrorType.ASSERTION_ERROR
    
    from src.agents.log_analysis_agent import FailureLocation
    failure_location = FailureLocation(
        line_number=3,
        keyword_name="Should Be Equal",
        test_case_name="Test Case 1"
    )
    
    test_log = TestLog(output_xml="<robot/>")
    robot_script = RobotScript(file_path='test.robot', content='')
    
    report = agent.generate_failure_report(
        error_info, error_type, failure_location, test_log, robot_script
    )
    
    assert report.error_type == ErrorType.ASSERTION_ERROR
    assert report.error_message == "Assertion failed: 1 != 2"
    assert report.failure_line == 3
    assert report.failure_keyword == "Should Be Equal"
    assert len(report.root_cause) > 0
    assert len(report.recommended_actions) > 0
    print("✓ test_generate_failure_report passed")


def test_execute_task():
    """测试完整的任务执行流程"""
    # 创建示例output.xml
    sample_xml = """<?xml version="1.0" encoding="UTF-8"?>
<robot generator="Robot 6.0">
    <suite name="Test Suite">
        <test name="Login Test">
            <kw name="Open Browser" library="SeleniumLibrary">
                <arg>http://example.com</arg>
                <msg level="INFO">Opening browser</msg>
                <status status="PASS"/>
            </kw>
            <kw name="Invalid Keyword">
                <msg level="FAIL">No keyword with name 'Invalid Keyword' found</msg>
                <status status="FAIL"/>
            </kw>
            <status status="FAIL">No keyword with name 'Invalid Keyword' found</status>
        </test>
    </suite>
</robot>
"""
    
    agent = LogAnalysisAgent()
    
    # 创建任务
    task = Task(
        task_id='analysis_001',
        task_type='log_analysis',
        payload={
            'test_log': {
                'output_xml': sample_xml,
                'log_html': '',
                'report_html': '',
                'stdout': '',
                'stderr': '',
                'return_code': 1
            },
            'robot_script': {
                'file_path': 'test.robot',
                'content': '*** Test Cases ***\nLogin Test\n    Open Browser    http://example.com\n    Invalid Keyword',
                'test_cases': [],
                'keywords': [],
                'variables': {}
            }
        }
    )
    
    # 执行任务
    result = agent.execute_task(task)
    
    assert result.task_id == 'analysis_001'
    assert result.status == 'success'
    assert 'failure_report' in result.result
    
    failure_report = result.result['failure_report']
    assert failure_report['error_type'] == 'keyword_error'
    assert 'Invalid Keyword' in failure_report['error_message']
    
    print("✓ test_execute_task passed")
    print(f"  - Error type: {failure_report['error_type']}")
    print(f"  - Failed keyword: {failure_report['failure_keyword']}")
    print(f"  - Root cause: {failure_report['root_cause'][:50]}...")


if __name__ == '__main__':
    print("Running Log Analysis Agent tests...\n")
    
    try:
        test_parse_robot_log()
        test_extract_error_info()
        test_classify_error_type()
        test_locate_failure_point()
        test_generate_failure_report()
        test_execute_task()
        print("\n✓ All tests passed!")
    except Exception as e:
        print(f"\n✗ Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
