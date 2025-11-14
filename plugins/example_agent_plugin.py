"""示例Agent插件"""
from src.core.plugin_system import AgentPlugin
from src.core.models import Task, TaskResult


class ExampleAgentPlugin(AgentPlugin):
    """示例Agent插件，演示如何创建自定义Agent"""
    
    @property
    def plugin_name(self) -> str:
        return "示例Agent"
    
    @property
    def plugin_version(self) -> str:
        return "1.0.0"
    
    @property
    def plugin_description(self) -> str:
        return "演示插件系统的示例Agent插件"
    
    def execute_task(self, task: Task) -> TaskResult:
        """执行任务
        
        这个示例Agent简单地返回任务信息
        """
        result = {
            'message': f'示例Agent处理了任务 {task.task_id}',
            'task_type': task.task_type,
            'payload': task.payload
        }
        
        return TaskResult(
            task_id=task.task_id,
            status='success',
            result=result
        )
