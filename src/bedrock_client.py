"""Strands Agent wrapper for AWS Bedrock Nova Lite model interaction."""

from strands import Agent
from opentelemetry import trace

from .config import Configuration
from .errors import NetworkError
from .models import BedrockResponse, TokenUsage


class BedrockClient:
    """
    Client for interacting with AWS Bedrock Nova Lite model using Strands Agent.
    
    This client is automatically instrumented by ADOT for trace capture.
    It uses the Strands Agent framework for simplified Bedrock interaction.
    """
    
    def __init__(self, config: Configuration):
        """
        Initialize Bedrock client with AWS configuration.
        
        Args:
            config: Configuration object with AWS settings
        """
        self.config = config
        
        # Initialize Strands Agent with Bedrock model
        # Region is configured via AWS_REGION environment variable
        self.agent = Agent(
            model=config.bedrock_model_id
        )
    
    def _get_trace_id(self) -> str:
        """
        Get the current trace ID from ADOT trace context.
        
        Returns:
            str: W3C Trace Context format trace ID, or empty string if not available
        """
        try:
            span = trace.get_current_span()
            if span and span.get_span_context().is_valid:
                # Format as W3C Trace Context hex string
                trace_id = format(span.get_span_context().trace_id, '032x')
                return trace_id
        except Exception:
            # If trace context is not available, return empty string
            pass
        return ""
    
    def send_prompt(self, prompt: str) -> BedrockResponse:
        """
        Send prompt to Nova Lite model using Strands Agent.
        
        This method is automatically instrumented by ADOT for trace capture.
        
        Args:
            prompt: Text prompt to send to the model
            
        Returns:
            BedrockResponse: Response containing text and token usage
            
        Raises:
            NetworkError: Any error during agent invocation
        """
        try:
            # Use Strands Agent to process the prompt
            result = self.agent(prompt)
            
            # Extract response text from message content
            response_text = ""
            if hasattr(result, 'message') and isinstance(result.message, dict):
                content = result.message.get('content', [])
                if content and isinstance(content, list) and len(content) > 0:
                    response_text = content[0].get('text', '')
            
            # Extract token usage from metrics
            input_tokens = 0
            output_tokens = 0
            total_tokens = 0
            
            if hasattr(result, 'metrics') and result.metrics:
                usage = result.metrics.accumulated_usage
                input_tokens = usage.get('inputTokens', 0)
                output_tokens = usage.get('outputTokens', 0)
                total_tokens = usage.get('totalTokens', 0)
            
            token_usage = TokenUsage(
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                total_tokens=total_tokens
            )
            
            # Extract finish reason
            finish_reason = getattr(result, 'stop_reason', 'end_turn')
            
            return BedrockResponse(
                response_text=response_text,
                token_usage=token_usage,
                model_id=self.config.bedrock_model_id,
                finish_reason=finish_reason
            )
            
        except Exception as e:
            # Catch-all for any errors during agent invocation
            raise NetworkError(
                message=f"Strands Agent invocation failed: {str(e)}",
                trace_id=self._get_trace_id(),
                details={"error": str(e), "error_type": type(e).__name__}
            )
