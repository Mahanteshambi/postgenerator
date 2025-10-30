"""Agent registry for managing and discovering agents."""

from typing import Dict, List, Optional, Type

from .base_agent import BaseAgent
from .exceptions import AgentError


class AgentRegistry:
    """Registry for managing agents in the system."""
    
    def __init__(self):
        self._agents: Dict[str, BaseAgent] = {}
        self._agent_types: Dict[str, Type[BaseAgent]] = {}
    
    def register_agent(self, agent: BaseAgent) -> None:
        """Register an agent instance."""
        if agent.name in self._agents:
            raise AgentError(f"Agent '{agent.name}' is already registered")
        
        self._agents[agent.name] = agent
    
    def unregister_agent(self, agent_name: str) -> None:
        """Unregister an agent."""
        if agent_name not in self._agents:
            raise AgentError(f"Agent '{agent_name}' is not registered")
        
        del self._agents[agent_name]
    
    def get_agent(self, agent_name: str) -> Optional[BaseAgent]:
        """Get an agent by name."""
        return self._agents.get(agent_name)
    
    def list_agents(self) -> List[str]:
        """List all registered agent names."""
        return list(self._agents.keys())
    
    def get_agents_by_type(self, agent_type: str) -> List[BaseAgent]:
        """Get all agents of a specific type."""
        return [
            agent for agent in self._agents.values()
            if agent.agent_type == agent_type
        ]
    
    def is_agent_registered(self, agent_name: str) -> bool:
        """Check if an agent is registered."""
        return agent_name in self._agents
    
    def register_agent_type(self, agent_type: str, agent_class: Type[BaseAgent]) -> None:
        """Register an agent type."""
        self._agent_types[agent_type] = agent_class
    
    def create_agent(self, agent_type: str, name: str, **kwargs) -> BaseAgent:
        """Create a new agent instance of the specified type."""
        if agent_type not in self._agent_types:
            raise AgentError(f"Unknown agent type: {agent_type}")
        
        agent_class = self._agent_types[agent_type]
        return agent_class(name=name, **kwargs)
    
    def get_agent_types(self) -> List[str]:
        """Get all registered agent types."""
        return list(self._agent_types.keys())
    
    def health_check_all(self) -> Dict[str, bool]:
        """Perform health check on all registered agents."""
        results = {}
        for name, agent in self._agents.items():
            try:
                results[name] = agent.health_check()
            except Exception:
                results[name] = False
        return results
    
    def start_all_agents(self) -> None:
        """Start all registered agents."""
        for agent in self._agents.values():
            try:
                agent.start()
            except Exception as e:
                raise AgentError(f"Failed to start agent '{agent.name}': {e}")
    
    def stop_all_agents(self) -> None:
        """Stop all registered agents."""
        for agent in self._agents.values():
            try:
                agent.stop()
            except Exception as e:
                raise AgentError(f"Failed to stop agent '{agent.name}': {e}")


# Global registry instance
_registry: Optional[AgentRegistry] = None


def get_registry() -> AgentRegistry:
    """Get the global agent registry."""
    global _registry
    if _registry is None:
        _registry = AgentRegistry()
    return _registry


def set_registry(registry: AgentRegistry) -> None:
    """Set the global agent registry."""
    global _registry
    _registry = registry
