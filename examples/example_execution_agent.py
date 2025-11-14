"""示例：使用Execution Agent执行Robot测试"""
import sys
import os
import tempfile

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.agents.execution_agent import ExecutionAgent
from src.core.models import Task


def main():
    """演示Execution Agent的使用"""
    
    # 创建一个简单的Robot测试脚本
    robot_script_content = """*** Test Cases ***
Example Test Case
    Log    Hello from Robot Framework!
    Should Be Equal    ${1}    ${1}
    Log    Test completed successfully
"""
    
    # 保存到临时文件
    with tempfile.NamedTemporaryFile(mode='w', suffix='.robot', delete=False, encoding='utf-8') as f:
        f.write(robot_script_content)
        script_path = f.name
    
    print(f"Created test script: {script_path}\n")
    
    try:
        # 创建Execution Agent
        agent = ExecutionAgent()
        print("✓ Execution Agent initialized\n")
        
        # 创建执行任务
        task = Task(
            task_id='demo_001',
            task_type='execution',
            payload={
                'script_path': script_path,
                'test_id': 'demo_test_001'
            }
        )
        
        print("Executing Robot test...\n")
        print("=" * 70)
        
        # 执行任务
        result = agent.execute_task(task)
        
        print("=" * 70)
        print(f"\n✓ Task completed with status: {result.status}\n")
        
        # 显示执行结果
        if result.status == 'success':
            exec_result = result.result
            print("Execution Details:")
            print(f"  - Test ID: {exec_result.get('test_id')}")
            print(f"  - Status: {exec_result.get('status')}")
            print(f"  - Duration: {exec_result.get('duration'):.2f} seconds")
            print(f"  - Test Cases: {exec_result.get('statistics', {}).get('test_cases', 0)}")
            print(f"  - Output Directory: {exec_result.get('statistics', {}).get('output_dir', 'N/A')}")
            
            # 显示日志信息
            test_log = exec_result.get('test_log', {})
            print(f"\nLog Files Generated:")
            print(f"  - output.xml: {len(test_log.get('output_xml', ''))} bytes")
            print(f"  - log.html: {len(test_log.get('log_html', ''))} bytes")
            print(f"  - report.html: {len(test_log.get('report_html', ''))} bytes")
        else:
            print(f"Error: {result.error_message}")
    
    finally:
        # 清理临时文件
        if os.path.exists(script_path):
            os.unlink(script_path)
            print(f"\nCleaned up temporary file: {script_path}")


if __name__ == '__main__':
    main()
