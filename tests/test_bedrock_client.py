"""Unit tests for BedrockClient with Strands Agent."""

import pytest
from unittest.mock import Mock, patch, MagicMock

from src.bedrock_client import BedrockClient
from src.config import Configuration
from src.errors import NetworkError
from src.models import BedrockResponse, TokenUsage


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
def bedrock_client(mock_config):
    """Create a BedrockClient instance with mocked Strands Agent."""
    with patch('src.bedrock_client.Agent') as mock_agent_class:
        client = BedrockClient(mock_config)
        client.agent = Mock()
        return client


class TestBedrockClientInitialization:
    """Tests for BedrockClient initialization."""
    
    def test_initialization_with_valid_config(self, mock_config):
        """Test that BedrockClient initializes correctly with valid configuration."""
        with patch('src.bedrock_client.Agent') as mock_agent_class:
            client = BedrockClient(mock_config)
            
            assert client.config == mock_config
            
            # Verify Strands Agent was initialized with correct parameters
            mock_agent_class.assert_called_once_with(
                model=mock_config.bedrock_model_id,
                region=mock_config.aws_region,
                max_tokens=4096,
                temperature=0.7
            )


class TestSendPrompt:
    """Tests for send_prompt method."""
    
    def test_send_prompt_success(self, bedrock_client, mock_config):
        """Test successful prompt sending and response parsing."""
        # Mock successful Strands Agent response
        mock_result = Mock()
        mock_result.message = 'This is a test response'
        mock_result.input_tokens = 10
        mock_result.output_tokens = 20
        mock_result.total_tokens = 30
        mock_result.finish_reason = 'end_turn'
        
        bedrock_client.agent.return_value = mock_result
        
        # Send prompt
        result = bedrock_client.send_prompt("Test prompt")
        
        # Verify result
        assert isinstance(result, BedrockResponse)
        assert result.response_text == 'This is a test response'
        assert result.token_usage.input_tokens == 10
        assert result.token_usage.output_tokens == 20
        assert result.token_usage.total_tokens == 30
        assert result.model_id == mock_config.bedrock_model_id
        assert result.finish_reason == 'end_turn'
        
        # Verify agent was called correctly
        bedrock_client.agent.assert_called_once_with("Test prompt")
    
    def test_send_prompt_with_string_result(self, bedrock_client, mock_config):
        """Test handling of string result from Strands Agent."""
        # Mock Strands Agent returning a string
        bedrock_client.agent.return_value = "Simple string response"
        
        result = bedrock_client.send_prompt("Test prompt")
        
        assert result.response_text == "Simple string response"
        assert result.token_usage.input_tokens == 0
        assert result.token_usage.output_tokens == 0
        assert result.token_usage.total_tokens == 0
    
    def test_send_prompt_with_partial_metadata(self, bedrock_client):
        """Test handling of result with partial metadata."""
        # Mock result with only some attributes
        mock_result = Mock()
        mock_result.message = 'Response with partial metadata'
        # Missing token attributes
        del mock_result.input_tokens
        del mock_result.output_tokens
        del mock_result.total_tokens
        del mock_result.finish_reason
        
        bedrock_client.agent.return_value = mock_result
        
        result = bedrock_client.send_prompt("Test prompt")
        
        assert result.response_text == 'Response with partial metadata'
        assert result.token_usage.input_tokens == 0
        assert result.token_usage.output_tokens == 0
        assert result.token_usage.total_tokens == 0
        assert result.finish_reason == 'end_turn'  # Default value
    
    def test_send_prompt_agent_exception(self, bedrock_client):
        """Test handling of exceptions from Strands Agent."""
        # Mock agent raising an exception
        bedrock_client.agent.side_effect = Exception("Agent invocation failed")
        
        with pytest.raises(NetworkError) as exc_info:
            bedrock_client.send_prompt("Test prompt")
        
        assert "Strands Agent invocation failed" in str(exc_info.value.message)
        assert exc_info.value.details['error_type'] == 'Exception'
    
    def test_send_prompt_with_empty_prompt(self, bedrock_client):
        """Test sending empty prompt."""
        mock_result = Mock()
        mock_result.message = 'Response to empty prompt'
        bedrock_client.agent.return_value = mock_result
        
        result = bedrock_client.send_prompt("")
        
        assert result.response_text == 'Response to empty prompt'
        bedrock_client.agent.assert_called_once_with("")
    
    def test_send_prompt_with_long_prompt(self, bedrock_client):
        """Test sending very long prompt."""
        long_prompt = "A" * 10000
        mock_result = Mock()
        mock_result.message = 'Response to long prompt'
        bedrock_client.agent.return_value = mock_result
        
        result = bedrock_client.send_prompt(long_prompt)
        
        assert result.response_text == 'Response to long prompt'
        bedrock_client.agent.assert_called_once_with(long_prompt)


class TestTraceIdExtraction:
    """Tests for trace ID extraction."""
    
    def test_get_trace_id_with_valid_span(self, bedrock_client):
        """Test trace ID extraction with valid OTEL span."""
        with patch('src.bedrock_client.trace.get_current_span') as mock_get_span:
            mock_span = Mock()
            mock_span_context = Mock()
            mock_span_context.is_valid = True
            mock_span_context.trace_id = 0x4bf92f3577b34da6a3ce929d0e0e4736
            mock_span.get_span_context.return_value = mock_span_context
            mock_get_span.return_value = mock_span
            
            trace_id = bedrock_client._get_trace_id()
            
            assert trace_id == '4bf92f3577b34da6a3ce929d0e0e4736'
    
    def test_get_trace_id_with_invalid_span(self, bedrock_client):
        """Test trace ID extraction with invalid span."""
        with patch('src.bedrock_client.trace.get_current_span') as mock_get_span:
            mock_span = Mock()
            mock_span_context = Mock()
            mock_span_context.is_valid = False
            mock_span.get_span_context.return_value = mock_span_context
            mock_get_span.return_value = mock_span
            
            trace_id = bedrock_client._get_trace_id()
            
            assert trace_id == ""
    
    def test_get_trace_id_with_no_span(self, bedrock_client):
        """Test trace ID extraction when no span is available."""
        with patch('src.bedrock_client.trace.get_current_span') as mock_get_span:
            mock_get_span.return_value = None
            
            trace_id = bedrock_client._get_trace_id()
            
            assert trace_id == ""
    
    def test_get_trace_id_with_exception(self, bedrock_client):
        """Test trace ID extraction when exception occurs."""
        with patch('src.bedrock_client.trace.get_current_span') as mock_get_span:
            mock_get_span.side_effect = Exception("Trace context error")
            
            trace_id = bedrock_client._get_trace_id()
            
            assert trace_id == ""
