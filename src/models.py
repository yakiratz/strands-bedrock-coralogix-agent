"""Data models for the Strands Bedrock Coralogix Agent."""

from dataclasses import dataclass
from typing import Optional


@dataclass
class TokenUsage:
    """Token usage from Bedrock."""
    input_tokens: int
    output_tokens: int
    total_tokens: int


@dataclass
class BedrockResponse:
    """Response from Bedrock API."""
    response_text: str
    token_usage: TokenUsage
    model_id: str
    finish_reason: str


@dataclass
class ProcessResult:
    """Result of prompt processing."""
    response_text: str
    trace_id: str  # W3C Trace Context trace ID
    token_usage: Optional[TokenUsage]
    response_time_ms: float
    error: Optional[str] = None
