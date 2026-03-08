"""Unit tests for RequestProcessor."""

import pytest
import time
from unittest.mock import Mock, patch

from src.request_processor import RequestProcessor
from src.config import Configuration
from src.models import ProcessResult, BedrockResponse, TokenUsage
from src.errors import NetworkError, TimeoutError, ServiceUnavailableError


@pytest.fixture
def mock_config():
    """Create a mock configuration for testing."""
    config = Mock(spec=Configuration)
    config.aws_region = "us-east-1"
    config.bedrock_model_id = "amazon.nova-lite-v1:0"
    config.bedrock_timeout_seconds = 30
    config.bedrock_max_retries = 3
    return config


@pytest.fixture
def request_processor(mock_config):
    """Create a RequestProcessor instance with mocked BedrockClient."""
    with patch('src.request_processor.BedrockClient') as mock_client_class:
        processor = RequestProcessor(mock_config)
        processor.bedrock_client = Mock()
        processor.bedrock_client._get_trace_id = Mock(return_value="test-trace-id-123")
        return processor


class TestProcessPrompt:
    """Tests for process_prompt method."""
    
    def test_process_prompt_success(self, request_processor):
        """Test successful prompt processing."""
        # Mock successful Bedrock response
        mock_response = BedrockResponse(
            response_text="Test response",
            token_usage=TokenUsage(input_tokens=10, output_tokens=20, total_tokens=30),
            model_id="amazon.nova-lite-v1:0",
            finish_reason="end_turn"
        )
        request_processor.bedrock_client.send_prompt = Mock(return_value=mock_response)
        
        # Process prompt
        result = request_processor.process_prompt("Test prompt")
        
        # Verify result
        assert isinstance(result, ProcessResult)
        assert result.response_text == "Test response"
        assert result.trace_id == "test-trace-id-123"
        assert result.token_usage.input_tokens == 10
        assert result.token_usage.output_tokens == 20
        assert result.token_usage.total_tokens == 30
        assert result.response_time_ms > 0
        assert result.error is None
        
        # Verify client was called
        request_processor.bedrock_client.send_prompt.assert_called_once_with("Test prompt")
    
    def test_process_prompt_with_trace_context(self, request_processor):
        """Test prompt processing with trace context."""
        mock_response = BedrockResponse(
            response_text="Response",
            token_usage=TokenUsage(input_tokens=5, output_tokens=10, total_tokens=15),
            model_id="amazon.nova-lite-v1:0",
            finish_reason="end_turn"
        )
        request_processor.bedrock_client.send_prompt = Mock(return_value=mock_response)
        
        trace_context = {"traceparent": "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"}
        result = request_processor.process_prompt("Test prompt", trace_context=trace_context)
        
        assert result.response_text == "Response"
        assert result.trace_id == "test-trace-id-123"
    
    def test_process_prompt_with_error(self, request_processor):
        """Test prompt processing when error occurs."""
        # Mock client raising an exception
        request_processor.bedrock_client.send_prompt = Mock(
            side_effect=NetworkError("Network error", "trace-123", {})
        )
        
        result = request_processor.process_prompt("Test prompt")
        
        # Verify error handling
        assert result.response_text == ""
        assert result.trace_id == "test-trace-id-123"
        assert result.token_usage is None
        assert result.response_time_ms > 0
        assert result.error == "An error occurred processing your request"
    
    def test_process_prompt_measures_response_time(self, request_processor):
        """Test that response time is measured correctly."""
        mock_response = BedrockResponse(
            response_text="Response",
            token_usage=TokenUsage(input_tokens=5, output_tokens=10, total_tokens=15),
            model_id="amazon.nova-lite-v1:0",
            finish_reason="end_turn"
        )
        
        def slow_send_prompt(prompt):
            time.sleep(0.1)  # Simulate 100ms delay
            return mock_response
        
        request_processor.bedrock_client.send_prompt = slow_send_prompt
        
        result = request_processor.process_prompt("Test prompt")
        
        # Response time should be at least 100ms
        assert result.response_time_ms >= 100


class TestRetryWithBackoff:
    """Tests for retry logic with exponential backoff."""
    
    def test_retry_on_network_error(self, request_processor):
        """Test retry on network error."""
        mock_response = BedrockResponse(
            response_text="Success after retry",
            token_usage=TokenUsage(input_tokens=5, output_tokens=10, total_tokens=15),
            model_id="amazon.nova-lite-v1:0",
            finish_reason="end_turn"
        )
        
        # Fail twice, then succeed
        request_processor.bedrock_client.send_prompt = Mock(
            side_effect=[
                NetworkError("Network error 1", "trace-1", {}),
                NetworkError("Network error 2", "trace-2", {}),
                mock_response
            ]
        )
        
        with patch('time.sleep'):  # Mock sleep to speed up test
            result = request_processor._retry_with_backoff("Test prompt")
        
        assert result.response_text == "Success after retry"
        assert request_processor.bedrock_client.send_prompt.call_count == 3
    
    def test_retry_on_timeout_error(self, request_processor):
        """Test retry on timeout error."""
        mock_response = BedrockResponse(
            response_text="Success",
            token_usage=TokenUsage(input_tokens=5, output_tokens=10, total_tokens=15),
            model_id="amazon.nova-lite-v1:0",
            finish_reason="end_turn"
        )
        
        # Fail once, then succeed
        request_processor.bedrock_client.send_prompt = Mock(
            side_effect=[
                TimeoutError("Timeout", "trace-1", {}),
                mock_response
            ]
        )
        
        with patch('time.sleep'):
            result = request_processor._retry_with_backoff("Test prompt")
        
        assert result.response_text == "Success"
        assert request_processor.bedrock_client.send_prompt.call_count == 2
    
    def test_retry_on_service_unavailable(self, request_processor):
        """Test retry on service unavailable error."""
        mock_response = BedrockResponse(
            response_text="Success",
            token_usage=TokenUsage(input_tokens=5, output_tokens=10, total_tokens=15),
            model_id="amazon.nova-lite-v1:0",
            finish_reason="end_turn"
        )
        
        request_processor.bedrock_client.send_prompt = Mock(
            side_effect=[
                ServiceUnavailableError("Service unavailable", "trace-1", {}),
                mock_response
            ]
        )
        
        with patch('time.sleep'):
            result = request_processor._retry_with_backoff("Test prompt")
        
        assert result.response_text == "Success"
    
    def test_max_retries_exceeded(self, request_processor):
        """Test that max retries are respected."""
        # Always fail
        request_processor.bedrock_client.send_prompt = Mock(
            side_effect=NetworkError("Network error", "trace-1", {})
        )
        
        with patch('time.sleep'):
            with pytest.raises(NetworkError):
                request_processor._retry_with_backoff("Test prompt", max_retries=3)
        
        # Should try 4 times total (initial + 3 retries)
        assert request_processor.bedrock_client.send_prompt.call_count == 4
    
    def test_no_retry_on_non_recoverable_error(self, request_processor):
        """Test that non-recoverable errors are not retried."""
        from src.errors import AuthenticationError
        
        request_processor.bedrock_client.send_prompt = Mock(
            side_effect=AuthenticationError("Auth failed", "trace-1", {})
        )
        
        with pytest.raises(AuthenticationError):
            request_processor._retry_with_backoff("Test prompt")
        
        # Should only try once (no retries)
        assert request_processor.bedrock_client.send_prompt.call_count == 1
    
    def test_exponential_backoff_delays(self, request_processor):
        """Test that exponential backoff delays are correct."""
        request_processor.bedrock_client.send_prompt = Mock(
            side_effect=NetworkError("Network error", "trace-1", {})
        )
        
        with patch('time.sleep') as mock_sleep:
            with pytest.raises(NetworkError):
                request_processor._retry_with_backoff("Test prompt", max_retries=3)
        
        # Verify sleep was called with correct delays: 1s, 2s, 4s
        sleep_calls = [call[0][0] for call in mock_sleep.call_args_list]
        assert sleep_calls == [1, 2, 4]


class TestHandleError:
    """Tests for error handling."""
    
    def test_handle_error_returns_process_result(self, request_processor):
        """Test that error handling returns ProcessResult."""
        error = NetworkError("Test error", "trace-123", {})
        start_time = time.time()
        
        result = request_processor._handle_error(error, start_time)
        
        assert isinstance(result, ProcessResult)
        assert result.response_text == ""
        assert result.trace_id == "test-trace-id-123"
        assert result.token_usage is None
        assert result.response_time_ms > 0
        assert result.error == "An error occurred processing your request"
    
    def test_handle_error_logs_exception(self, request_processor):
        """Test that error handling logs the exception."""
        error = ValueError("Test error")
        start_time = time.time()
        
        with patch('src.request_processor.logger') as mock_logger:
            result = request_processor._handle_error(error, start_time)
        
        # Verify error was logged
        mock_logger.error.assert_called_once()
        call_args = mock_logger.error.call_args
        assert "Error processing prompt" in call_args[0][0]
        assert call_args[1]['exc_info'] is True
    
    def test_handle_error_no_sensitive_info(self, request_processor):
        """Test that error messages don't contain sensitive information."""
        error = Exception("Database password: secret123")
        start_time = time.time()
        
        result = request_processor._handle_error(error, start_time)
        
        # Generic error message should not contain sensitive info
        assert "secret123" not in result.error
        assert result.error == "An error occurred processing your request"


class TestLogging:
    """Tests for logging behavior."""
    
    def test_logs_prompt_metadata(self, request_processor):
        """Test that prompt metadata is logged."""
        mock_response = BedrockResponse(
            response_text="Response",
            token_usage=TokenUsage(input_tokens=5, output_tokens=10, total_tokens=15),
            model_id="amazon.nova-lite-v1:0",
            finish_reason="end_turn"
        )
        request_processor.bedrock_client.send_prompt = Mock(return_value=mock_response)
        
        with patch('src.request_processor.logger') as mock_logger:
            request_processor.process_prompt("Test prompt")
        
        # Verify logging calls
        info_calls = [call for call in mock_logger.info.call_args_list]
        assert len(info_calls) >= 2  # At least prompt and response logs
    
    def test_logs_response_metadata(self, request_processor):
        """Test that response metadata is logged."""
        mock_response = BedrockResponse(
            response_text="Response",
            token_usage=TokenUsage(input_tokens=5, output_tokens=10, total_tokens=15),
            model_id="amazon.nova-lite-v1:0",
            finish_reason="end_turn"
        )
        request_processor.bedrock_client.send_prompt = Mock(return_value=mock_response)
        
        with patch('src.request_processor.logger') as mock_logger:
            request_processor.process_prompt("Test prompt")
        
        # Check that response metadata was logged
        info_calls = mock_logger.info.call_args_list
        response_log = info_calls[-1]
        assert 'response_time_ms' in str(response_log)
