# Strands Bedrock Coralogix Agent

A production-ready AI agent built with [Strands Agents](https://strandsagents.com) framework that processes prompts through AWS Bedrock Nova Lite and exports comprehensive observability data directly to Coralogix.

## Features

- 🤖 **Strands Agent Framework**: Simplified agent development with high-level abstractions
- 🚀 **AWS Bedrock Nova Lite**: Powered by Amazon's Nova Lite language model
- 📊 **Direct Coralogix Export**: OTEL data sent directly to Coralogix (bypassing CloudWatch)
- 🔍 **Full Observability**: Automatic logs, metrics, and traces via ADOT auto-instrumentation
- ⚡ **AgentCore Runtime**: Serverless deployment on AWS Bedrock AgentCore
- 📦 **Lightweight**: Zip-based deployment without Docker dependencies

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    AgentCore Runtime                         │
│  ┌───────────────────────────────────────────────────────┐  │
│  │         Strands Bedrock Coralogix Agent               │  │
│  │                                                         │  │
│  │  ┌──────────────┐    ┌──────────────┐                │  │
│  │  │   Strands    │───▶│   Bedrock    │                │  │
│  │  │    Agent     │    │  Nova Lite   │                │  │
│  │  └──────────────┘    └──────────────┘                │  │
│  │         │                                              │  │
│  │         ▼                                              │  │
│  │  ┌──────────────────────────────────────────────┐    │  │
│  │  │   ADOT Auto-Instrumentation                  │    │  │
│  │  │   (Logs, Metrics, Traces)                    │    │  │
│  │  └──────────────────────────────────────────────┘    │  │
│  └───────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                           │
                           ▼
                  ┌─────────────────┐
                  │ OTEL Exporter   │
                  │   (OTLP/HTTPS)  │
                  └─────────────────┘
                           │
                           ▼
                  ┌─────────────────┐
                  │   Coralogix     │
                  │   Platform      │
                  └─────────────────┘
```

## Prerequisites

- Python 3.10 or higher
- AWS account with Bedrock access
- Coralogix account and API key
- AWS CLI configured with appropriate credentials

## Installation

### 1. Clone and Install Dependencies

```bash
# Clone the repository
git clone <repository-url>
cd strands-bedrock-coralogix-agent

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment Variables

Create a `.env` file or export the following variables:

```bash
# Required
export AWS_REGION="us-east-1"
export CORALOGIX_API_KEY="your-coralogix-api-key"

# Optional (has defaults)
export BEDROCK_MODEL_ID="amazon.nova-lite-v1:0"
```

## Configuration

### Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `AWS_REGION` | Yes | - | AWS region for Bedrock (e.g., us-east-1) |
| `CORALOGIX_API_KEY` | Yes | - | Coralogix API key for authentication |
| `BEDROCK_MODEL_ID` | No | amazon.nova-lite-v1:0 | Bedrock model identifier |
| `DISABLE_ADOT_OBSERVABILITY` | Auto | true | Automatically set to bypass CloudWatch |

### OTEL Configuration (Automatic)

The agent automatically configures these OTEL environment variables:

```bash
DISABLE_ADOT_OBSERVABILITY=true
OTEL_LOGS_EXPORTER=otlp
OTEL_EXPORTER_OTLP_LOGS_ENDPOINT=https://ingress.coralogix.com:443
OTEL_EXPORTER_OTLP_LOGS_HEADERS=Authorization=Bearer <api_key>
OTEL_TRACES_EXPORTER=otlp
OTEL_EXPORTER_OTLP_ENDPOINT=https://ingress.coralogix.com:443
OTEL_EXPORTER_OTLP_HEADERS=Authorization=Bearer <api_key>
OTEL_METRICS_EXPORTER=otlp
OTEL_EXPORTER_OTLP_METRICS_ENDPOINT=https://ingress.coralogix.com:443
OTEL_EXPORTER_OTLP_METRICS_HEADERS=Authorization=Bearer <api_key>
```

## Local Testing

### Run Locally

```bash
# Run with ADOT auto-instrumentation
opentelemetry-instrument python -m src.agent_main
```

The agent will start on `http://localhost:8080`

### Test with curl

```bash
# Test the agent
curl -X POST http://localhost:8080/invocations \
  -H "Content-Type: application/json" \
  -d '{"prompt": "What is artificial intelligence?"}'

# Health check
curl http://localhost:8080/ping
```

### Expected Response

```json
{
  "response": "Artificial Intelligence (AI) is...",
  "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736",
  "token_usage": {
    "input_tokens": 10,
    "output_tokens": 150,
    "total_tokens": 160
  },
  "response_time_ms": 1234.56
}
```

## Deployment to AgentCore

### Step 1: Package the Agent

```bash
# Create deployment package
./deployment/package.sh
```

This creates `deployment/strands-bedrock-coralogix-agent.zip` (must be < 50MB)

### Step 2: Upload to S3

```bash
# Create S3 bucket (if needed)
aws s3 mb s3://your-agent-bucket

# Upload package
aws s3 cp deployment/strands-bedrock-coralogix-agent.zip \
  s3://your-agent-bucket/
```

### Step 3: Update Configuration

Edit `deployment/agentcore_config.json`:

```json
{
  "agentRuntimeArtifact": {
    "s3Configuration": {
      "s3Uri": "s3://your-agent-bucket/strands-bedrock-coralogix-agent.zip"
    }
  },
  "roleArn": "arn:aws:iam::123456789012:role/AgentRuntimeRole",
  "environmentVariables": {
    "CORALOGIX_API_KEY": "your-actual-api-key"
  }
}
```

### Step 4: Deploy

```bash
# Deploy to AgentCore
python deployment/deploy_agent.py
```

### Step 5: Invoke

```bash
# Invoke the deployed agent
python deployment/invoke_agent.py \
  arn:aws:bedrock-agentcore:us-east-1:123456789012:runtime/my-agent-abc123 \
  "What is machine learning?"
```

## Observability

### Viewing Data in Coralogix

1. Log into your Coralogix account
2. Navigate to:
   - **Logs**: View agent operation logs
   - **Traces**: Analyze request flows and latency
   - **Metrics**: Monitor token usage, response times, error rates

### Trace Context Propagation

The agent supports W3C Trace Context via the `traceparent` header:

```bash
curl -X POST http://localhost:8080/invocations \
  -H "Content-Type: application/json" \
  -H "traceparent: 00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01" \
  -d '{"prompt": "Hello"}'
```

### Session ID Propagation

AgentCore automatically propagates session IDs via the `X-Amzn-Bedrock-AgentCore-Runtime-Session-Id` header.

## Error Handling

### Retry Logic

The agent automatically retries on recoverable errors:

- **Network errors**: 3 retries with exponential backoff (1s, 2s, 4s)
- **Timeouts**: 3 retries with exponential backoff
- **Service unavailable**: 3 retries with exponential backoff

### Non-Retryable Errors

- Authentication errors (invalid IAM credentials)
- Rate limit errors (quota exceeded)
- Configuration errors (invalid settings)

### Error Response Format

```json
{
  "error": "An error occurred processing your request",
  "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736",
  "message": "Additional error context"
}
```

## Testing

### Run Unit Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test file
pytest tests/test_bedrock_client.py
```

### Run Property-Based Tests

```bash
# Run property tests (100+ iterations each)
pytest tests/ -k "property"
```

## Project Structure

```
strands-bedrock-coralogix-agent/
├── src/
│   ├── __init__.py              # Package initialization
│   ├── agent_main.py            # Main entry point
│   ├── runtime_adapter.py       # AgentCore integration
│   ├── request_processor.py     # Request orchestration
│   ├── bedrock_client.py        # Strands Agent wrapper
│   ├── config.py                # Configuration management
│   ├── models.py                # Data models
│   └── errors.py                # Error hierarchy
├── tests/
│   ├── test_bedrock_client.py   # Bedrock client tests
│   ├── test_config_validation.py # Config validation tests
│   └── test_otel_config.py      # OTEL configuration tests
├── deployment/
│   ├── package.sh               # Packaging script
│   ├── deploy_agent.py          # Deployment script
│   ├── invoke_agent.py          # Invocation script
│   └── agentcore_config.json    # AgentCore configuration
├── requirements.txt             # Python dependencies
└── README.md                    # This file
```

## Key Dependencies

- **strands-agents**: High-level agent framework
- **bedrock-agentcore**: AgentCore runtime SDK
- **aws-opentelemetry-distro**: ADOT auto-instrumentation
- **boto3**: AWS SDK for Python

## Troubleshooting

### Agent fails to initialize

- Verify AWS credentials are configured
- Check that `AWS_REGION` and `CORALOGIX_API_KEY` are set
- Ensure IAM role has Bedrock permissions

### No data in Coralogix

- Verify `CORALOGIX_API_KEY` is correct
- Check that `DISABLE_ADOT_OBSERVABILITY=true` is set
- Verify OTEL endpoints are reachable

### Deployment package too large

- Remove unnecessary dependencies
- Exclude test files and documentation
- Use `--no-cache-dir` with pip install

### Bedrock errors

- Verify model ID is correct: `amazon.nova-lite-v1:0`
- Check IAM permissions for Bedrock access
- Ensure region supports Nova Lite model

## Best Practices

1. **Security**
   - Store API keys in AWS Secrets Manager
   - Use least-privilege IAM roles
   - Enable VPC endpoints for private connectivity

2. **Performance**
   - Monitor token usage in Coralogix
   - Set appropriate timeout values
   - Use connection pooling for high throughput

3. **Observability**
   - Set up Coralogix alerts for error rates
   - Monitor response time percentiles
   - Track token usage trends

4. **Cost Optimization**
   - Monitor Bedrock API costs
   - Implement request caching where appropriate
   - Use sampling for high-volume traces

## License

[Your License Here]

## Support

For issues and questions:
- GitHub Issues: [repository-url]/issues
- Documentation: https://strandsagents.com
- AWS Bedrock: https://docs.aws.amazon.com/bedrock/
- Coralogix: https://coralogix.com/docs/

## Contributing

Contributions are welcome! Please read our contributing guidelines before submitting PRs.
