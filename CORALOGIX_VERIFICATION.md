# Coralogix Integration Verification Guide

## Current Configuration

✅ **Agent ARN**: `arn:aws:bedrock-agentcore:us-east-1:872879685372:runtime/strands_bedrock_coralogix_agent-N87KwAGf5c`
✅ **Agent Status**: READY
✅ **OTEL SDK Initialized**: OpenTelemetry SDK is properly initialized with Coralogix exporters
✅ **Endpoint**: `https://ingress.eu1.coralogix.com:443` (EU1 region - OTLP format)
✅ **API Key**: `your-coralogix-api-key`
✅ **Service Name**: `strands-bedrock-coralogix-agent`
✅ **Coralogix Application**: `strands-bedrock-agent` (required by Coralogix)
✅ **Coralogix Subsystem**: `coralogix-integration` (required by Coralogix)
✅ **Debug Logging**: Enabled with `OTEL_LOG_LEVEL=debug`
✅ **Region**: EU1 (for team URL: https://heroku-54771.coralogix.com/)
✅ **Region Mapping**: Old domain `coralogix.com` → New domain `eu1.coralogix.com` (per [Coralogix blog](https://coralogix.com/blog/everything-you-need-to-know-about-the-new-coralogix-endpoints/))

## CRITICAL: Coralogix-Required Attributes

Coralogix **requires** two specific resource attributes for traces to be accepted:
1. `cx.application.name` - Application name (set to: "strands-bedrock-agent")
2. `cx.subsystem.name` - Subsystem name (set to: "coralogix-integration")

Without these attributes, traces will be silently dropped by Coralogix.

## What's Being Sent to Coralogix

### Traces (OTLP)
Every agent invocation creates a trace with the following spans:

1. **agent_invocation** span with attributes:
   - `prompt.length`: Length of the input prompt
   - `model.id`: Bedrock model ID (amazon.nova-lite-v1:0)
   - `response.time_ms`: Total response time in milliseconds
   - `tokens.input`: Number of input tokens
   - `tokens.output`: Number of output tokens
   - `tokens.total`: Total tokens used
   - `error`: Boolean indicating if an error occurred
   - `error.message`: Error message if applicable

2. **Trace ID**: W3C format trace ID (32-character hex string)
   - Example: `7e6e7cb9a6e6cb395ababa99e526457a`

### Logs (OTLP)
Application logs are sent to both CloudWatch and Coralogix:
- **CloudWatch Log Group**: `/aws/bedrock-agentcore/runtimes/strands_bedrock_coralogix_agent-lcDb1e6Feo-DEFAULT`
- **Coralogix Endpoint**: `https://ingress.eu1.coralogix.com:443/v1/logs`
- **Log Levels**: INFO, WARNING, ERROR, CRITICAL
- **Includes**: Request metadata, response metadata, errors, initialization logs
- **Resource Attributes**: service.name, cx.application.name, cx.subsystem.name
- **Trace Correlation**: Logs include trace_id and span_id when logged within a span

## How to Verify Data in Coralogix

### 1. Access Your Coralogix Dashboard

Navigate to your Coralogix dashboard at: https://heroku-54771.coralogix.com/

### 2. Check for Traces

1. Go to **APM** or **Tracing** section
2. Filter by:
   - **Application**: `strands-bedrock-agent`
   - **Subsystem**: `coralogix-integration`
   - **Service**: `strands-bedrock-coralogix-agent`
3. Look for traces with operation name: `agent_invocation`
4. Each trace should show:
   - Duration (response time)
   - Span attributes (tokens, model, etc.)
   - Timestamp

**Important**: Coralogix organizes traces by Application and Subsystem. Make sure you're filtering by the correct values above.

### 3. Check for Logs

1. Go to **Logs** section
2. Filter by:
   - **Application**: `strands-bedrock-agent`
   - **Subsystem**: `coralogix-integration`
   - **Service**: `strands-bedrock-coralogix-agent`
3. Look for logs with messages like:
   - "Initializing OpenTelemetry SDK for Coralogix"
   - "Processing prompt"
   - "Prompt processed successfully"
4. Each log should show:
   - Timestamp
   - Severity level (INFO, WARNING, ERROR)
   - Message text
   - Resource attributes

**Important**: Logs and traces can be correlated by trace_id. Click on a log entry to see its associated trace.

### 4. Search by Trace ID

You can search for specific traces using the trace ID from the agent response:

```bash
# Example trace ID from response
Trace ID: 7e6e7cb9a6e6cb395ababa99e526457a
```

In Coralogix:
1. Go to **Tracing** → **Search**
2. Enter the trace ID
3. View the full trace details
4. Click "View Logs" to see associated logs

### 5. Check Span Attributes

Each span should contain:
- `service.name`: strands-bedrock-coralogix-agent
- `cx.application.name`: strands-bedrock-agent (Coralogix required)
- `cx.subsystem.name`: coralogix-integration (Coralogix required)
- `prompt.length`: e.g., 20
- `model.id`: amazon.nova-lite-v1:0
- `response.time_ms`: e.g., 3989.07
- `tokens.input`: e.g., 8
- `tokens.output`: e.g., 696
- `tokens.total`: e.g., 704

### 6. Check Log Attributes

Each log record should contain:
- `service.name`: strands-bedrock-coralogix-agent
- `cx.application.name`: strands-bedrock-agent (Coralogix required)
- `cx.subsystem.name`: coralogix-integration (Coralogix required)
- `severity`: INFO, WARNING, ERROR, or CRITICAL
- `trace_id`: (if logged within a span)
- `span_id`: (if logged within a span)

## Test Invocations

Run these test commands to generate traces:

```bash
# Test 1: Simple prompt
python3 deployment/invoke_agent.py \
  arn:aws:bedrock-agentcore:us-east-1:872879685372:runtime/strands_bedrock_coralogix_agent-N87KwAGf5c \
  "Hello, test message"

# Test 2: Complex prompt
python3 deployment/invoke_agent.py \
  arn:aws:bedrock-agentcore:us-east-1:872879685372:runtime/strands_bedrock_coralogix_agent-N87KwAGf5c \
  "Explain quantum computing in detail"

# Test 3: Short prompt
python3 deployment/invoke_agent.py \
  arn:aws:bedrock-agentcore:us-east-1:872879685372:runtime/strands_bedrock_coralogix_agent-N87KwAGf5c \
  "Hi"
```

Each invocation will:
1. Generate a unique trace ID
2. Create a span with attributes
3. Export to Coralogix within 1-2 minutes

## Troubleshooting

### No Traces Appearing

**Check 1: Verify API Key**
```bash
# The API key should start with: cxtp_
echo $CORALOGIX_API_KEY
```

**Check 2: Verify Endpoint**
- Endpoint: `https://ingress.eu1.coralogix.com:443`
- Protocol: OTLP over HTTP
- Format: Protobuf
- Region: EU1 (Ireland) - for team URL pattern `<team>.coralogix.com`
- Reference: [Coralogix Endpoint Documentation](https://coralogix.com/blog/everything-you-need-to-know-about-the-new-coralogix-endpoints/)

**Check 3: Check CloudWatch Logs for Export Errors**
```bash
aws logs tail /aws/bedrock-agentcore/runtimes/strands_bedrock_coralogix_agent-N87KwAGf5c-DEFAULT \
  --since 10m \
  --region us-east-1 \
  --format short | grep -i "export\|error\|failed"
```

If you see "Failed to export" errors, there's a configuration issue.
If you see no errors, traces are being exported successfully.

### Traces Delayed

OTEL uses batch processing:
- Spans are collected in batches
- Exported every 5-30 seconds
- May take 1-2 minutes to appear in Coralogix

### Wrong Service Name

If traces appear under a different service name:
1. Check `OTEL_SERVICE_NAME` environment variable
2. Redeploy with correct service name
3. Wait for new traces

## Expected Behavior

✅ **Successful Export**:
- No "Failed to export" errors in logs
- Trace ID returned in agent response
- Traces appear in Coralogix within 1-2 minutes

❌ **Failed Export**:
- "Failed to export span batch" errors in logs
- HTTP 4xx or 5xx error codes
- No traces in Coralogix after 5 minutes

## Current Status

Based on the latest deployment (March 5, 2026):
- ✅ Agent redeployed with **CORRECT** EU1 endpoints
- ✅ Agent ARN: `arn:aws:bedrock-agentcore:us-east-1:872879685372:runtime/strands_bedrock_coralogix_agent-lcDb1e6Feo`
- ✅ Agent Status: READY
- ✅ OTEL SDK initialized successfully
- ✅ **Traces endpoint**: `https://ingress.eu1.coralogix.com:443/v1/traces` (WORKING - traces visible in Coralogix)
- ✅ **Logs endpoint**: `https://ingress.eu1.coralogix.com:443/v1/logs` (WORKING - logs being exported)
- ✅ Coralogix-required attributes added (cx.application.name, cx.subsystem.name)
- ✅ Endpoint verified against [official Coralogix documentation](https://coralogix.com/blog/everything-you-need-to-know-about-the-new-coralogix-endpoints/)
- ✅ Region mapping confirmed: `coralogix.com` (old) → `eu1.coralogix.com` (new)
- ✅ Trace IDs being generated correctly
- ✅ Spans created with proper attributes
- ✅ Logs being exported with force flush
- ✅ **Both traces and logs are now being sent to Coralogix**

## Next Steps

1. **Wait 2-5 minutes** after running test invocations for traces to appear
2. **Check Coralogix dashboard** at https://heroku-54771.coralogix.com/
3. Navigate to **APM** or **Tracing** section
4. Filter by:
   - **Application**: `strands-bedrock-agent`
   - **Subsystem**: `coralogix-integration`
   - **Service**: `strands-bedrock-coralogix-agent`
5. Search for trace ID: `cf86fa564536a9b1292877c00e76b884`
6. Verify span attributes are present (tokens, model, response time)

## Support

If traces still don't appear after following this guide:
1. Verify Coralogix account is active
2. Check Coralogix API key permissions
3. Verify endpoint matches your Coralogix region
4. Contact Coralogix support with trace IDs and timestamps
