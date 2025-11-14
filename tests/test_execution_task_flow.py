"""测试Execution Agent的完整任务执行流程"""
import os
import sys
import tempfile

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.agents.execution_agent import ExecutionAgent
from src.core.models import Task


def test_execute_task_success():
    """测试成功的任务执行流程"""
    # 创建一个会成功的测试脚本
    with tempfile.NamedTemporaryFile(mode='w', suffix='.robot', delete=False, encoding='utf-8') as f:
        f.write("""*** Test Cases ***
Successful Test
    Log    This test will pass
    Should Be Equal    1    1
""")
        temp_file = f.name
    
    try:
        agent = ExecutionAgent()
        
        task = Task(
            task_id='test_success_001',
            task_type='execution',
            payload={'script_path': temp_file}
        )
        
        result = agent.execute_task(task)
        
        assert result.task_id == 'test_success_001'
        assert result.status == 'success'
        assert 'execution_result' in result.result
        
        exec_result = result.result['execution_result']
        assert exec_result['status'] == 'PASS'
        assert exec_result['statistics']['return_code'] == 0
        assert 'test_log' in exec_result
        assert len(exec_result['test_log']['output_xml']) > 0
        
        print("✓ test_execute_task_success passed")
        print(f"  - Duration: {exec_result['duration']:.2f}s")
        
    finally:
        os.unlink(temp_file)


def test_execute_task_failure():
    """测试失败的任务执行流程"""
    # 创建一个会失败的测试脚本
    with tempfile.NamedTemporaryFile(mode='w', suffix='.robot', delete=False, encoding='utf-8') as f:
        f.write("""*** Test Cases ***
Failing Test
    Log    This test will fail
    Should Be Equal    1    2    This assertion will fail
""")
        temp_file = f.name
    
    try:
        agent = ExecutionAgent()
        
        task = Task(
            task_id='test_failure_001',
            task_type='execution',
            payload={'script_path': temp_file}
        )
        
        result = agent.execute_task(task)
        
        assert result.task_id == 'test_failure_001'
        assert result.status == 'failure'
        assert 'execution_result' in result.result
        
        exec_result = result.result['execution_result']
        assert exec_result['status'] == 'FAIL'
        assert exec_result['statistics']['return_code'] != 0
        assert 'test_log' in exec_result
        
        print("✓ test_execute_task_failure passed")
        print(f"  - Status: {exec_result['status']}")
        print(f"  - Return code: {exec_result['statistics']['return_code']}")
        
    finally:
        os.unlink(temp_file)


def test_execute_task_validation_error():
    """测试验证失败的任务执行流程"""
    # 创建一个语法错误的测试脚本
    with tempfile.NamedTemporaryFile(mode='w', suffix='.robot', delete=False, encoding='utf-8') as f:
        f.write("")  # 空文件
        temp_file = f.name
    
    try:
        agent = ExecutionAgent()
        
        task = Task(
            task_id='test_validation_001',
            task_type='execution',
            payload={'script_path': temp_file}
        )
        
        result = agent.execute_task(task)
        
        assert result.task_id == 'test_validation_001'
        assert result.status == 'failure'
        assert result.error_message is not None
        assert 'validation' in result.error_message.lower() or 'empty' in result.error_message.lower()
        
        print("✓ test_execute_task_validation_error passed")
        print(f"  - Error: {result.error_message}")
        
    finally:
        os.unlink(temp_file)


def test_execute_task_missing_script():
    """测试脚本文件不存在的情况"""
    agent = ExecutionAgent()
    
    task = Task(
        task_id='test_missing_001',
        task_type='execution',
        payload={'script_path': '/nonexistent/path/test.robot'}
    )
    
    result = agent.execute_task(task)
    
    assert result.task_id == 'test_missing_001'
    assert result.status == 'error'
    assert result.error_message is not None
    
    print("✓ test_execute_task_missing_script passed")
    print(f"  - Error: {result.error_message}")


def test_execute_task_with_output_dir():
    """测试指定输出目录的任务执行"""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.robot', delete=False, encoding='utf-8') as f:
        f.write("""*** Test Cases ***
Test With Output Dir
    Log    Testing with custom output directory
""")
        temp_file = f.name
    
    output_dir = tempfile.mkdtemp(prefix="test_output_")
    
    try:
        agent = ExecutionAgent()
        
        task = Task(
            task_id='test_output_001',
            task_type='execution',
            payload={
                'script_path': temp_file,
                'output_dir': output_dir
            }
        )
        
        result = agent.execute_task(task)
        
        assert result.status == 'success'
        exec_result = result.result['execution_result']
        assert exec_result['statistics']['output_directory'] == output_dir
        
        # 验证输出文件存在
        assert os.path.exists(os.path.join(output_dir, 'output.xml'))
        assert os.path.exists(os.path.join(output_dir, 'log.html'))
        assert os.path.exists(os.path.join(output_dir, 'report.html'))
        
        print("✓ test_execute_task_with_output_dir passed")
        print(f"  - Output directory: {output_dir}")
        
    finally:
        os.unlink(temp_file)
        # 清理输出目录
        import shutil
        if os.path.exists(output_dir):
            shutil.rmtree(output_dir)


if __name__ == '__main__':
    print("Running Execution Agent Task Flow tests...\n")
    
    try:
        test_execute_task_success()
        test_execute_task_failure()
        test_execute_task_validation_error()
        test_execute_task_missing_script()
        test_execute_task_with_output_dir()
        print("\n✓ All task flow tests passed!")
    except Exception as e:
        print(f"\n✗ Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
