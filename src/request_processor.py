"""Request Processor for orchestrating prompt processing."""

import logging
import time
from typing import Optional

from .config import Configuration
from .bedrock_client import BedrockClient
from .models import ProcessResult
from .errors import NetworkError, TimeoutError, ServiceUnavailableError

# Set up logging
logger = logging.getLogger(__name__)


class RequestProcessor:
    """
    Orchestrates request flow for prompt processing.
    
    Handles Bedrock Client operations, retry logic, and error handling.
    Uses standard Python logging which is automatically captured by ADOT.
    """
    
    def __init__(self, config: Configuration):
        """
        Initialize with configuration.
        
        Args:
            config: Configuration object
        """
        self.config = config
        self.bedrock_client = BedrockClient(config)
    
    def process_prompt(self, prompt: str, trace_context: Optional[dict] = None) -> ProcessResult:
        """
        Process prompt through Bedrock with automatic observability capture.
        
        Args:
            prompt: Text prompt for Nova Lite
            trace_context: Optional W3C Trace Context from traceparent header
            
        Returns:
            ProcessResult containing response text and metadata
        """
        start_time = time.time()
        
        try:
            # Log prompt metadata (not full content for privacy)
            logger.info(
                "Processing prompt",
                extra={
                    "prompt_length": len(prompt),
                    "model_id": self.config.bedrock_model_id
                }
            )
            
            # Send prompt with retry logic
            response = self._retry_with_backoff(prompt)
            
            # Calculate response time
            response_time_ms = (time.time() - start_time) * 1000
            
            # Log response metadata
            logger.info(
                "Received response from Bedrock",
                extra={
                    "response_time_ms": response_time_ms,
                    "input_tokens": response.token_usage.input_tokens,
                    "output_tokens": response.token_usage.output_tokens,
                    "total_tokens": response.token_usage.total_tokens,
                    "finish_reason": response.finish_reason
                }
            )
            
            # Get trace ID from ADOT context
            trace_id = self.bedrock_client._get_trace_id()
            
            return ProcessResult(
                response_text=response.response_text,
                trace_id=trace_id,
                token_usage=response.token_usage,
                response_time_ms=response_time_ms,
                error=None
            )
            
        except Exception as e:
            # Handle errors
            return self._handle_error(e, start_time)
    
    def _retry_with_backoff(self, prompt: str, max_retries: int = 3):
        """
        Retry Bedrock request with exponential backoff.
        
        Args:
            prompt: Text prompt to send
            max_retries: Maximum number of retries (default: 3)
            
        Returns:
            BedrockResponse from successful request
            
        Raises:
            Exception: After max retries exceeded
        """
        delays = [1, 2, 4]  # Exponential backoff delays in seconds
        
        for attempt in range(max_retries + 1):
            try:
                return self.bedrock_client.send_prompt(prompt)
                
            except (NetworkError, TimeoutError, ServiceUnavailableError) as e:
                # Retry on recoverable errors
                if attempt < max_retries:
                    delay = delays[attempt]
                    logger.warning(
                        f"Bedrock request failed (attempt {attempt + 1}/{max_retries + 1}), "
                        f"retrying in {delay}s",
                        extra={
                            "error_type": type(e).__name__,
                            "error_message": str(e),
                            "attempt": attempt + 1,
                            "max_retries": max_retries + 1,
                            "retry_delay_seconds": delay
                        }
                    )
                    time.sleep(delay)
                else:
                    # Max retries exceeded
                    logger.error(
                        f"Bedrock request failed after {max_retries + 1} attempts",
                        extra={
                            "error_type": type(e).__name__,
                            "error_message": str(e)
                        }
                    )
                    raise
            
            except Exception as e:
                # Don't retry on non-recoverable errors
                logger.error(
                    "Bedrock request failed with non-recoverable error",
                    extra={
                        "error_type": type(e).__name__,
                        "error_message": str(e)
                    }
                )
                raise
    
    def _handle_error(self, error: Exception, start_time: float) -> ProcessResult:
        """
        Handle errors with centralized error handling.
        
        Args:
            error: Exception that occurred
            start_time: Request start time for calculating response time
            
        Returns:
            ProcessResult with error information
        """
        response_time_ms = (time.time() - start_time) * 1000
        
        # Log error with full context and stack trace
        logger.error(
            f"Error processing prompt: {str(error)}",
            exc_info=True,
            extra={
                "error_type": type(error).__name__,
                "response_time_ms": response_time_ms
            }
        )
        
        # Get trace ID from ADOT context
        trace_id = self.bedrock_client._get_trace_id()
        
        # Return generic error message (no sensitive information)
        return ProcessResult(
            response_text="",
            trace_id=trace_id,
            token_usage=None,
            response_time_ms=response_time_ms,
            error="An error occurred processing your request"
        )
