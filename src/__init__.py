"""Strands Bedrock Coralogix Agent package."""

# Only import the app for AgentCore - everything else is lazy loaded
from .runtime_adapter import app

__all__ = ["app"]
