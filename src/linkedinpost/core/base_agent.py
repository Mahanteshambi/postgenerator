"""Base agent class for the LinkedIn Post Generation Framework."""

import asyncio
import uuid
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, List, Optional, Callable

from loguru import logger

from .config import Config, get_config
from .exceptions import AgentError
from .message import Message, MessageType, MessagePriority
from .registry import AgentRegistry, get_registry


class BaseAgent(ABC):
    """Base class for all agents in the system."""
    
    def __init__(
        self,
        name: str,
        agent_type: str,
        config: Optional[Config] = None,
        registry: Optional[AgentRegistry] = None
    ):
        self.name = name
        self.agent_type = agent_type
        self.config = config or get_config()
        self.registry = registry or get_registry()
        
        # Agent state
        self._running = False
        self._started_at: Optional[datetime] = None
        self._message_handlers: Dict[MessageType, Callable] = {}
        self._message_queue: asyncio.Queue = asyncio.Queue()
        self._task: Optional[asyncio.Task] = None
        
        # Statistics
        self._messages_processed = 0
        self._messages_failed = 0
        self._last_activity: Optional[datetime] = None
        
        # Register default message handlers
        self._register_default_handlers()
        
        # Register this agent
        self.registry.register_agent(self)
        
        logger.info(f"Initialized agent: {self.name} (type: {self.agent_type})")
    
    def _register_default_handlers(self) -> None:
        """Register default message handlers."""
        self._message_handlers[MessageType.HEALTH_CHECK] = self._handle_health_check
        self._message_handlers[MessageType.STATUS_UPDATE] = self._handle_status_update
    
    async def start(self) -> None:
        """Start the agent."""
        if self._running:
            logger.warning(f"Agent {self.name} is already running")
            return
        
        self._running = True
        self._started_at = datetime.utcnow()
        
        # Start the message processing loop
        self._task = asyncio.create_task(self._message_loop())
        
        # Call the agent-specific startup
        await self.on_start()
        
        logger.info(f"Started agent: {self.name}")
    
    async def stop(self) -> None:
        """Stop the agent."""
        if not self._running:
            logger.warning(f"Agent {self.name} is not running")
            return
        
        self._running = False
        
        # Cancel the message processing task
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        
        # Call the agent-specific shutdown
        await self.on_stop()
        
        logger.info(f"Stopped agent: {self.name}")
    
    async def _message_loop(self) -> None:
        """Main message processing loop."""
        while self._running:
            try:
                # Wait for messages with a timeout
                message = await asyncio.wait_for(
                    self._message_queue.get(), 
                    timeout=1.0
                )
                
                await self._process_message(message)
                
            except asyncio.TimeoutError:
                # No messages, continue
                continue
            except Exception as e:
                logger.error(f"Error in message loop for {self.name}: {e}")
                await asyncio.sleep(1)
    
    async def _process_message(self, message: Message) -> None:
        """Process a single message."""
        try:
            self._last_activity = datetime.utcnow()
            
            # Check if message is expired
            if message.is_expired():
                logger.warning(f"Message {message.message_id} is expired")
                return
            
            # Get the handler for this message type
            handler = self._message_handlers.get(message.message_type)
            if not handler:
                logger.warning(f"No handler for message type: {message.message_type}")
                return
            
            # Process the message
            await handler(message)
            
            # Mark as delivered
            message.mark_as_delivered()
            self._messages_processed += 1
            
            logger.debug(f"Processed message: {message}")
            
        except Exception as e:
            logger.error(f"Error processing message {message.message_id}: {e}")
            message.mark_as_failed(str(e))
            self._messages_failed += 1
            
            # Retry if possible
            if message.can_retry():
                message.increment_retry()
                await self.send_message(message)
    
    async def send_message(self, message: Message) -> None:
        """Send a message to another agent."""
        if not self._running:
            raise AgentError(f"Agent {self.name} is not running")
        
        # Get the recipient agent
        recipient = self.registry.get_agent(message.recipient)
        if not recipient:
            raise AgentError(f"Recipient agent '{message.recipient}' not found")
        
        # Set sender if not set
        if not message.sender:
            message.sender = self.name
        
        # Send the message
        await recipient._message_queue.put(message)
        message.mark_as_sent()
        
        logger.debug(f"Sent message: {message}")
    
    async def broadcast_message(
        self, 
        message_type: MessageType, 
        payload: Dict[str, Any],
        priority: MessagePriority = MessagePriority.NORMAL
    ) -> None:
        """Broadcast a message to all agents."""
        for agent_name in self.registry.list_agents():
            if agent_name != self.name:  # Don't send to self
                message = Message(
                    sender=self.name,
                    recipient=agent_name,
                    message_type=message_type,
                    priority=priority,
                    payload=payload
                )
                await self.send_message(message)
    
    def register_message_handler(
        self, 
        message_type: MessageType, 
        handler: Callable
    ) -> None:
        """Register a message handler."""
        self._message_handlers[message_type] = handler
        logger.debug(f"Registered handler for {message_type} in {self.name}")
    
    async def _handle_health_check(self, message: Message) -> None:
        """Handle health check messages."""
        response = Message(
            sender=self.name,
            recipient=message.sender,
            message_type=MessageType.HEALTH_RESPONSE,
            correlation_id=message.message_id,
            payload={
                "status": "healthy" if self._running else "unhealthy",
                "uptime": (datetime.utcnow() - self._started_at).total_seconds() 
                         if self._started_at else 0,
                "messages_processed": self._messages_processed,
                "messages_failed": self._messages_failed,
                "last_activity": self._last_activity.isoformat() 
                               if self._last_activity else None
            }
        )
        await self.send_message(response)
    
    async def _handle_status_update(self, message: Message) -> None:
        """Handle status update messages."""
        logger.info(f"Status update from {message.sender}: {message.payload}")
    
    def health_check(self) -> bool:
        """Perform a health check on this agent."""
        return (
            self._running and 
            self._task is not None and 
            not self._task.done()
        )
    
    def get_stats(self) -> Dict[str, Any]:
        """Get agent statistics."""
        return {
            "name": self.name,
            "type": self.agent_type,
            "running": self._running,
            "started_at": self._started_at.isoformat() if self._started_at else None,
            "messages_processed": self._messages_processed,
            "messages_failed": self._messages_failed,
            "last_activity": self._last_activity.isoformat() if self._last_activity else None,
            "queue_size": self._message_queue.qsize()
        }
    
    # Abstract methods to be implemented by subclasses
    
    @abstractmethod
    async def on_start(self) -> None:
        """Called when the agent starts. Override in subclasses."""
        pass
    
    @abstractmethod
    async def on_stop(self) -> None:
        """Called when the agent stops. Override in subclasses."""
        pass
    
    @abstractmethod
    async def process_content(self, content: Dict[str, Any]) -> Dict[str, Any]:
        """Process content. Override in subclasses."""
        pass
    
    def __str__(self) -> str:
        """String representation of the agent."""
        return f"Agent(name={self.name}, type={self.agent_type}, running={self._running})"
    
    def __repr__(self) -> str:
        """Detailed string representation of the agent."""
        return (
            f"Agent(name={self.name}, type={self.agent_type}, "
            f"running={self._running}, processed={self._messages_processed})"
        )
