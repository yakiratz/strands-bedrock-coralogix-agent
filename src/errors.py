"""Error hierarchy for the Strands Bedrock Coralogix Agent."""

from typing import Optional


class AgentError(Exception):
    """Base exception for agent errors."""
    
    def __init__(self, message: str, trace_id: str, details: Optional[dict] = None):
        self.message = message
        self.trace_id = trace_id
        self.details = details or {}
        super().__init__(self.message)


class BedrockError(AgentError):
    """Base exception for Bedrock-related errors."""
    pass


class AuthenticationError(BedrockError):
    """IAM authentication failed."""
    pass


class ServiceUnavailableError(BedrockError):
    """Bedrock service unavailable."""
    pass


class RateLimitError(BedrockError):
    """Rate limit exceeded."""
    pass


class TimeoutError(BedrockError):
    """Request timeout exceeded."""
    pass


class NetworkError(BedrockError):
    """Network communication failed."""
    pass


class ConfigurationError(AgentError):
    """Configuration validation failed."""
    pass
