"""Main entry point for Strands Bedrock Coralogix Agent."""

from .runtime_adapter import app

# The app is already configured with @app.entrypoint decorator in runtime_adapter.py
# Initialization happens lazily on first request to avoid AgentCore timeout
# This file serves as the main entry point for AgentCore deployment

if __name__ == "__main__":
    # Run the AgentCore app for local testing
    from .runtime_adapter import initialize
    initialize()
    app.run()
