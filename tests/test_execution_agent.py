"""测试Execution Agent的基本功能"""
import os
import sys
import tempfile
from pathlib import Path

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.agents.execution_agent import ExecutionAgent, ValidationResult
from src.core.models import Task, RobotScript


def test_load_robot_script():
    """测试加载Robot脚本"""
    # 创建临时测试脚本
    with tempfile.NamedTemporaryFile(mode='w', suffix='.robot', delete=False, encoding='utf-8') as f:
        f.write("""*** Test Cases ***
Simple Test
    Log    Hello World
""")
        temp_file = f.name
    
    try:
        agent = ExecutionAgent()
        script = agent.load_robot_script(temp_file)
        
        assert script.file_path == temp_file
        assert "Hello World" in script.content
        print("✓ test_load_robot_script passed")
    finally:
        os.unlink(temp_file)


def test_validate_syntax():
    """测试语法验证"""
    # 创建临时测试脚本
    with tempfile.NamedTemporaryFile(mode='w', suffix='.robot', delete=False, encoding='utf-8') as f:
        f.write("""*** Test Cases ***
Valid Test Case
    Log    This is valid
    Should Be Equal    1    1
""")
        temp_file = f.name
    
    try:
        agent = ExecutionAgent()
        script = agent.load_robot_script(temp_file)
        result = agent.validate_syntax(script)
        
        assert result.is_valid == True
        assert len(script.test_cases) > 0
        print("✓ test_validate_syntax passed")
    finally:
        os.unlink(temp_file)


def test_execute_task():
    """测试完整的任务执行流程"""
    # 创建临时测试脚本
    with tempfile.NamedTemporaryFile(mode='w', suffix='.robot', delete=False, encoding='utf-8') as f:
        f.write("""*** Test Cases ***
Test Execution
    Log    Testing execution agent
    Should Be Equal    ${1}    ${1}
""")
        temp_file = f.name
    
    try:
        agent = ExecutionAgent()
        
        # 创建任务
        task = Task(
            task_id='test_001',
            task_type='execution',
            payload={
                'script_path': temp_file
            }
        )
        
        # 执行任务
        result = agent.execute_task(task)
        
        assert result.task_id == 'test_001'
        assert result.status in ['success', 'failure', 'error']
        print(f"✓ test_execute_task passed (status: {result.status})")
        
        # 验证ExecutionResult在结果中
        if result.status in ['success', 'failure']:
            assert 'execution_result' in result.result
            exec_result = result.result['execution_result']
            print(f"  - Test status: {exec_result.get('status')}")
            print(f"  - Duration: {exec_result.get('duration'):.2f}s")
            print(f"  - Return code: {exec_result.get('statistics', {}).get('return_code')}")
            
            # 验证ExecutionResult包含必要字段
            assert 'test_id' in exec_result
            assert 'status' in exec_result
            assert 'start_time' in exec_result
            assert 'end_time' in exec_result
            assert 'duration' in exec_result
            assert 'test_log' in exec_result
    finally:
        os.unlink(temp_file)


if __name__ == '__main__':
    print("Running Execution Agent tests...\n")
    
    try:
        test_load_robot_script()
        test_validate_syntax()
        test_execute_task()
        print("\n✓ All tests passed!")
    except Exception as e:
        print(f"\n✗ Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
