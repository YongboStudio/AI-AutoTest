# Plugins Directory

This directory contains plugin examples and custom plugins for the Robot Test Automation Agent system.

## Available Plugins

### Example Plugins

These plugins demonstrate how to create custom extensions:

1. **example_agent_plugin.py** - Example Agent plugin
   - Shows how to create a custom Agent
   - Demonstrates the basic plugin structure

2. **example_parser_plugin.py** - Example resource parser plugins
   - `CustomAPIParserPlugin` - Parses custom API document formats (.api, .custom)
   - `CustomKeywordParserPlugin` - Parses custom keyword library formats (.kw, .keywords)

3. **example_strategy_plugin.py** - Example repair strategy plugins
   - `SmartRetryStrategyPlugin` - Automatically increases timeout values
   - `KeywordSuggestionStrategyPlugin` - Suggests similar keywords when one is not found

## Using Plugins

### Loading Plugins

Plugins are automatically loaded when the system starts. To manually load plugins:

```python
from src.core.plugin_system import get_plugin_registry, PluginLoader

registry = get_plugin_registry()
loader = PluginLoader(registry)

# Load all plugins from this directory
loader.load_plugins_from_directory('plugins/')
```

### Listing Registered Plugins

```python
from src.core.plugin_system import get_plugin_registry

registry = get_plugin_registry()

print("Agents:", registry.list_agents())
print("Parsers:", registry.list_parsers())
print("Strategies:", registry.list_strategies())
```

## Creating Your Own Plugins

See the [Plugin Development Guide](../docs/plugin_development_guide.md) for detailed instructions on creating custom plugins.

### Quick Start

1. Create a new Python file in this directory
2. Import the appropriate plugin base class:
   - `AgentPlugin` for custom agents
   - `ResourceParserPlugin` for custom parsers
   - `RepairStrategyPlugin` for custom repair strategies
3. Implement the required methods
4. The plugin will be automatically loaded on system startup

### Example

```python
from src.core.plugin_system import AgentPlugin
from src.core.models import Task, TaskResult

class MyCustomAgent(AgentPlugin):
    @property
    def plugin_name(self) -> str:
        return "My Custom Agent"
    
    @property
    def plugin_version(self) -> str:
        return "1.0.0"
    
    def execute_task(self, task: Task) -> TaskResult:
        # Your implementation here
        return TaskResult(
            task_id=task.task_id,
            status='success',
            result={'message': 'Task completed'}
        )
```

## Plugin Guidelines

1. **Naming**: Use descriptive names for your plugin files and classes
2. **Documentation**: Add docstrings to explain what your plugin does
3. **Error Handling**: Include proper exception handling
4. **Testing**: Test your plugins thoroughly before deployment
5. **Dependencies**: Document any external dependencies your plugin requires

## Troubleshooting

### Plugin Not Loading

- Check that your plugin file doesn't start with underscore (_)
- Ensure your plugin class inherits from the correct base class
- Look for error messages in the logs

### Plugin Not Working

- Verify that required methods are implemented
- Check the plugin is registered: `registry.list_*()` methods
- Enable debug logging to see detailed error messages

## Contributing

If you've created a useful plugin, consider contributing it back to the project!

1. Ensure it follows the plugin guidelines
2. Add documentation and examples
3. Submit a pull request

## Support

For questions or issues with plugins:

1. Check the [Plugin Development Guide](../docs/plugin_development_guide.md)
2. Review the example plugins in this directory
3. Open an issue on the project repository
