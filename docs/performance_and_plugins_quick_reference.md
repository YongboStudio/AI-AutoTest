# Performance & Plugins Quick Reference

## Performance Optimizations

### Smart Caching

```python
from src.core.performance import SmartCache

# Create cache
cache = SmartCache(max_size=1000, default_ttl=3600)

# Store value
cache.set('key', 'value', ttl=300)

# Retrieve value
value = cache.get('key')

# Get statistics
stats = cache.get_stats()
# Returns: {'size': 1, 'hits': 5, 'misses': 2, 'hit_rate': 0.71}
```

### Parallel Execution

```python
from src.core.performance import ParallelExecutor

# Create executor
executor = ParallelExecutor(max_workers=4)

# Execute tasks in parallel
def process_item(item):
    return item * 2

results = executor.execute_parallel(process_item, [1, 2, 3, 4, 5])
```

### Enhanced Resource Manager

```python
from src.core.enhanced_resource_manager import EnhancedResourceManager

# Create manager
manager = EnhancedResourceManager(project_path, config)

# Initialize (parallel scanning)
manager.initialize()

# Get performance stats
perf_stats = manager.get_performance_stats()
cache_stats = manager.get_cache_stats()
```

### Enhanced AI Client

```python
from src.core.enhanced_ai_client import EnhancedAIModelClient

# Create client with caching
client = EnhancedAIModelClient(config, enable_cache=True)

# Make request (cached automatically)
response = client.chat_completion(messages, use_cache=True)

# Get cache stats
stats = client.get_cache_stats()
```

### Parallel Main Agent

```python
from src.agents.parallel_main_agent import ParallelMainAgent

# Create agent
agent = ParallelMainAgent(config, ai_client, resource_manager, 
                         message_bus, max_workers=4)

# Process multiple test cases
results = agent.process_multiple_test_cases(test_cases)

# Get performance stats
stats = agent.get_performance_stats()
```

## Plugin System

### Loading Plugins

```python
from src.core.plugin_system import get_plugin_registry, PluginLoader

# Get registry
registry = get_plugin_registry()

# Create loader
loader = PluginLoader(registry)

# Load from directory
count = loader.load_plugins_from_directory('plugins/')

# Load single file
plugin = loader.load_plugin_from_file('plugins/my_plugin.py')
```

### Creating Agent Plugin

```python
from src.core.plugin_system import AgentPlugin
from src.core.models import Task, TaskResult

class MyAgent(AgentPlugin):
    @property
    def plugin_name(self) -> str:
        return "My Agent"
    
    @property
    def plugin_version(self) -> str:
        return "1.0.0"
    
    def execute_task(self, task: Task) -> TaskResult:
        # Your logic here
        return TaskResult(
            task_id=task.task_id,
            status='success',
            result={'data': 'result'}
        )
```

### Creating Parser Plugin

```python
from src.core.plugin_system import ResourceParserPlugin
from src.core.models import APISpec, KeywordSpec

class MyParser(ResourceParserPlugin):
    @property
    def plugin_name(self) -> str:
        return "My Parser"
    
    @property
    def plugin_version(self) -> str:
        return "1.0.0"
    
    @property
    def supported_extensions(self) -> list:
        return ['.custom']
    
    def parse_api_document(self, file_path: str) -> list:
        # Parse and return list of APISpec
        return []
    
    def parse_keyword_library(self, file_path: str) -> list:
        # Parse and return list of KeywordSpec
        return []
```

### Creating Strategy Plugin

```python
from src.core.plugin_system import RepairStrategyPlugin
from src.core.models import FailureReport, ScriptPatch, RepairStrategy

class MyStrategy(RepairStrategyPlugin):
    @property
    def plugin_name(self) -> str:
        return "My Strategy"
    
    @property
    def plugin_version(self) -> str:
        return "1.0.0"
    
    @property
    def strategy_name(self) -> str:
        return "my_strategy"
    
    def can_handle(self, failure_report: FailureReport) -> bool:
        # Return True if this strategy can handle the failure
        return True
    
    def generate_fix(self, failure_report: FailureReport, 
                    script_content: str,
                    available_keywords: list, 
                    available_apis: list) -> ScriptPatch:
        # Generate and return ScriptPatch
        return ScriptPatch(
            strategy=RepairStrategy.KEYWORD_REPLACEMENT,
            line_number=1,
            old_content='old',
            new_content='new',
            explanation='Fixed'
        )
```

### Using Plugin-Aware Components

```python
from src.core.plugin_aware_resource_manager import PluginAwareResourceManager
from src.agents.plugin_aware_repair_agent import PluginAwareRepairAgent

# Create plugin-aware resource manager
resource_manager = PluginAwareResourceManager(project_path, config)

# Create plugin-aware repair agent
repair_agent = PluginAwareRepairAgent(config, ai_client, resource_manager)

# These will automatically use registered plugins
```

### Querying Plugins

```python
from src.core.plugin_system import get_plugin_registry

registry = get_plugin_registry()

# List all plugins
agents = registry.list_agents()
parsers = registry.list_parsers()
strategies = registry.list_strategies()

# Get specific plugin
agent = registry.get_agent('my_agent')
parser = registry.get_parser('my_parser')
strategy = registry.get_strategy('my_strategy')

# Get parser by extension
parser = registry.get_parser_by_extension('.custom')

# Get strategy for failure
strategy = registry.get_strategy_for_failure(failure_report)
```

### Registering Plugins

```python
from src.core.plugin_system import get_plugin_registry

registry = get_plugin_registry()

# Register plugins
registry.register_agent('my_agent', agent_instance)
registry.register_parser('my_parser', parser_instance)
registry.register_strategy('my_strategy', strategy_instance)

# Unregister plugins
registry.unregister_agent('my_agent')
registry.unregister_parser('my_parser')
registry.unregister_strategy('my_strategy')
```

## Performance Tips

1. **Enable Caching** - Use `enable_cache=True` for AI client
2. **Parallel Processing** - Use `ParallelMainAgent` for batch operations
3. **Resource Caching** - Use `EnhancedResourceManager` for faster lookups
4. **Monitor Performance** - Check stats regularly with `get_performance_stats()`
5. **Adjust Workers** - Tune `max_workers` based on CPU cores

## Plugin Tips

1. **File Naming** - Don't start plugin files with underscore
2. **Error Handling** - Add try-except in plugin methods
3. **Documentation** - Add docstrings to all plugin classes
4. **Testing** - Test plugins independently before deployment
5. **Versioning** - Use semantic versioning (major.minor.patch)

## Common Issues

### Cache Not Working
- Check TTL hasn't expired
- Verify cache is enabled
- Check cache size limit

### Plugin Not Loading
- Ensure file doesn't start with `_`
- Check plugin inherits correct base class
- Look for errors in logs

### Performance Not Improved
- Verify parallel execution is enabled
- Check worker count is appropriate
- Monitor cache hit rate

## Examples

See `examples/example_performance_and_plugins.py` for complete working examples.

## Documentation

- Full guide: `docs/plugin_development_guide.md`
- Summary: `docs/performance_and_plugins_summary.md`
- Plugin README: `plugins/README.md`
