"""Orchestration agent for managing the complete workflow."""

import asyncio
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from loguru import logger

from ..core.base_agent import BaseAgent
from ..core.config import Config, get_config
from ..core.exceptions import OrchestrationError
from ..core.message import Message, MessageType, MessagePriority
from ..storage.content_manager import ContentManager


class OrchestrationAgent(BaseAgent):
    """Agent responsible for orchestrating the complete workflow."""
    
    def __init__(
        self,
        name: str = "orchestration_agent",
        config: Optional[Config] = None,
        content_manager: Optional[ContentManager] = None
    ):
        super().__init__(name, "orchestration", config)
        self.content_manager = content_manager or ContentManager(self.config)
        
        # Workflow tracking
        self.active_workflows: Dict[str, Dict[str, Any]] = {}
        self.workflow_history: List[Dict[str, Any]] = []
        
        # Register message handlers
        self.register_message_handler(
            MessageType.START_WORKFLOW,
            self._handle_start_workflow
        )
        self.register_message_handler(
            MessageType.STOP_WORKFLOW,
            self._handle_stop_workflow
        )
        self.register_message_handler(
            MessageType.POST_GENERATED,
            self._handle_post_generated
        )
        self.register_message_handler(
            MessageType.ERROR_REPORT,
            self._handle_error_report
        )
        
        logger.info(f"Initialized OrchestrationAgent: {self.name}")
    
    async def on_start(self) -> None:
        """Initialize orchestration agent."""
        logger.info(f"Started OrchestrationAgent: {self.name}")
    
    async def on_stop(self) -> None:
        """Cleanup orchestration agent."""
        # Stop all active workflows
        for workflow_id in list(self.active_workflows.keys()):
            await self._stop_workflow(workflow_id)
        
        logger.info(f"Stopped OrchestrationAgent: {self.name}")
    
    async def process_content(self, content: Dict[str, Any]) -> Dict[str, Any]:
        """Process a complete workflow from start to finish."""
        try:
            # Create workflow
            workflow_id = await self._create_workflow(content)
            
            # Start the workflow
            result = await self._execute_workflow(workflow_id, content)
            
            return result
            
        except Exception as e:
            logger.error(f"Error processing workflow: {e}")
            raise OrchestrationError(f"Failed to process workflow: {e}")
    
    async def _create_workflow(self, content: Dict[str, Any]) -> str:
        """Create a new workflow."""
        try:
            workflow_id = str(uuid.uuid4())
            
            workflow_data = {
                "workflow_id": workflow_id,
                "status": "created",
                "created_at": datetime.utcnow(),
                "input_data": content,
                "steps": [],
                "current_step": 0,
                "results": {},
                "errors": []
            }
            
            # Store in database
            await self.content_manager.create_workflow_run(
                workflow_type="linkedin_post_generation",
                input_data=content
            )
            
            self.active_workflows[workflow_id] = workflow_data
            
            logger.info(f"Created workflow: {workflow_id}")
            return workflow_id
            
        except Exception as e:
            raise OrchestrationError(f"Failed to create workflow: {e}")
    
    async def _execute_workflow(self, workflow_id: str, content: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the complete workflow."""
        try:
            workflow = self.active_workflows[workflow_id]
            workflow["status"] = "running"
            
            # Step 1: Scraping
            await self._execute_scraping_step(workflow_id, content)
            
            # Wait for scraping to complete
            content_id = await self._wait_for_step_completion(workflow_id, "scraping")
            
            # Step 2: Processing
            await self._execute_processing_step(workflow_id, content_id)
            
            # Wait for processing to complete
            await self._wait_for_step_completion(workflow_id, "processing")
            
            # Step 3: Generation
            await self._execute_generation_step(workflow_id, content_id)
            
            # Wait for generation to complete
            posts = await self._wait_for_step_completion(workflow_id, "generation")
            
            # Complete workflow
            await self._complete_workflow(workflow_id, posts)
            
            return {
                "workflow_id": workflow_id,
                "status": "completed",
                "content_id": content_id,
                "posts": posts
            }
            
        except Exception as e:
            await self._fail_workflow(workflow_id, str(e))
            raise OrchestrationError(f"Workflow execution failed: {e}")
    
    async def _execute_scraping_step(self, workflow_id: str, content: Dict[str, Any]) -> None:
        """Execute the scraping step."""
        try:
            workflow = self.active_workflows[workflow_id]
            
            # Send message to scraping agent
            message = Message(
                sender=self.name,
                recipient="scraping_agent",
                message_type=MessageType.REQUEST,
                priority=MessagePriority.NORMAL,
                payload={
                    "workflow_id": workflow_id,
                    "action": "scrape_content",
                    "data": content
                }
            )
            
            await self.send_message(message)
            
            # Update workflow
            workflow["steps"].append({
                "step": "scraping",
                "status": "started",
                "started_at": datetime.utcnow()
            })
            workflow["current_step"] = 1
            
            logger.info(f"Started scraping step for workflow {workflow_id}")
            
        except Exception as e:
            raise OrchestrationError(f"Failed to execute scraping step: {e}")
    
    async def _execute_processing_step(self, workflow_id: str, content_id: str) -> None:
        """Execute the processing step."""
        try:
            workflow = self.active_workflows[workflow_id]
            
            # Send message to processing agent
            message = Message(
                sender=self.name,
                recipient="processing_agent",
                message_type=MessageType.REQUEST,
                priority=MessagePriority.NORMAL,
                payload={
                    "workflow_id": workflow_id,
                    "action": "process_content",
                    "content_id": content_id
                }
            )
            
            await self.send_message(message)
            
            # Update workflow
            workflow["steps"].append({
                "step": "processing",
                "status": "started",
                "started_at": datetime.utcnow()
            })
            workflow["current_step"] = 2
            
            logger.info(f"Started processing step for workflow {workflow_id}")
            
        except Exception as e:
            raise OrchestrationError(f"Failed to execute processing step: {e}")
    
    async def _execute_generation_step(self, workflow_id: str, content_id: str) -> None:
        """Execute the generation step."""
        try:
            workflow = self.active_workflows[workflow_id]
            
            # Send message to generation agent
            message = Message(
                sender=self.name,
                recipient="generation_agent",
                message_type=MessageType.REQUEST,
                priority=MessagePriority.NORMAL,
                payload={
                    "workflow_id": workflow_id,
                    "action": "generate_posts",
                    "content_id": content_id
                }
            )
            
            await self.send_message(message)
            
            # Update workflow
            workflow["steps"].append({
                "step": "generation",
                "status": "started",
                "started_at": datetime.utcnow()
            })
            workflow["current_step"] = 3
            
            logger.info(f"Started generation step for workflow {workflow_id}")
            
        except Exception as e:
            raise OrchestrationError(f"Failed to execute generation step: {e}")
    
    async def _wait_for_step_completion(
        self, 
        workflow_id: str, 
        step_name: str, 
        timeout: int = 300
    ) -> Any:
        """Wait for a workflow step to complete."""
        try:
            workflow = self.active_workflows[workflow_id]
            start_time = datetime.utcnow()
            
            while True:
                # Check if step is completed
                for step in workflow["steps"]:
                    if step["step"] == step_name and step.get("status") == "completed":
                        return step.get("result")
                
                # Check timeout
                if (datetime.utcnow() - start_time).total_seconds() > timeout:
                    raise OrchestrationError(f"Step {step_name} timed out for workflow {workflow_id}")
                
                # Wait before checking again
                await asyncio.sleep(1)
                
        except Exception as e:
            raise OrchestrationError(f"Error waiting for step completion: {e}")
    
    async def _complete_workflow(self, workflow_id: str, posts: List[Dict[str, Any]]) -> None:
        """Complete the workflow."""
        try:
            workflow = self.active_workflows[workflow_id]
            workflow["status"] = "completed"
            workflow["completed_at"] = datetime.utcnow()
            workflow["results"]["posts"] = posts
            
            # Update database
            await self.content_manager.update_workflow_run(
                workflow_id,
                status="completed",
                output_data={"posts": posts}
            )
            
            # Move to history
            self.workflow_history.append(workflow.copy())
            del self.active_workflows[workflow_id]
            
            logger.info(f"Completed workflow: {workflow_id}")
            
        except Exception as e:
            raise OrchestrationError(f"Failed to complete workflow: {e}")
    
    async def _fail_workflow(self, workflow_id: str, error_message: str) -> None:
        """Fail the workflow."""
        try:
            workflow = self.active_workflows[workflow_id]
            workflow["status"] = "failed"
            workflow["failed_at"] = datetime.utcnow()
            workflow["errors"].append(error_message)
            
            # Update database
            await self.content_manager.update_workflow_run(
                workflow_id,
                status="failed",
                error_message=error_message
            )
            
            # Move to history
            self.workflow_history.append(workflow.copy())
            del self.active_workflows[workflow_id]
            
            logger.error(f"Failed workflow {workflow_id}: {error_message}")
            
        except Exception as e:
            logger.error(f"Error failing workflow: {e}")
    
    async def _stop_workflow(self, workflow_id: str) -> None:
        """Stop a workflow."""
        try:
            if workflow_id in self.active_workflows:
                workflow = self.active_workflows[workflow_id]
                workflow["status"] = "stopped"
                workflow["stopped_at"] = datetime.utcnow()
                
                # Update database
                await self.content_manager.update_workflow_run(
                    workflow_id,
                    status="stopped"
                )
                
                # Move to history
                self.workflow_history.append(workflow.copy())
                del self.active_workflows[workflow_id]
                
                logger.info(f"Stopped workflow: {workflow_id}")
                
        except Exception as e:
            logger.error(f"Error stopping workflow: {e}")
    
    # Message handlers
    
    async def _handle_start_workflow(self, message: Message) -> None:
        """Handle start workflow messages."""
        try:
            content = message.payload.get("data", {})
            result = await self.process_content(content)
            
            # Send response
            response = Message(
                sender=self.name,
                recipient=message.sender,
                message_type=MessageType.RESPONSE,
                correlation_id=message.message_id,
                payload={
                    "workflow_started": True,
                    "result": result
                }
            )
            
            await self.send_message(response)
            
        except Exception as e:
            logger.error(f"Error handling start workflow: {e}")
    
    async def _handle_stop_workflow(self, message: Message) -> None:
        """Handle stop workflow messages."""
        try:
            workflow_id = message.payload.get("workflow_id")
            if workflow_id:
                await self._stop_workflow(workflow_id)
            
        except Exception as e:
            logger.error(f"Error handling stop workflow: {e}")
    
    async def _handle_post_generated(self, message: Message) -> None:
        """Handle post generated messages."""
        try:
            workflow_id = message.payload.get("workflow_id")
            posts = message.payload.get("posts", [])
            
            if workflow_id and workflow_id in self.active_workflows:
                workflow = self.active_workflows[workflow_id]
                
                # Update the generation step
                for step in workflow["steps"]:
                    if step["step"] == "generation":
                        step["status"] = "completed"
                        step["completed_at"] = datetime.utcnow()
                        step["result"] = posts
                        break
                
                logger.info(f"Updated workflow {workflow_id} with generated posts")
            
        except Exception as e:
            logger.error(f"Error handling post generated: {e}")
    
    async def _handle_error_report(self, message: Message) -> None:
        """Handle error report messages."""
        try:
            workflow_id = message.payload.get("workflow_id")
            error_message = message.payload.get("error_message")
            step = message.payload.get("step")
            
            if workflow_id and workflow_id in self.active_workflows:
                workflow = self.active_workflows[workflow_id]
                workflow["errors"].append({
                    "step": step,
                    "error": error_message,
                    "timestamp": datetime.utcnow()
                })
                
                # Update the step status
                for workflow_step in workflow["steps"]:
                    if workflow_step["step"] == step:
                        workflow_step["status"] = "failed"
                        workflow_step["error"] = error_message
                        break
                
                logger.error(f"Error in workflow {workflow_id}, step {step}: {error_message}")
            
        except Exception as e:
            logger.error(f"Error handling error report: {e}")
    
    # Public API methods for testing
    
    async def start_workflow(self, source_url: str, platform: str) -> Dict[str, Any]:
        """Public method to start a workflow (for testing)."""
        content = {
            "source_url": source_url,
            "platform": platform
        }
        return await self.process_content(content)
    
    async def get_workflow_status(self, workflow_id: str) -> Optional[Dict[str, Any]]:
        """Get workflow status."""
        if workflow_id in self.active_workflows:
            return self.active_workflows[workflow_id]
        
        # Check history
        for workflow in self.workflow_history:
            if workflow["workflow_id"] == workflow_id:
                return workflow
        
        return None
    
    async def get_all_workflows(self) -> Dict[str, Any]:
        """Get all workflows."""
        return {
            "active": list(self.active_workflows.values()),
            "history": self.workflow_history[-10:],  # Last 10 workflows
            "total_active": len(self.active_workflows),
            "total_completed": len([w for w in self.workflow_history if w["status"] == "completed"]),
            "total_failed": len([w for w in self.workflow_history if w["status"] == "failed"])
        }
    
    async def get_orchestration_stats(self) -> Dict[str, Any]:
        """Get orchestration statistics."""
        return {
            "agent_name": self.name,
            "active_workflows": len(self.active_workflows),
            "completed_workflows": len([w for w in self.workflow_history if w["status"] == "completed"]),
            "failed_workflows": len([w for w in self.workflow_history if w["status"] == "failed"]),
            "messages_processed": self._messages_processed,
            "messages_failed": self._messages_failed
        }
