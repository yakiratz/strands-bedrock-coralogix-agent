"""Unit tests for AgentCore Runtime Adapter."""

import pytest
from unittest.mock import Mock, patch, MagicMock

from src.runtime_adapter import initialize, invoke, shutdown, health_check, _get_trace_id
from src.config import Configuration
from src.models import ProcessResult, TokenUsage
from src.errors import ConfigurationError


class TestInitialize:
    """Tests for initialize function."""
    
    def test_initialize_success(self):
        """Test successful initialization."""
        with patch('src.runtime_adapter.Configuration.load') as mock_load:
            mock_config = Mock(spec=Configuration)
            mock_config.aws_region = "us-east-1"
            mock_config.bedrock_model_id = "amazon.nova-lite-v1:0"
            mock_config.coralogix_api_key = "test-key"
            mock_load.return_value = mock_config
            
            with patch('src.runtime_adapter.RequestProcessor'):
                initialize()
        
        mock_load.assert_called_once()
    
    def test_initialize_configuration_error(self):
        """Test initialization with configuration error."""
        with patch('src.runtime_adapter.Configuration.load') as mock_load:
            mock_load.side_effect = Exception("Config error")
            
            with pytest.raises(ConfigurationError) as exc_info:
                initialize()
            
            assert "Agent initialization failed" in str(exc_info.value.message)


class TestInvoke:
    """Tests for invoke function."""
    
    def test_invoke_success(self):
        """Test successful invocation."""
        # Setup
        with patch('src.runtime_adapter._config') as mock_config:
            mock_config.aws_region = "us-east-1"
            
            with patch('src.runtime_adapter._processor') as mock_processor:
                mock_result = ProcessResult(
                    response_text="Test response",
                    trace_id="trace-123",
                    token_usage=TokenUsage(input_tokens=10, output_tokens=20, total_tokens=30),
                    response_time_ms=100.5,
                    error=None
                )
                mock_processor.process_prompt.return_value = mock_result
                
                # Invoke
                payload = {"prompt": "Test prompt"}
                response = invoke(payload)
        
        # Verify
        assert response["response"] == "Test response"
        assert response["trace_id"] == "trace-123"
        assert response["token_usage"]["input_tokens"] == 10
        assert response["token_usage"]["output_tokens"] == 20
        assert response["token_usage"]["total_tokens"] == 30
        assert response["response_time_ms"] == 100.5
        assert "error" not in response
    
    def test_invoke_with_error(self):
        """Test invocation with error in result."""
        with patch('src.runtime_adapter._config') as mock_config:
            mock_config.aws_region = "us-east-1"
            
            with patch('src.runtime_adapter._processor') as mock_processor:
                mock_result = ProcessResult(
                    response_text="",
                    trace_id="trace-123",
                    token_usage=None,
                    response_time_ms=50.0,
                    error="Processing error"
                )
                mock_processor.process_prompt.return_value = mock_result
                
                payload = {"prompt": "Test prompt"}
                response = invoke(payload)
        
        assert response["error"] == "Processing error"
        assert response["trace_id"] == "trace-123"
    
    def test_invoke_missing_prompt(self):
        """Test invocation with missing prompt."""
        with patch('src.runtime_adapter._config') as mock_config:
            mock_config.aws_region = "us-east-1"
            
            with patch('src.runtime_adapter._processor'):
                payload = {}
                response = invoke(payload)
        
        assert "error" in response
        assert "No prompt provided" in response["error"]
    
    def test_invoke_empty_prompt(self):
        """Test invocation with empty prompt."""
        with patch('src.runtime_adapter._config') as mock_config:
            mock_config.aws_region = "us-east-1"
            
            with patch('src.runtime_adapter._processor'):
                payload = {"prompt": ""}
                response = invoke(payload)
        
        assert "error" in response
        assert "No prompt provided" in response["error"]
    
    def test_invoke_exception_handling(self):
        """Test invocation with unexpected exception."""
        with patch('src.runtime_adapter._config') as mock_config:
            mock_config.aws_region = "us-east-1"
            
            with patch('src.runtime_adapter._processor') as mock_processor:
                mock_processor.process_prompt.side_effect = Exception("Unexpected error")
                
                payload = {"prompt": "Test prompt"}
                response = invoke(payload)
        
        assert "error" in response
        assert "Internal error processing request" in response["error"]
        assert "trace_id" in response
    
    def test_invoke_initializes_if_needed(self):
        """Test that invoke initializes if not already done."""
        with patch('src.runtime_adapter._config', None):
            with patch('src.runtime_adapter._processor', None):
                with patch('src.runtime_adapter.initialize') as mock_init:
                    with patch('src.runtime_adapter.Configuration.load') as mock_load:
                        mock_config = Mock(spec=Configuration)
                        mock_config.aws_region = "us-east-1"
                        mock_load.return_value = mock_config
                        
                        with patch('src.runtime_adapter.RequestProcessor'):
                            payload = {"prompt": "Test"}
                            
                            # This should trigger initialization
                            try:
                                invoke(payload)
                            except:
                                pass
                            
                            mock_init.assert_called()


class TestShutdown:
    """Tests for shutdown function."""
    
    def test_shutdown_logs_message(self):
        """Test that shutdown logs a message."""
        with patch('src.runtime_adapter.logger') as mock_logger:
            shutdown()
            
            mock_logger.info.assert_called_once()
            call_args = mock_logger.info.call_args[0][0]
            assert "Shutting down" in call_args


class TestHealthCheck:
    """Tests for health_check function."""
    
    def test_health_check_healthy(self):
        """Test health check when agent is initialized."""
        with patch('src.runtime_adapter._config') as mock_config:
            mock_config.aws_region = "us-east-1"
            mock_config.bedrock_model_id = "amazon.nova-lite-v1:0"
            mock_config.coralogix_api_key = "test-key"
            
            result = health_check()
        
        assert result["status"] == "healthy"
        assert result["details"]["aws_region"] == "us-east-1"
        assert result["details"]["bedrock_model_id"] == "amazon.nova-lite-v1:0"
        assert result["details"]["coralogix_configured"] is True
    
    def test_health_check_unhealthy(self):
        """Test health check when agent is not initialized."""
        with patch('src.runtime_adapter._config', None):
            result = health_check()
        
        assert result["status"] == "unhealthy"
        assert "Agent not initialized" in result["details"]


class TestGetTraceId:
    """Tests for _get_trace_id function."""
    
    def test_get_trace_id_with_valid_span(self):
        """Test trace ID extraction with valid OTEL span."""
        with patch('src.runtime_adapter.trace.get_current_span') as mock_get_span:
            mock_span = Mock()
            mock_span_context = Mock()
            mock_span_context.is_valid = True
            mock_span_context.trace_id = 0x4bf92f3577b34da6a3ce929d0e0e4736
            mock_span.get_span_context.return_value = mock_span_context
            mock_get_span.return_value = mock_span
            
            trace_id = _get_trace_id()
            
            assert trace_id == '4bf92f3577b34da6a3ce929d0e0e4736'
    
    def test_get_trace_id_with_invalid_span(self):
        """Test trace ID extraction with invalid span."""
        with patch('src.runtime_adapter.trace.get_current_span') as mock_get_span:
            mock_span = Mock()
            mock_span_context = Mock()
            mock_span_context.is_valid = False
            mock_span.get_span_context.return_value = mock_span_context
            mock_get_span.return_value = mock_span
            
            trace_id = _get_trace_id()
            
            assert trace_id == ""
    
    def test_get_trace_id_with_no_span(self):
        """Test trace ID extraction when no span is available."""
        with patch('src.runtime_adapter.trace.get_current_span') as mock_get_span:
            mock_get_span.return_value = None
            
            trace_id = _get_trace_id()
            
            assert trace_id == ""
    
    def test_get_trace_id_with_exception(self):
        """Test trace ID extraction when exception occurs."""
        with patch('src.runtime_adapter.trace.get_current_span') as mock_get_span:
            mock_get_span.side_effect = Exception("Trace context error")
            
            trace_id = _get_trace_id()
            
            assert trace_id == ""


class TestLogging:
    """Tests for logging behavior."""
    
    def test_logs_request_metadata(self):
        """Test that request metadata is logged."""
        with patch('src.runtime_adapter._config') as mock_config:
            mock_config.aws_region = "us-east-1"
            
            with patch('src.runtime_adapter._processor') as mock_processor:
                mock_result = ProcessResult(
                    response_text="Response",
                    trace_id="trace-123",
                    token_usage=TokenUsage(input_tokens=5, output_tokens=10, total_tokens=15),
                    response_time_ms=100.0,
                    error=None
                )
                mock_processor.process_prompt.return_value = mock_result
                
                with patch('src.runtime_adapter.logger') as mock_logger:
                    payload = {"prompt": "Test prompt"}
                    invoke(payload)
                
                # Verify logging calls
                info_calls = [call for call in mock_logger.info.call_args_list]
                assert len(info_calls) >= 2  # At least request and response logs
    
    def test_logs_errors(self):
        """Test that errors are logged."""
        with patch('src.runtime_adapter._config') as mock_config:
            mock_config.aws_region = "us-east-1"
            
            with patch('src.runtime_adapter._processor') as mock_processor:
                mock_processor.process_prompt.side_effect = Exception("Test error")
                
                with patch('src.runtime_adapter.logger') as mock_logger:
                    payload = {"prompt": "Test prompt"}
                    invoke(payload)
                
                # Verify error was logged
                mock_logger.error.assert_called_once()
                call_args = mock_logger.error.call_args[0][0]
                assert "Error processing request" in call_args
