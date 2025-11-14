"""测试run_robot_test方法"""
import os
import sys
import tempfile
from pathlib import Path

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.agents.execution_agent import ExecutionAgent
from src.core.models import RobotScript


def test_run_robot_test_success():
    """测试成功执行Robot测试"""
    # 创建临时测试脚本
    with tempfile.NamedTemporaryFile(mode='w', suffix='.robot', delete=False, encoding='utf-8') as f:
        f.write("""*** Test Cases ***
Passing Test
    Log    This test should pass
    Should Be Equal    1    1
""")
        temp_file = f.name
    
    try:
        agent = ExecutionAgent()
        script = agent.load_robot_script(temp_file)
        
        # 创建临时输出目录
        with tempfile.TemporaryDirectory() as output_dir:
            return_code = agent.run_robot_test(script, output_dir)
            
            # 验证返回码为0（成功）
            assert return_code == 0, f"Expected return code 0, got {return_code}"
            
            # 验证输出文件存在
            assert os.path.exists(os.path.join(output_dir, "output.xml"))
            assert os.path.exists(os.path.join(output_dir, "log.html"))
            assert os.path.exists(os.path.join(output_dir, "report.html"))
            
            print("✓ test_run_robot_test_success passed")
    finally:
        os.unlink(temp_file)


def test_run_robot_test_failure():
    """测试失败的Robot测试"""
    # 创建临时测试脚本（包含会失败的断言）
    with tempfile.NamedTemporaryFile(mode='w', suffix='.robot', delete=False, encoding='utf-8') as f:
        f.write("""*** Test Cases ***
Failing Test
    Log    This test should fail
    Should Be Equal    1    2
""")
        temp_file = f.name
    
    try:
        agent = ExecutionAgent()
        script = agent.load_robot_script(temp_file)
        
        # 创建临时输出目录
        with tempfile.TemporaryDirectory() as output_dir:
            return_code = agent.run_robot_test(script, output_dir)
            
            # 验证返回码非0（失败）
            assert return_code != 0, f"Expected non-zero return code, got {return_code}"
            
            # 验证输出文件仍然存在
            assert os.path.exists(os.path.join(output_dir, "output.xml"))
            
            print(f"✓ test_run_robot_test_failure passed (return code: {return_code})")
    finally:
        os.unlink(temp_file)


def test_run_robot_test_with_temp_dir():
    """测试使用临时目录执行Robot测试"""
    # 创建临时测试脚本
    with tempfile.NamedTemporaryFile(mode='w', suffix='.robot', delete=False, encoding='utf-8') as f:
        f.write("""*** Test Cases ***
Simple Test
    Log    Testing with temp directory
""")
        temp_file = f.name
    
    try:
        agent = ExecutionAgent()
        script = agent.load_robot_script(temp_file)
        
        # 不指定输出目录，应该使用临时目录
        return_code = agent.run_robot_test(script)
        
        # 验证返回码为0（成功）
        assert return_code == 0, f"Expected return code 0, got {return_code}"
        
        print("✓ test_run_robot_test_with_temp_dir passed")
    finally:
        os.unlink(temp_file)


def test_capture_logs_success():
    """测试成功捕获日志"""
    # 创建临时测试脚本
    with tempfile.NamedTemporaryFile(mode='w', suffix='.robot', delete=False, encoding='utf-8') as f:
        f.write("""*** Test Cases ***
Test With Logs
    Log    This is a test log message
    Should Be Equal    1    1
""")
        temp_file = f.name
    
    try:
        agent = ExecutionAgent()
        script = agent.load_robot_script(temp_file)
        
        # 创建临时输出目录
        with tempfile.TemporaryDirectory() as output_dir:
            return_code = agent.run_robot_test(script, output_dir)
            
            # 捕获日志
            test_log = agent.capture_logs(output_dir, return_code)
            
            # 验证TestLog对象
            assert test_log is not None, "TestLog should not be None"
            assert test_log.return_code == 0, f"Expected return code 0, got {test_log.return_code}"
            
            # 验证output.xml内容
            assert len(test_log.output_xml) > 0, "output.xml should not be empty"
            assert "<?xml" in test_log.output_xml, "output.xml should contain XML content"
            
            # 验证log.html内容
            assert len(test_log.log_html) > 0, "log.html should not be empty"
            assert "<html" in test_log.log_html.lower(), "log.html should contain HTML content"
            
            # 验证report.html内容
            assert len(test_log.report_html) > 0, "report.html should not be empty"
            assert "<html" in test_log.report_html.lower(), "report.html should contain HTML content"
            
            print("✓ test_capture_logs_success passed")
    finally:
        os.unlink(temp_file)


def test_capture_logs_failure():
    """测试捕获失败测试的日志"""
    # 创建临时测试脚本（包含会失败的断言）
    with tempfile.NamedTemporaryFile(mode='w', suffix='.robot', delete=False, encoding='utf-8') as f:
        f.write("""*** Test Cases ***
Failing Test With Logs
    Log    This test will fail
    Should Be Equal    1    2    Expected failure
""")
        temp_file = f.name
    
    try:
        agent = ExecutionAgent()
        script = agent.load_robot_script(temp_file)
        
        # 创建临时输出目录
        with tempfile.TemporaryDirectory() as output_dir:
            return_code = agent.run_robot_test(script, output_dir)
            
            # 捕获日志
            test_log = agent.capture_logs(output_dir, return_code)
            
            # 验证TestLog对象
            assert test_log is not None, "TestLog should not be None"
            assert test_log.return_code != 0, f"Expected non-zero return code, got {test_log.return_code}"
            
            # 验证日志包含失败信息
            assert len(test_log.output_xml) > 0, "output.xml should not be empty"
            assert "FAIL" in test_log.output_xml or "fail" in test_log.output_xml, "output.xml should contain failure information"
            
            print(f"✓ test_capture_logs_failure passed (return code: {test_log.return_code})")
    finally:
        os.unlink(temp_file)


def test_capture_logs_missing_files():
    """测试捕获日志时部分文件缺失的情况"""
    agent = ExecutionAgent()
    
    # 创建临时输出目录但不生成任何文件
    with tempfile.TemporaryDirectory() as output_dir:
        # 捕获日志（文件不存在）
        test_log = agent.capture_logs(output_dir, return_code=0)
        
        # 验证TestLog对象存在但内容为空
        assert test_log is not None, "TestLog should not be None"
        assert test_log.output_xml == "", "output.xml should be empty when file doesn't exist"
        assert test_log.log_html == "", "log.html should be empty when file doesn't exist"
        assert test_log.report_html == "", "report.html should be empty when file doesn't exist"
        assert test_log.return_code == 0, "return_code should be preserved"
        
        print("✓ test_capture_logs_missing_files passed")


if __name__ == '__main__':
    print("Running run_robot_test tests...\n")
    
    try:
        test_run_robot_test_success()
        test_run_robot_test_failure()
        test_run_robot_test_with_temp_dir()
        test_capture_logs_success()
        test_capture_logs_failure()
        test_capture_logs_missing_files()
        print("\n✓ All tests passed!")
    except Exception as e:
        print(f"\n✗ Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
