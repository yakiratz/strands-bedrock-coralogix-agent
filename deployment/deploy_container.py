"""Deploy Strands Bedrock Coralogix Agent as a container to AgentCore Runtime."""

from bedrock_agentcore_starter_toolkit import Runtime
from boto3.session import Session
import os

# Initialize boto session
boto_session = Session()
region = boto_session.region_name or "us-east-1"

# Initialize AgentCore Runtime
agentcore_runtime = Runtime()
agent_name = "strands_bedrock_coralogix_agent"

print("=== Configuring AgentCore Runtime (Container Deployment) ===")
print(f"Agent Name: {agent_name}")
print(f"Region: {region}")
print("")

# Configure the runtime with container deployment
response = agentcore_runtime.configure(
    entrypoint="src/agent_main.py",
    auto_create_execution_role=True,
    auto_create_ecr=True,
    requirements_file="requirements.txt",
    region=region,
    agent_name=agent_name,
    disable_otel=True,  # Disable default OTEL to use Coralogix
)

print("✓ Configuration complete")
print(f"Dockerfile generated: {response}")
print("")

# Get Coralogix configuration
coralogix_api_key = os.environ.get("CORALOGIX_API_KEY", "your-coralogix-api-key")
# EU1 region endpoints (for team URL: heroku-54771.coralogix.com)
# Old domain: coralogix.com → New domain: eu1.coralogix.com
# OTLP HTTP requires the full path including /v1/traces, /v1/logs, /v1/metrics
otel_traces_endpoint = "https://ingress.eu1.coralogix.com:443/v1/traces"
otel_logs_endpoint = "https://ingress.eu1.coralogix.com:443/v1/logs"
otel_metrics_endpoint = "https://ingress.eu1.coralogix.com:443/v1/metrics"
otel_auth_header = f"Authorization=Bearer {coralogix_api_key}"

print("=== Launching to AgentCore Runtime ===")
print("Building container and deploying...")
print("")

# Launch the agent with environment variables
# IMPORTANT: OTEL environment variables must be set at deployment time
# so they are available when OTEL SDK initializes in the container
launch_result = agentcore_runtime.launch(
    env_vars={
        # AWS Configuration
        "AWS_REGION": region,
        "BEDROCK_MODEL_ID": "amazon.nova-lite-v1:0",
        
        # Coralogix Configuration
        "CORALOGIX_API_KEY": coralogix_api_key,
        
        # OTEL Service Name
        "OTEL_SERVICE_NAME": "strands-bedrock-coralogix-agent",
        
        # Enable OTEL debug logging
        "OTEL_LOG_LEVEL": "debug",
        "OTEL_PYTHON_LOG_LEVEL": "debug",
        
        # Disable AgentCore's default CloudWatch export
        "DISABLE_ADOT_OBSERVABILITY": "true",
        
        # OTEL Logs Exporter Configuration
        "OTEL_LOGS_EXPORTER": "otlp",
        "OTEL_EXPORTER_OTLP_LOGS_ENDPOINT": otel_logs_endpoint,
        "OTEL_EXPORTER_OTLP_LOGS_HEADERS": otel_auth_header,
        
        # OTEL Traces Exporter Configuration
        "OTEL_TRACES_EXPORTER": "otlp",
        "OTEL_EXPORTER_OTLP_ENDPOINT": otel_traces_endpoint,
        "OTEL_EXPORTER_OTLP_HEADERS": otel_auth_header,
        
        # OTEL Metrics Exporter Configuration
        "OTEL_METRICS_EXPORTER": "otlp",
        "OTEL_EXPORTER_OTLP_METRICS_ENDPOINT": otel_metrics_endpoint,
        "OTEL_EXPORTER_OTLP_METRICS_HEADERS": otel_auth_header,
    }
)

print("✓ Agent deployed successfully!")
print(f"Launch Result: {launch_result}")
print("")
print("=== Deployment Complete ===")
print("")
print("Next steps:")
print("1. List agents to get the ARN: aws bedrock-agentcore-control list-agent-runtimes --region us-east-1")
print("2. Wait for agent status to become READY")
print("3. Test with: python3 deployment/invoke_agent.py <agent_arn> 'Test prompt'")
print("")
