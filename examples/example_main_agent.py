"""Main Agent使用示例"""
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.core.config import ConfigManager
from src.core.ai_client import AIModelClient
from src.core.resource_manager import ResourceManager
from src.core.message_bus import InMemoryMessageBus
from src.agents.main_agent import MainAgent
from src.agents.execution_agent import ExecutionAgent
from src.agents.log_analysis_agent import LogAnalysisAgent
from src.agents.repair_agent import RepairAgent


def main():
    """Main Agent示例"""
    print("=" * 80)
    print("Main Agent Example")
    print("=" * 80)
    
    # 1. 加载配置
    config_manager = ConfigManager("config.yaml")
    config = config_manager.load_config()
    print(f"✓ Configuration loaded from config.yaml")
    
    # 2. 初始化AI客户端
    ai_client = AIModelClient(config.ai_model)
    print(f"✓ AI Model Client initialized")
    
    # 3. 初始化资源管理器
    resource_manager = ResourceManager(config.project_path, config.resource_manager)
    resource_manager.initialize()
    print(f"✓ Resource Manager initialized")
    print(f"  - API documents: {len(resource_manager.api_documents)}")
    print(f"  - Keyword libraries: {len(resource_manager.keyword_libraries)}")
    
    # 4. 初始化消息总线
    message_bus = InMemoryMessageBus()
    print(f"✓ Message Bus initialized")
    
    # 5. 创建并注册各个Agent
    execution_agent = ExecutionAgent(config)
    log_analysis_agent = LogAnalysisAgent(config, ai_client)
    repair_agent = RepairAgent(config, ai_client, resource_manager)
    
    message_bus.register_agent('execution_agent', execution_agent)
    message_bus.register_agent('log_analysis_agent', log_analysis_agent)
    message_bus.register_agent('repair_agent', repair_agent)
    print(f"✓ Agents registered to message bus")
    
    # 6. 创建Main Agent
    main_agent = MainAgent(config, ai_client, resource_manager, message_bus)
    print(f"✓ Main Agent created")
    
    # 7. 准备测试案例
    test_case = """
测试场景：用户登录功能测试

描述：验证用户能够使用正确的用户名和密码成功登录系统

步骤1：打开登录页面
步骤2：输入用户名 "test_user"
步骤3：输入密码 "test_password"
步骤4：点击登录按钮

预期结果：
- 用户成功登录
- 页面跳转到首页
- 显示用户名
"""
    
    print("\n" + "=" * 80)
    print("Test Case:")
    print("=" * 80)
    print(test_case)
    
    # 8. 处理测试案例
    print("\n" + "=" * 80)
    print("Processing Test Case...")
    print("=" * 80)
    
    try:
        result = main_agent.process_manual_test_case(test_case)
        
        print("\n" + "=" * 80)
        print("Execution Result:")
        print("=" * 80)
        print(f"Test ID: {result.test_id}")
        print(f"Status: {result.status}")
        print(f"Duration: {result.duration:.2f}s")
        print(f"Retry Count: {result.statistics.get('retry_count', 0)}")
        print(f"Final Phase: {result.statistics.get('final_phase', 'N/A')}")
        
        if result.status == 'PASS':
            print("\n✓ Test PASSED!")
        else:
            print(f"\n✗ Test FAILED or ERROR")
            if 'error' in result.statistics:
                print(f"Error: {result.statistics['error']}")
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # 9. 清理资源
        message_bus.shutdown()
        ai_client.close()
        print("\n✓ Resources cleaned up")


if __name__ == "__main__":
    main()
