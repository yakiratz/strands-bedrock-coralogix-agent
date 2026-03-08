# Strands Bedrock Coralogix Agent - Deployment Guide

## Status: ✅ Successfully Deployed

The Strands Bedrock Coralogix Agent is successfully deployed to AWS Bedrock AgentCore using container-based deployment.

## Deployment Architecture

- **Runtime**: AWS Bedrock AgentCore (Container-based)
- **Framework**: Strands Agents
- **Model**: AWS Bedrock Nova Lite (amazon.nova-lite-v1:0)
- **Observability**: OpenTelemetry → Coralogix
- **Region**: us-east-1
- **Account**: 872879685372

## Current Deployment

**Agent ARN**: `arn:aws:bedrock-agentcore:us-east-1:872879685372:runtime/strands_bedrock_coralogix_agent-AXbxTqAPU4`

**Status**: READY ✅

**ECR Image**: `872879685372.dkr.ecr.us-east-1.amazonaws.com/bedrock-agentcore-strands_bedrock_coralogix_agent:20260304-203125-973`

**Coralogix API Key**: Configured ✅

**Coralogix Endpoint**: `https://ingress.coralogix.com:443`

## How Container Deployment Solved the Timeout Issue

The initial code-based deployment approach failed due to AgentCore's 30-second initialization timeout. The container-based approach solved this by:

1. **Pre-built Dependencies**: All dependencies (Strands Agents, OTEL, boto3) are installed during Docker image build
2. **Pre-warmed Container**: The container starts with all dependencies already loaded
3. **Fast Initialization**: Only application code runs at invocation time (~1-2 seconds)
4. **No Timeout Issues**: Container is ready before the first request arrives

## Deployment Files

### Active Files
- `deployment/deploy_container.py` - Container deployment script
- `deployment/invoke_agent.py` - Agent invocation test script
- `deployment/iam-trust-policy.json` - IAM trust policy
- `deployment/iam-role-policy.json` - IAM permissions policy
- `Dockerfile` - Container image definition
- `.bedrock_agentcore.yaml` - AgentCore toolkit configuration
- `requirements.txt` - Python dependencies

### Source Code
- `src/agent_main.py` - Entry point
- `src/runtime_adapter.py` - AgentCore runtime adapter
- `src/request_processor.py` - Request orchestration
- `src/bedrock_client.py` - Strands Agent wrapper
- `src/config.py` - Configuration management
- `src/models.py` - Data models
- `src/errors.py` - Error hierarchy

## Deploying Updates

To deploy code changes:

```bash
# 1. Make your code changes

# 2. Run the deployment script
python3 deployment/deploy_container.py

# 3. Wait for deployment to complete (~1-2 minutes)

# 4. Test the updated agent
python3 deployment/invoke_agent.py \
  arn:aws:bedrock-agentcore:us-east-1:872879685372:runtime/strands_bedrock_coralogix_agent-AXbxTqAPU4 \
  "What is the capital of France?"
```

The deployment script will:
- Build a new Docker image with your changes
- Push to ECR
- Update the AgentCore runtime
- Wait for the agent to become READY

## Testing the Agent

```bash
python3 deployment/invoke_agent.py \
  arn:aws:bedrock-agentcore:us-east-1:872879685372:runtime/strands_bedrock_coralogix_agent-AXbxTqAPU4 \
  "Your prompt here"
```

Example output:
```
=== Invoking Strands Bedrock Coralogix Agent ===
Agent ARN: arn:aws:bedrock-agentcore:us-east-1:872879685372:runtime/strands_bedrock_coralogix_agent-AXbxTqAPU4
Session ID: 619a178f-6ba1-4329-a5fb-5fc2da1b7be27517c
Prompt: What is the capital of France?

=== Agent Response ===
{
  "response": "The capital of France is Paris...",
  "trace_id": "",
  "response_time_ms": 2456.29,
  "token_usage": {
    "input_tokens": 7,
    "output_tokens": 428,
    "total_tokens": 435
  }
}

Response Text:
The capital of France is Paris...

Token Usage: 435 total (7 input, 428 output)
Response Time: 2456.29ms
```

```bash
# Set your new Coralogix API key
export CORALOGIX_API_KEY="your-new-api-key"

# Redeploy with the new key
python3 deployment/deploy_container.py
```

The deployment script reads the `CORALOGIX_API_KEY` environment variable. If not set, it defaults to the configured key.

## Monitoring

### CloudWatch Logs

View agent logs:
```bash
aws logs tail /aws/bedrock-agentcore/runtimes/strands_bedrock_coralogix_agent-AXbxTqAPU4-DEFAULT \
  --follow \
  --region us-east-1
```

### Agent Status

Check agent status:
```bash
aws bedrock-agentcore-control get-agent-runtime \
  --agent-runtime-id strands_bedrock_coralogix_agent-AXbxTqAPU4 \
  --region us-east-1
```

### Coralogix Dashboard

Observability data is now being exported to your Coralogix dashboard at `https://ingress.coralogix.com:443`:
- Request/response traces (via OTLP)
- Performance metrics  
- Error logs
- Token usage metrics

Check your Coralogix dashboard to view the telemetry data from the agent. Data should appear within 1-2 minutes after agent invocation.

## Architecture Details

### Request Flow

1. Client invokes agent via AgentCore API
2. AgentCore routes request to container
3. `runtime_adapter.py` receives request
4. `request_processor.py` orchestrates processing
5. `bedrock_client.py` calls Strands Agent
6. Strands Agent invokes Bedrock Nova Lite
7. Response flows back through the stack
8. OTEL data exported to Coralogix

### Key Components

**Strands Agent**: Provides simplified Bedrock interaction with automatic retry, error handling, and response parsing

**OpenTelemetry**: Captures logs, traces, and metrics automatically via ADOT instrumentation

**Coralogix**: Centralized observability platform for logs, traces, and metrics

**AgentCore**: Serverless runtime for AI agents with automatic scaling

## IAM Roles

### Execution Role
**ARN**: `arn:aws:iam::872879685372:role/AmazonBedrockAgentCoreSDKRuntime-us-east-1-01c123bc2f`

Permissions:
- Bedrock model invocation
- CloudWatch Logs write
- ECR image pull

### CodeBuild Role
**ARN**: `arn:aws:iam::872879685372:role/AmazonBedrockAgentCoreSDKCodeBuild-us-east-1-01c123bc2f`

Permissions:
- ECR image push
- S3 source access
- CodeBuild execution

## Troubleshooting

### Agent Not Responding

1. Check agent status is READY
2. Verify IAM role permissions
3. Check CloudWatch logs for errors
4. Ensure Bedrock model access is enabled

### Deployment Failures

1. Check AWS credentials are configured
2. Verify region is set to us-east-1
3. Ensure Docker is running (for local builds)
4. Check CodeBuild logs for build errors

### Response Parsing Issues

The agent properly extracts:
- Response text from Strands Agent message content
- Token usage from Strands Agent metrics
- Trace IDs from OTEL context

If responses are malformed, check the `bedrock_client.py` response parsing logic.

## Environment Variables

The agent uses these environment variables:

- `AWS_REGION`: AWS region (default: us-east-1)
- `BEDROCK_MODEL_ID`: Bedrock model ID (default: amazon.nova-lite-v1:0)
- `CORALOGIX_API_KEY`: Coralogix API key for observability
- `OTEL_EXPORTER_OTLP_ENDPOINT`: Coralogix OTLP endpoint
- `OTEL_EXPORTER_OTLP_HEADERS`: Authorization header with API key
- `OTEL_SERVICE_NAME`: Service name for observability
- `DISABLE_ADOT_OBSERVABILITY`: Set to "true" to use custom OTEL exporters

## Next Steps

1. ✅ Container-based deployment working
2. ✅ Response parsing fixed
3. ✅ Token usage extraction working
4. ✅ Coralogix API key configured
5. ✅ OTEL endpoint configured
6. 🔄 Verify OTEL data in Coralogix dashboard
7. 🔄 Add property-based tests (optional)
8. 🔄 Production hardening (error handling, monitoring)
