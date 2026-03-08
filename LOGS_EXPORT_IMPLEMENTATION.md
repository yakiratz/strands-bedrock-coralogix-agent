# OTLP Logs Export to Coralogix - Implementation Summary

## Problem
Traces were successfully appearing in Coralogix, but logs were not being exported. The `config.py` had the logs endpoint configured (`coralogix_logs_endpoint`), but the `runtime_adapter.py` was only initializing the traces exporter, not the logs exporter.

## Root Cause
In `src/runtime_adapter.py`, the `_initialize_otel()` function only configured:
- ✅ `OTLPSpanExporter` for traces
- ✅ `TracerProvider` with span processors
- ❌ **Missing**: `OTLPLogExporter` for logs
- ❌ **Missing**: `LoggerProvider` with log processors
- ❌ **Missing**: Integration with Python logging

## Solution Implemented

### 1. Added OTLP Logs Exporter Imports
```python
from opentelemetry._logs import set_logger_provider
from opentelemetry.sdk._logs import LoggerProvider, LoggingHandler
from opentelemetry.sdk._logs.export import BatchLogRecordProcessor
from opentelemetry.exporter.otlp.proto.http._log_exporter import OTLPLogExporter
```

### 2. Added Logs Export Configuration in `_initialize_otel()`
After the traces configuration, added:
```python
# Create OTLP log exporter for Coralogix (same headers as traces)
log_exporter = OTLPLogExporter(
    endpoint=config.coralogix_logs_endpoint,
    headers=headers  # Same headers: Authorization, CX-Application-Name, CX-Subsystem-Name
)

# Create logger provider with resource and exporter
logger_provider = LoggerProvider(resource=resource)
logger_provider.add_log_record_processor(BatchLogRecordProcessor(log_exporter))

# Set as global logger provider
set_logger_provider(logger_provider)

# Attach OTEL handler to Python root logger to capture all logs
otel_handler = LoggingHandler(level=logging.INFO, logger_provider=logger_provider)
logging.getLogger().addHandler(otel_handler)
```

### 3. Updated Force Flush to Include Logs
In the `invoke()` function:
```python
# Flush traces
tracer_provider.force_flush(timeout_millis=5000)

# Flush logs
from opentelemetry._logs import get_logger_provider
logger_provider = get_logger_provider()
logger_provider.force_flush(timeout_millis=5000)
```

### 4. Updated Shutdown Handler
```python
# Flush traces
tracer_provider.force_flush()

# Flush logs
logger_provider = get_logger_provider()
logger_provider.force_flush()
```

## Configuration Details

### Logs Endpoint
- **URL**: `https://ingress.eu1.coralogix.com:443/v1/logs`
- **Region**: EU1 (Ireland)
- **Protocol**: OTLP over HTTP
- **Format**: Protobuf

### Headers (Same as Traces)
```python
{
    "Authorization": f"Bearer {config.coralogix_api_key}",
    "CX-Application-Name": "strands-bedrock-agent",
    "CX-Subsystem-Name": "coralogix-integration"
}
```

### Resource Attributes
```python
{
    "service.name": "strands-bedrock-coralogix-agent"
}
```

## What Gets Exported

### Application Logs
All Python `logging` calls at INFO level and above will be exported to Coralogix:
- `logger.info()` - Informational messages
- `logger.warning()` - Warning messages
- `logger.error()` - Error messages
- `logger.critical()` - Critical messages

### Log Attributes
Each log record includes:
- **Timestamp**: When the log was created
- **Severity**: Log level (INFO, WARNING, ERROR, etc.)
- **Message**: Log message text
- **Resource attributes**: service.name, cx.application.name, cx.subsystem.name
- **Trace context**: If logged within a span, includes trace_id and span_id for correlation

### Example Logs That Will Be Exported
```python
logger.info("Initializing OpenTelemetry SDK for Coralogix")
logger.info("Processing prompt", extra={"prompt_length": 20, "trace_id": "abc123"})
logger.info("Prompt processed successfully", extra={"response_time_ms": 1234})
logger.error("Error processing request", exc_info=True)
```

## Verification Steps

### 1. Redeploy the Agent
```bash
python3 deployment/deploy_container.py
```

### 2. Invoke the Agent
```bash
python3 deployment/invoke_agent.py \
  arn:aws:bedrock-agentcore:us-east-1:872879685372:runtime/strands_bedrock_coralogix_agent-XXXXX \
  "Test message for logs export"
```

### 3. Check CloudWatch Logs for Export Confirmation
```bash
aws logs tail /aws/bedrock-agentcore/runtimes/strands_bedrock_coralogix_agent-XXXXX-DEFAULT \
  --since 5m \
  --region us-east-1 \
  --format short | grep -i "logs\|export"
```

Look for:
- `"CONFIGURING LOGS EXPORT TO CORALOGIX"`
- `"OTLP Log Exporter created for: https://ingress.eu1.coralogix.com:443/v1/logs"`
- `"Logger provider configured successfully"`
- `"OTEL LoggingHandler attached to root logger"`
- `"Logs export completed (or timed out after 5s)"`

### 4. Check Coralogix Dashboard
1. Go to https://heroku-54771.coralogix.com/
2. Navigate to **Logs** section
3. Filter by:
   - **Application**: `strands-bedrock-agent`
   - **Subsystem**: `coralogix-integration`
   - **Service**: `strands-bedrock-coralogix-agent`
4. Look for logs with messages like:
   - "Initializing OpenTelemetry SDK for Coralogix"
   - "Processing prompt"
   - "Prompt processed successfully"

### 5. Verify Trace-Log Correlation
In Coralogix, you should be able to:
1. Click on a trace
2. See associated logs with the same trace_id
3. Navigate between traces and logs seamlessly

## Dependencies
No new dependencies required. The existing `opentelemetry-exporter-otlp-proto-http>=1.39.0` package includes both trace and log exporters.

## Files Modified
- `src/runtime_adapter.py` - Added logs export configuration
  - Added imports for logs SDK
  - Added logs exporter initialization
  - Added LoggingHandler to capture Python logs
  - Updated force flush to include logs
  - Updated shutdown to flush logs

## Expected Behavior After Deployment

### Initialization
```
================================================================================
INITIALIZING OPENTELEMETRY SDK FOR CORALOGIX
================================================================================
Endpoint: https://ingress.eu1.coralogix.com:443/v1/traces
Service Name: strands-bedrock-coralogix-agent
Resource created with service.name attribute
Headers configured:
  - Authorization: Bearer cxtp_9Kyxr...
  - CX-Application-Name: strands-bedrock-agent
  - CX-Subsystem-Name: coralogix-integration
OTLP Trace Exporter created for: https://ingress.eu1.coralogix.com:443/v1/traces
Console Span Exporter added for debugging
Span processors added (OTLP + Console)
Tracer provider configured successfully

================================================================================
CONFIGURING LOGS EXPORT TO CORALOGIX
================================================================================
Logs Endpoint: https://ingress.eu1.coralogix.com:443/v1/logs
OTLP Log Exporter created for: https://ingress.eu1.coralogix.com:443/v1/logs
Log record processor added (OTLP)
Logger provider configured successfully
OTEL LoggingHandler attached to root logger
All application logs will be exported to Coralogix
================================================================================

================================================================================
OPENTELEMETRY SDK INITIALIZED SUCCESSFULLY
================================================================================
Traces will be exported to:
  1. Coralogix: https://ingress.eu1.coralogix.com:443/v1/traces
  2. Console (for debugging)

Logs will be exported to:
  1. Coralogix: https://ingress.eu1.coralogix.com:443/v1/logs
  2. CloudWatch (AgentCore default)
================================================================================
```

### During Invocation
```
Forcing immediate export of span and logs...
Traces export completed (or timed out after 5s)
Logs export completed (or timed out after 5s)
```

## Troubleshooting

### Logs Not Appearing in Coralogix

**Check 1: Verify Logs Endpoint in CloudWatch**
```bash
aws logs tail /aws/bedrock-agentcore/runtimes/strands_bedrock_coralogix_agent-XXXXX-DEFAULT \
  --since 10m \
  --region us-east-1 \
  --format short | grep "Logs Endpoint"
```
Should show: `Logs Endpoint: https://ingress.eu1.coralogix.com:443/v1/logs`

**Check 2: Verify LoggingHandler Attached**
```bash
aws logs tail /aws/bedrock-agentcore/runtimes/strands_bedrock_coralogix_agent-XXXXX-DEFAULT \
  --since 10m \
  --region us-east-1 \
  --format short | grep "LoggingHandler"
```
Should show: `OTEL LoggingHandler attached to root logger`

**Check 3: Check for Export Errors**
```bash
aws logs tail /aws/bedrock-agentcore/runtimes/strands_bedrock_coralogix_agent-XXXXX-DEFAULT \
  --since 10m \
  --region us-east-1 \
  --format short | grep -i "error\|failed"
```

**Check 4: Verify Logs Export Completed**
```bash
aws logs tail /aws/bedrock-agentcore/runtimes/strands_bedrock_coralogix_agent-XXXXX-DEFAULT \
  --since 10m \
  --region us-east-1 \
  --format short | grep "Logs export"
```
Should show: `Logs export completed (or timed out after 5s)`

### Logs Delayed
OTEL uses batch processing:
- Logs are collected in batches
- Exported every 5-30 seconds
- May take 1-2 minutes to appear in Coralogix

### Wrong Application/Subsystem
If logs appear under a different application or subsystem:
1. Check headers in CloudWatch logs
2. Verify `CX-Application-Name` and `CX-Subsystem-Name` are set correctly
3. Redeploy if needed

## Next Steps
1. Redeploy the agent with the updated code
2. Run test invocations
3. Verify logs appear in Coralogix dashboard
4. Verify trace-log correlation works
5. Update CORALOGIX_VERIFICATION.md with logs verification steps
