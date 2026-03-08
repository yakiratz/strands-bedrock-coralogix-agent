# Metrics Verification Guide - Coralogix

## Metrics Implementation Summary

✅ **Metrics Export**: Successfully implemented and deployed
✅ **Endpoint**: `https://ingress.eu1.coralogix.com:443/v1/metrics`
✅ **Export Interval**: 60 seconds (automatic periodic export)
✅ **Force Flush**: Enabled for immediate export after each request

## Custom Metrics Being Sent

### 1. **bedrock.requests** (Counter)
- **Description**: Total number of Bedrock requests
- **Type**: Counter (cumulative)
- **Attributes**:
  - `model`: Bedrock model ID (e.g., "amazon.nova-lite-v1:0")
  - `status`: Request status ("success" or "error")
- **Use Case**: Track request volume and success rate

### 2. **bedrock.response_time** (Histogram)
- **Description**: Bedrock response time distribution
- **Type**: Histogram (distribution of values)
- **Unit**: milliseconds (ms)
- **Attributes**:
  - `model`: Bedrock model ID
- **Use Case**: Analyze response time patterns, percentiles (p50, p95, p99)

### 3. **bedrock.tokens** (Counter)
- **Description**: Total tokens used (input + output)
- **Type**: Counter (cumulative)
- **Attributes**:
  - `model`: Bedrock model ID
  - `type`: Token type ("input" or "output")
- **Use Case**: Track token consumption and costs

### 4. **bedrock.errors** (Counter)
- **Description**: Total number of errors
- **Type**: Counter (cumulative)
- **Attributes**:
  - `model`: Bedrock model ID
  - `error_type`: Type of error (e.g., "processing_error", "NetworkError")
- **Use Case**: Monitor error rates and types

## How to View Metrics in Coralogix

### Step 1: Access Coralogix Dashboard
1. Go to https://heroku-54771.coralogix.com/
2. Log in with your credentials

### Step 2: Navigate to Metrics Section
1. Click on **Metrics** or **Custom Metrics** in the left sidebar
2. Or go to **Explore** → **Metrics**

### Step 3: Filter by Service
Filter by these attributes to see your agent's metrics:
- **Application**: `strands-bedrock-agent`
- **Subsystem**: `coralogix-integration`
- **Service**: `strands-bedrock-coralogix-agent`

### Step 4: Search for Specific Metrics

#### View Request Count
1. Search for metric: `bedrock.requests`
2. You'll see:
   - Total requests over time
   - Breakdown by `status` (success vs error)
   - Breakdown by `model`

#### View Response Time Distribution
1. Search for metric: `bedrock.response_time`
2. You'll see:
   - Response time histogram
   - Percentiles (p50, p95, p99)
   - Average, min, max response times
   - Trends over time

#### View Token Usage
1. Search for metric: `bedrock.tokens`
2. You'll see:
   - Total tokens consumed
   - Breakdown by `type` (input vs output)
   - Token consumption rate over time

#### View Error Rate
1. Search for metric: `bedrock.errors`
2. You'll see:
   - Total errors over time
   - Breakdown by `error_type`
   - Error rate trends

## Creating Custom Dashboards

### Dashboard 1: Request Overview
Create a dashboard with:
1. **Request Count** - Line chart of `bedrock.requests` over time
2. **Success Rate** - Percentage of successful requests
3. **Response Time** - Histogram of `bedrock.response_time`
4. **Error Rate** - Line chart of `bedrock.errors`

### Dashboard 2: Token Usage & Costs
Create a dashboard with:
1. **Total Tokens** - Counter showing cumulative tokens
2. **Input vs Output Tokens** - Stacked area chart
3. **Token Rate** - Tokens per minute/hour
4. **Estimated Cost** - Calculated based on token pricing

### Dashboard 3: Performance Monitoring
Create a dashboard with:
1. **Response Time Percentiles** - p50, p95, p99 over time
2. **Request Latency Heatmap** - Distribution visualization
3. **Throughput** - Requests per second/minute
4. **Error Rate** - Percentage of failed requests

## Setting Up Alerts

### Alert 1: High Error Rate
- **Metric**: `bedrock.errors`
- **Condition**: Error rate > 5% over 5 minutes
- **Action**: Send notification to Slack/email

### Alert 2: High Response Time
- **Metric**: `bedrock.response_time`
- **Condition**: p95 > 10 seconds over 5 minutes
- **Action**: Send notification

### Alert 3: High Token Usage
- **Metric**: `bedrock.tokens`
- **Condition**: Token rate > 100,000 per hour
- **Action**: Send notification (cost alert)

## Metrics Export Timing

### Automatic Export
- **Interval**: Every 60 seconds
- **Method**: Periodic export via `PeriodicExportingMetricReader`
- **Behavior**: Metrics are batched and sent automatically

### Force Flush
- **When**: After each agent invocation
- **Timeout**: 5 seconds
- **Purpose**: Immediate export for debugging and testing

### Expected Delay
- **First appearance**: 1-2 minutes after first request
- **Subsequent updates**: Every 60 seconds
- **Force flush**: Immediate (within 5 seconds)

## Verification Steps

### 1. Generate Test Metrics
Run multiple test invocations:
```bash
# Test 1: Normal request
python3 deployment/invoke_agent.py \
  arn:aws:bedrock-agentcore:us-east-1:872879685372:runtime/strands_bedrock_coralogix_agent-lcDb1e6Feo \
  "Test metrics 1"

# Test 2: Another request
python3 deployment/invoke_agent.py \
  arn:aws:bedrock-agentcore:us-east-1:872879685372:runtime/strands_bedrock_coralogix_agent-lcDb1e6Feo \
  "Test metrics 2"

# Test 3: Complex request (more tokens)
python3 deployment/invoke_agent.py \
  arn:aws:bedrock-agentcore:us-east-1:872879685372:runtime/strands_bedrock_coralogix_agent-lcDb1e6Feo \
  "Explain quantum computing in detail with examples"
```

### 2. Wait for Export
Wait 1-2 minutes for metrics to be exported to Coralogix.

### 3. Check CloudWatch Logs
Verify metrics are being exported:
```bash
aws logs tail /aws/bedrock-agentcore/runtimes/strands_bedrock_coralogix_agent-lcDb1e6Feo-DEFAULT \
  --since 5m \
  --region us-east-1 \
  --format short | grep -i "metrics"
```

Look for:
- "CONFIGURING METRICS EXPORT TO CORALOGIX"
- "Custom metrics instruments created"
- "Metrics export completed (or timed out after 5s)"

### 4. Check Coralogix Dashboard
1. Go to Coralogix Metrics section
2. Search for `bedrock.requests`
3. You should see data points appearing
4. Check the timestamp matches your test invocations

## Troubleshooting

### Metrics Not Appearing

**Check 1: Verify Metrics Endpoint**
```bash
aws logs tail /aws/bedrock-agentcore/runtimes/strands_bedrock_coralogix_agent-lcDb1e6Feo-DEFAULT \
  --since 10m \
  --region us-east-1 \
  --format short | grep "Metrics Endpoint"
```
Should show: `Metrics Endpoint: https://ingress.eu1.coralogix.com:443/v1/metrics`

**Check 2: Verify Metrics Instruments Created**
```bash
aws logs tail /aws/bedrock-agentcore/runtimes/strands_bedrock_coralogix_agent-lcDb1e6Feo-DEFAULT \
  --since 10m \
  --region us-east-1 \
  --format short | grep "bedrock\."
```
Should show all 4 metrics: requests, response_time, tokens, errors

**Check 3: Verify Export Completed**
```bash
aws logs tail /aws/bedrock-agentcore/runtimes/strands_bedrock_coralogix_agent-lcDb1e6Feo-DEFAULT \
  --since 10m \
  --region us-east-1 \
  --format short | grep "Metrics export"
```
Should show: "Metrics export completed (or timed out after 5s)"

**Check 4: Check for Export Errors**
```bash
aws logs tail /aws/bedrock-agentcore/runtimes/strands_bedrock_coralogix_agent-lcDb1e6Feo-DEFAULT \
  --since 10m \
  --region us-east-1 \
  --format short | grep -i "error.*metric"
```

### Metrics Delayed

Metrics use periodic export (60 seconds), so:
- First metrics may take 1-2 minutes to appear
- Subsequent updates every 60 seconds
- Force flush provides immediate export for testing

### Wrong Metric Values

If metric values seem incorrect:
1. Check the metric attributes (model, status, type)
2. Verify the metric type (counter vs histogram)
3. Check the time range in Coralogix dashboard
4. Ensure you're filtering by the correct service

## Example Queries in Coralogix

### Query 1: Total Requests by Status
```
metric: bedrock.requests
group by: status
aggregation: sum
```

### Query 2: Average Response Time
```
metric: bedrock.response_time
aggregation: avg
```

### Query 3: Token Usage Rate
```
metric: bedrock.tokens
group by: type
aggregation: rate(1m)
```

### Query 4: Error Rate Percentage
```
metric: bedrock.errors / bedrock.requests * 100
aggregation: avg
```

## Current Status

Based on deployment (March 5, 2026):
- ✅ Metrics exporter configured: `https://ingress.eu1.coralogix.com:443/v1/metrics`
- ✅ 4 custom metrics created: requests, response_time, tokens, errors
- ✅ Periodic export enabled: 60 second interval
- ✅ Force flush enabled: immediate export after each request
- ✅ Metrics being recorded on each invocation
- ✅ Metrics export confirmed in CloudWatch logs
- ⏳ **Wait 1-2 minutes for metrics to appear in Coralogix**

## Next Steps

1. Wait 1-2 minutes after running test invocations
2. Go to Coralogix Metrics section
3. Search for `bedrock.requests`, `bedrock.response_time`, `bedrock.tokens`, `bedrock.errors`
4. Create custom dashboards for monitoring
5. Set up alerts for error rates and performance issues
6. Use metrics to optimize costs and performance

## Support

If metrics don't appear after following this guide:
1. Verify Coralogix account has metrics enabled
2. Check API key permissions
3. Verify endpoint matches your Coralogix region (EU1)
4. Contact Coralogix support with metric names and timestamps
