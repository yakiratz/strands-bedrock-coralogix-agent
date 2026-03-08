"""AgentCore Runtime Adapter using Strands Agent framework."""

import logging
import os
from typing import Dict, Any, Optional
from bedrock_agentcore.runtime import BedrockAgentCoreApp
from opentelemetry import trace, metrics
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource, SERVICE_NAME
from opentelemetry._logs import set_logger_provider
from opentelemetry.sdk._logs import LoggerProvider, LoggingHandler
from opentelemetry.sdk._logs.export import BatchLogRecordProcessor
from opentelemetry.exporter.otlp.proto.http._log_exporter import OTLPLogExporter
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter

from .config import Configuration
from .request_processor import RequestProcessor
from .errors import ConfigurationError

# Set up logging
logger = logging.getLogger(__name__)

# Enable debug logging for OTLP exporter to see HTTP requests
logging.getLogger("opentelemetry.exporter.otlp").setLevel(logging.DEBUG)
logging.getLogger("opentelemetry.sdk.trace").setLevel(logging.DEBUG)
logging.getLogger("opentelemetry.sdk.trace.export").setLevel(logging.DEBUG)

# Initialize BedrockAgentCoreApp
app = BedrockAgentCoreApp()

# Global configuration and processor
_config: Optional[Configuration] = None
_processor: Optional[RequestProcessor] = None
_otel_initialized: bool = False

# Global metrics instruments
_request_counter = None
_response_time_histogram = None
_token_counter = None
_error_counter = None


def _initialize_otel(config: Configuration) -> None:
    """
    Initialize OpenTelemetry SDK with Coralogix exporters.
    
    Args:
        config: Configuration with Coralogix settings
    """
    global _otel_initialized
    
    if _otel_initialized:
        return
    
    try:
        print("=" * 80)
        print("INITIALIZING OPENTELEMETRY SDK FOR CORALOGIX")
        print("=" * 80)
        logger.info("Initializing OpenTelemetry SDK for Coralogix")
        logger.info(f"OTEL Endpoint: {config.coralogix_traces_endpoint}")
        logger.info(f"OTEL Service Name: {os.environ.get('OTEL_SERVICE_NAME', 'strands-bedrock-coralogix-agent')}")
        
        print(f"Endpoint: {config.coralogix_traces_endpoint}")
        print(f"Service Name: {os.environ.get('OTEL_SERVICE_NAME', 'strands-bedrock-coralogix-agent')}")
        
        # Create resource with service name
        resource = Resource(attributes={
            SERVICE_NAME: os.environ.get("OTEL_SERVICE_NAME", "strands-bedrock-coralogix-agent")
        })
        
        logger.info("Resource attributes: service.name")
        print("Resource created with service.name attribute")
        
        # Coralogix requires specific headers:
        # - Authorization with Bearer token
        # - CX-Application-Name for application grouping
        # - CX-Subsystem-Name for subsystem grouping
        headers = {
            "Authorization": f"Bearer {config.coralogix_api_key}",
            "CX-Application-Name": "strands-bedrock-agent",
            "CX-Subsystem-Name": "coralogix-integration"
        }
        
        logger.info("Headers configured with Authorization, CX-Application-Name, and CX-Subsystem-Name")
        print("Headers configured:")
        print(f"  - Authorization: Bearer {config.coralogix_api_key[:10]}...")
        print(f"  - CX-Application-Name: strands-bedrock-agent")
        print(f"  - CX-Subsystem-Name: coralogix-integration")
        
        # Create OTLP trace exporter for Coralogix
        trace_exporter = OTLPSpanExporter(
            endpoint=config.coralogix_traces_endpoint,
            headers=headers
        )
        
        logger.info(f"OTLP Trace Exporter configured: {config.coralogix_traces_endpoint}")
        print(f"OTLP Trace Exporter created for: {config.coralogix_traces_endpoint}")
        
        # Also add console exporter for debugging
        console_exporter = ConsoleSpanExporter()
        print("Console Span Exporter added for debugging")
        
        # Create tracer provider with resource and exporters
        tracer_provider = TracerProvider(resource=resource)
        tracer_provider.add_span_processor(BatchSpanProcessor(trace_exporter))
        tracer_provider.add_span_processor(BatchSpanProcessor(console_exporter))
        
        print("Span processors added (OTLP + Console)")
        
        # Set as global tracer provider
        trace.set_tracer_provider(tracer_provider)
        
        logger.info("Tracer provider configured successfully")
        print("Tracer provider configured successfully")
        
        # ============================================================
        # LOGS EXPORT CONFIGURATION
        # ============================================================
        print("\n" + "=" * 80)
        print("CONFIGURING LOGS EXPORT TO CORALOGIX")
        print("=" * 80)
        logger.info("Configuring OTLP logs exporter for Coralogix")
        logger.info(f"Logs Endpoint: {config.coralogix_logs_endpoint}")
        print(f"Logs Endpoint: {config.coralogix_logs_endpoint}")
        
        # Create OTLP log exporter for Coralogix (same headers as traces)
        log_exporter = OTLPLogExporter(
            endpoint=config.coralogix_logs_endpoint,
            headers=headers
        )
        
        logger.info(f"OTLP Log Exporter configured: {config.coralogix_logs_endpoint}")
        print(f"OTLP Log Exporter created for: {config.coralogix_logs_endpoint}")
        
        # Create logger provider with resource and exporter
        logger_provider = LoggerProvider(resource=resource)
        logger_provider.add_log_record_processor(BatchLogRecordProcessor(log_exporter))
        
        print("Log record processor added (OTLP)")
        
        # Set as global logger provider
        set_logger_provider(logger_provider)
        
        logger.info("Logger provider configured successfully")
        print("Logger provider configured successfully")
        
        # Attach OTEL handler to Python root logger to capture all logs
        otel_handler = LoggingHandler(level=logging.INFO, logger_provider=logger_provider)
        logging.getLogger().addHandler(otel_handler)
        
        logger.info("OTEL LoggingHandler attached to root logger")
        print("OTEL LoggingHandler attached to root logger")
        print("All application logs will be exported to Coralogix")
        print("=" * 80)
        
        # ============================================================
        # METRICS EXPORT CONFIGURATION
        # ============================================================
        print("\n" + "=" * 80)
        print("CONFIGURING METRICS EXPORT TO CORALOGIX")
        print("=" * 80)
        logger.info("Configuring OTLP metrics exporter for Coralogix")
        logger.info(f"Metrics Endpoint: {config.coralogix_metrics_endpoint}")
        print(f"Metrics Endpoint: {config.coralogix_metrics_endpoint}")
        
        # Create OTLP metric exporter for Coralogix (same headers as traces/logs)
        metric_exporter = OTLPMetricExporter(
            endpoint=config.coralogix_metrics_endpoint,
            headers=headers
        )
        
        logger.info(f"OTLP Metric Exporter configured: {config.coralogix_metrics_endpoint}")
        print(f"OTLP Metric Exporter created for: {config.coralogix_metrics_endpoint}")
        
        # Create metric reader with periodic export (every 60 seconds)
        metric_reader = PeriodicExportingMetricReader(
            exporter=metric_exporter,
            export_interval_millis=60000  # Export every 60 seconds
        )
        
        print("Periodic metric reader configured (60s interval)")
        
        # Create meter provider with resource and reader
        meter_provider = MeterProvider(
            resource=resource,
            metric_readers=[metric_reader]
        )
        
        print("Metric reader added to MeterProvider")
        
        # Set as global meter provider
        metrics.set_meter_provider(meter_provider)
        
        logger.info("Meter provider configured successfully")
        print("Meter provider configured successfully")
        
        # Create meter for custom metrics
        meter = metrics.get_meter(__name__)
        
        # Create metric instruments
        global _request_counter, _response_time_histogram, _token_counter, _error_counter
        
        _request_counter = meter.create_counter(
            name="bedrock.requests",
            description="Total number of Bedrock requests",
            unit="1"
        )
        
        _response_time_histogram = meter.create_histogram(
            name="bedrock.response_time",
            description="Bedrock response time distribution",
            unit="ms"
        )
        
        _token_counter = meter.create_counter(
            name="bedrock.tokens",
            description="Total tokens used (input + output)",
            unit="1"
        )
        
        _error_counter = meter.create_counter(
            name="bedrock.errors",
            description="Total number of errors",
            unit="1"
        )
        
        logger.info("Custom metrics instruments created")
        print("Custom metrics instruments created:")
        print("  - bedrock.requests (counter)")
        print("  - bedrock.response_time (histogram)")
        print("  - bedrock.tokens (counter)")
        print("  - bedrock.errors (counter)")
        print("=" * 80)
        
        _otel_initialized = True
        logger.info("OpenTelemetry SDK initialized successfully with Coralogix headers")
        logger.info("Traces, logs, and metrics will be exported to Coralogix")
        print("\n" + "=" * 80)
        print("OPENTELEMETRY SDK INITIALIZED SUCCESSFULLY")
        print("=" * 80)
        print("Traces will be exported to:")
        print(f"  1. Coralogix: {config.coralogix_traces_endpoint}")
        print(f"  2. Console (for debugging)")
        print("\nLogs will be exported to:")
        print(f"  1. Coralogix: {config.coralogix_logs_endpoint}")
        print(f"  2. CloudWatch (AgentCore default)")
        print("\nMetrics will be exported to:")
        print(f"  1. Coralogix: {config.coralogix_metrics_endpoint}")
        print(f"  2. Export interval: 60 seconds")
        print("=" * 80)
        
    except Exception as e:
        logger.error(f"Failed to initialize OpenTelemetry: {str(e)}", exc_info=True)
        print(f"ERROR: Failed to initialize OpenTelemetry: {str(e)}")
        import traceback
        traceback.print_exc()
        # Don't fail initialization if OTEL setup fails
        # Agent can still work without observability


def initialize() -> None:
    """
    Initialize agent with configuration.
    
    Called once at startup to load configuration and set up OTEL exporters.
    
    Raises:
        ConfigurationError: For configuration issues
    """
    global _config, _processor
    
    try:
        logger.info("Initializing Strands Bedrock Coralogix Agent")
        
        # Load configuration
        _config = Configuration.load()
        
        # Initialize OpenTelemetry SDK with Coralogix exporters
        _initialize_otel(_config)
        
        # Create request processor
        _processor = RequestProcessor(_config)
        
        logger.info(
            "Agent initialized successfully",
            extra={
                "aws_region": _config.aws_region,
                "bedrock_model_id": _config.bedrock_model_id,
                "coralogix_configured": bool(_config.coralogix_api_key)
            }
        )
        
    except Exception as e:
        logger.error(f"Failed to initialize agent: {str(e)}", exc_info=True)
        raise ConfigurationError(
            message=f"Agent initialization failed: {str(e)}",
            trace_id="",
            details={"error": str(e), "error_type": type(e).__name__}
        )


def _get_trace_id() -> str:
    """
    Get the current trace ID from ADOT trace context.
    
    Returns:
        str: W3C Trace Context format trace ID, or empty string if not available
    """
    try:
        span = trace.get_current_span()
        if span and span.get_span_context().is_valid:
            # Format as W3C Trace Context hex string
            trace_id = format(span.get_span_context().trace_id, '032x')
            return trace_id
    except Exception:
        pass
    return ""


@app.entrypoint
def invoke(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle incoming request from AgentCore.
    
    This is the main entry point decorated with @app.entrypoint for AgentCore integration.
    
    Args:
        payload: Request containing 'prompt' field and optional headers
                (traceparent for W3C trace context,
                 X-Amzn-Bedrock-AgentCore-Runtime-Session-Id for session ID)
    
    Returns:
        dict with 'response', 'trace_id', and optional 'error' fields
    """
    global _config, _processor
    
    # Get tracer for manual span creation
    tracer = trace.get_tracer(__name__)
    
    # Create a span for the entire invocation
    with tracer.start_as_current_span("agent_invocation") as span:
        print(f"\n{'='*80}")
        print(f"SPAN CREATED: agent_invocation")
        print(f"Span Context: {span.get_span_context()}")
        print(f"Trace ID: {format(span.get_span_context().trace_id, '032x')}")
        print(f"Span ID: {format(span.get_span_context().span_id, '016x')}")
        print(f"{'='*80}\n")
        
        # Lazy initialize on first request
        if _config is None or _processor is None:
            try:
                logger.info("Lazy initializing agent on first request")
                initialize()
            except Exception as e:
                logger.error(f"Failed to initialize agent: {str(e)}", exc_info=True)
                return {
                    "error": "Agent initialization failed",
                    "trace_id": "",
                    "message": str(e)
                }
        
        try:
            # Extract prompt from payload
            prompt = payload.get("prompt", "")
            if not prompt:
                span.set_attribute("error", True)
                span.set_attribute("error.message", "No prompt provided")
                return {
                    "error": "No prompt provided",
                    "trace_id": _get_trace_id(),
                    "message": "Please provide a 'prompt' field in the request payload"
                }
            
            # Add span attributes
            span.set_attribute("prompt.length", len(prompt))
            span.set_attribute("model.id", _config.bedrock_model_id)
            
            print(f"Span attributes set: prompt.length={len(prompt)}, model.id={_config.bedrock_model_id}")
            
            # Log request metadata
            logger.info(
                "Processing prompt",
                extra={
                    "prompt_length": len(prompt),
                    "trace_id": _get_trace_id()
                }
            )
            
            # Process the prompt
            result = _processor.process_prompt(prompt)
            
            # Record metrics
            if _request_counter and _response_time_histogram and _token_counter:
                # Record request
                _request_counter.add(
                    1,
                    {
                        "model": _config.bedrock_model_id,
                        "status": "error" if result.error else "success"
                    }
                )
                
                # Record response time
                _response_time_histogram.record(
                    result.response_time_ms,
                    {"model": _config.bedrock_model_id}
                )
                
                # Record tokens if available
                if result.token_usage:
                    _token_counter.add(
                        result.token_usage.input_tokens,
                        {"model": _config.bedrock_model_id, "type": "input"}
                    )
                    _token_counter.add(
                        result.token_usage.output_tokens,
                        {"model": _config.bedrock_model_id, "type": "output"}
                    )
                
                # Record error if present
                if result.error and _error_counter:
                    _error_counter.add(
                        1,
                        {"model": _config.bedrock_model_id, "error_type": "processing_error"}
                    )
            
            # Add result attributes to span
            span.set_attribute("response.time_ms", result.response_time_ms)
            if result.token_usage:
                span.set_attribute("tokens.input", result.token_usage.input_tokens)
                span.set_attribute("tokens.output", result.token_usage.output_tokens)
                span.set_attribute("tokens.total", result.token_usage.total_tokens)
            
            print(f"Span attributes updated: response.time_ms={result.response_time_ms}")
            if result.token_usage:
                print(f"  tokens.input={result.token_usage.input_tokens}")
                print(f"  tokens.output={result.token_usage.output_tokens}")
                print(f"  tokens.total={result.token_usage.total_tokens}")
            
            if result.error:
                span.set_attribute("error", True)
                span.set_attribute("error.message", result.error)
            
            # Format response
            response = {
                "response": result.response_text,
                "trace_id": result.trace_id,
                "response_time_ms": result.response_time_ms
            }
            
            # Include token usage if available
            if result.token_usage:
                response["token_usage"] = {
                    "input_tokens": result.token_usage.input_tokens,
                    "output_tokens": result.token_usage.output_tokens,
                    "total_tokens": result.token_usage.total_tokens
                }
            
            # Include error if present
            if result.error:
                response["error"] = result.error
            
            # Log success with available metadata
            log_extra = {
                "trace_id": result.trace_id,
                "response_time_ms": result.response_time_ms
            }
            if result.token_usage:
                log_extra["output_tokens"] = result.token_usage.output_tokens
            
            logger.info(
                "Prompt processed successfully",
                extra=log_extra
            )
            
            trace_id_hex = _get_trace_id()
            logger.info(f"Span will be exported to Coralogix with trace_id: {trace_id_hex}")
            print(f"\n{'='*80}")
            print(f"SPAN COMPLETED SUCCESSFULLY")
            print(f"Trace ID: {trace_id_hex}")
            print(f"Span will be batched and exported to Coralogix")
            
            # Force flush to export immediately (for debugging)
            try:
                print("Forcing immediate export of span, logs, and metrics...")
                
                # Flush traces
                tracer_provider = trace.get_tracer_provider()
                if hasattr(tracer_provider, 'force_flush'):
                    tracer_provider.force_flush(timeout_millis=5000)
                    print("Traces export completed (or timed out after 5s)")
                
                # Flush logs
                from opentelemetry._logs import get_logger_provider
                logger_provider = get_logger_provider()
                if hasattr(logger_provider, 'force_flush'):
                    logger_provider.force_flush(timeout_millis=5000)
                    print("Logs export completed (or timed out after 5s)")
                
                # Flush metrics
                meter_provider = metrics.get_meter_provider()
                if hasattr(meter_provider, 'force_flush'):
                    meter_provider.force_flush(timeout_millis=5000)
                    print("Metrics export completed (or timed out after 5s)")
                    
            except Exception as e:
                print(f"Error during force flush: {str(e)}")
                logger.error(f"Error during force flush: {str(e)}")
            
            print(f"{'='*80}\n")
            
            return response
            
        except Exception as e:
            # Handle top-level exceptions
            trace_id = _get_trace_id()
            span.set_attribute("error", True)
            span.set_attribute("error.message", str(e))
            span.set_attribute("error.type", type(e).__name__)
            
            # Record error metric
            if _error_counter:
                _error_counter.add(
                    1,
                    {"model": _config.bedrock_model_id, "error_type": type(e).__name__}
                )
            
            logger.error(
                f"Error processing request: {str(e)}",
                exc_info=True,
                extra={"trace_id": trace_id}
            )
            
            return {
                "error": "Internal error processing request",
                "trace_id": trace_id,
                "message": "An unexpected error occurred"
            }


def shutdown() -> None:
    """
    Graceful shutdown handler.
    
    Force flush all pending spans, logs, and metrics before shutdown.
    """
    logger.info("Shutting down Strands Bedrock Coralogix Agent")
    print("\n" + "="*80)
    print("SHUTTING DOWN - FLUSHING PENDING SPANS, LOGS, AND METRICS")
    print("="*80)
    
    try:
        # Flush traces
        tracer_provider = trace.get_tracer_provider()
        if hasattr(tracer_provider, 'force_flush'):
            print("Forcing flush of all pending spans...")
            tracer_provider.force_flush()
            print("Spans flush completed")
    except Exception as e:
        logger.error(f"Error during shutdown flush (traces): {str(e)}")
        print(f"Error during traces flush: {str(e)}")
    
    try:
        # Flush logs
        from opentelemetry._logs import get_logger_provider
        logger_provider = get_logger_provider()
        if hasattr(logger_provider, 'force_flush'):
            print("Forcing flush of all pending logs...")
            logger_provider.force_flush()
            print("Logs flush completed")
    except Exception as e:
        logger.error(f"Error during shutdown flush (logs): {str(e)}")
        print(f"Error during logs flush: {str(e)}")
    
    try:
        # Flush metrics
        meter_provider = metrics.get_meter_provider()
        if hasattr(meter_provider, 'force_flush'):
            print("Forcing flush of all pending metrics...")
            meter_provider.force_flush()
            print("Metrics flush completed")
    except Exception as e:
        logger.error(f"Error during shutdown flush (metrics): {str(e)}")
        print(f"Error during metrics flush: {str(e)}")


def health_check() -> Dict[str, Any]:
    """
    Health check endpoint for AgentCore.
    
    Returns:
        dict with 'status' and optional 'details' fields
    """
    if _config is None:
        return {
            "status": "unhealthy",
            "details": "Agent not initialized"
        }
    
    return {
        "status": "healthy",
        "details": {
            "aws_region": _config.aws_region,
            "bedrock_model_id": _config.bedrock_model_id,
            "coralogix_configured": bool(_config.coralogix_api_key)
        }
    }


# Main entry point for local testing
if __name__ == "__main__":
    # Initialize the agent
    initialize()
    
    # Run the AgentCore app
    app.run()
