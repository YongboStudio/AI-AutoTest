"""示例：使用Log Analysis Agent分析测试失败"""
import os
import sys
import tempfile

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.agents.execution_agent import ExecutionAgent
from src.agents.log_analysis_agent import LogAnalysisAgent
from src.core.models import Task


def main():
    print("=" * 60)
    print("Log Analysis Agent 示例")
    print("=" * 60)
    print()
    
    # 创建一个会失败的测试脚本
    test_script = """*** Test Cases ***
Login Test
    Log    Starting login test
    Should Be Equal    1    2    # 这会失败
    Log    This line won't execute
"""
    
    # 保存到临时文件
    with tempfile.NamedTemporaryFile(mode='w', suffix='.robot', delete=False, encoding='utf-8') as f:
        f.write(test_script)
        script_path = f.name
    
    try:
        print("步骤 1: 执行测试脚本")
        print("-" * 60)
        
        # 创建执行Agent
        exec_agent = ExecutionAgent()
        
        # 创建执行任务
        exec_task = Task(
            task_id='exec_001',
            task_type='execution',
            payload={'script_path': script_path}
        )
        
        # 执行测试
        exec_result = exec_agent.execute_task(exec_task)
        
        if exec_result.status in ['success', 'failure']:
            execution_result = exec_result.result['execution_result']
            print(f"测试状态: {execution_result['status']}")
            print(f"执行时间: {execution_result['duration']:.2f}秒")
            print()
            
            if execution_result['status'] == 'FAIL':
                print("步骤 2: 分析测试失败")
                print("-" * 60)
                
                # 创建日志分析Agent
                analysis_agent = LogAnalysisAgent()
                
                # 创建分析任务
                analysis_task = Task(
                    task_id='analysis_001',
                    task_type='log_analysis',
                    payload={
                        'test_log': execution_result['test_log'],
                        'robot_script': {
                            'file_path': script_path,
                            'content': test_script,
                            'test_cases': [],
                            'keywords': [],
                            'variables': {}
                        }
                    }
                )
                
                # 执行分析
                analysis_result = analysis_agent.execute_task(analysis_task)
                
                if analysis_result.status == 'success':
                    failure_report = analysis_result.result['failure_report']
                    
                    print(f"错误类型: {failure_report['error_type']}")
                    print(f"失败行号: {failure_report['failure_line']}")
                    print(f"失败关键字: {failure_report['failure_keyword']}")
                    print(f"错误消息: {failure_report['error_message']}")
                    print()
                    print(f"根本原因:")
                    print(f"  {failure_report['root_cause']}")
                    print()
                    print(f"修复建议:")
                    for i, action in enumerate(failure_report['recommended_actions'], 1):
                        print(f"  {i}. {action}")
                    print()
                    
                    print("步骤 3: 查看堆栈跟踪")
                    print("-" * 60)
                    if failure_report['stack_trace']:
                        print(failure_report['stack_trace'])
                    else:
                        print("(无堆栈跟踪信息)")
                    
                else:
                    print(f"分析失败: {analysis_result.error_message}")
            else:
                print("测试通过，无需分析")
        else:
            print(f"执行失败: {exec_result.error_message}")
    
    finally:
        # 清理临时文件
        if os.path.exists(script_path):
            os.unlink(script_path)
    
    print()
    print("=" * 60)
    print("示例完成")
    print("=" * 60)


if __name__ == '__main__':
    main()
