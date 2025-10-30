"""Custom exceptions for the LinkedIn Post Generation Framework."""


class AgentError(Exception):
    """Base exception for all agent-related errors."""
    
    def __init__(self, message: str, agent_name: str = None, error_code: str = None):
        super().__init__(message)
        self.agent_name = agent_name
        self.error_code = error_code


class ScrapingError(AgentError):
    """Exception raised when scraping operations fail."""
    
    def __init__(self, message: str, platform: str = None, url: str = None):
        super().__init__(message, agent_name="scraping_agent")
        self.platform = platform
        self.url = url


class ProcessingError(AgentError):
    """Exception raised when content processing fails."""
    
    def __init__(self, message: str, content_id: str = None, processing_type: str = None):
        super().__init__(message, agent_name="processing_agent")
        self.content_id = content_id
        self.processing_type = processing_type


class GenerationError(AgentError):
    """Exception raised when post generation fails."""
    
    def __init__(self, message: str, content_id: str = None, generation_type: str = None):
        super().__init__(message, agent_name="generation_agent")
        self.content_id = content_id
        self.generation_type = generation_type


class OrchestrationError(AgentError):
    """Exception raised when orchestration fails."""
    
    def __init__(self, message: str, workflow_id: str = None, step: str = None):
        super().__init__(message, agent_name="orchestration_agent")
        self.workflow_id = workflow_id
        self.step = step


class StorageError(Exception):
    """Exception raised when storage operations fail."""
    
    def __init__(self, message: str, storage_type: str = None, operation: str = None):
        super().__init__(message)
        self.storage_type = storage_type
        self.operation = operation


class ValidationError(Exception):
    """Exception raised when data validation fails."""
    
    def __init__(self, message: str, field: str = None, value: str = None):
        super().__init__(message)
        self.field = field
        self.value = value
