"""Unit tests for configuration validation."""

import os
import unittest
from unittest.mock import patch

from src.config import Configuration
from src.errors import ConfigurationError


class TestConfigurationValidation(unittest.TestCase):
    """Test configuration validation logic."""
    
    def setUp(self):
        """Set up test environment."""
        # Clear relevant environment variables before each test
        env_vars = [
            "AWS_REGION",
            "BEDROCK_MODEL_ID",
            "CORALOGIX_API_KEY",
            "OTEL_EXPORTER_OTLP_LOGS_ENDPOINT",
            "OTEL_EXPORTER_OTLP_ENDPOINT",
            "OTEL_EXPORTER_OTLP_METRICS_ENDPOINT",
            "DISABLE_ADOT_OBSERVABILITY",
            "OTEL_LOGS_EXPORTER",
            "OTEL_TRACES_EXPORTER",
            "OTEL_METRICS_EXPORTER",
            "OTEL_EXPORTER_OTLP_LOGS_HEADERS",
            "OTEL_EXPORTER_OTLP_HEADERS",
            "OTEL_EXPORTER_OTLP_METRICS_HEADERS"
        ]
        for var in env_vars:
            if var in os.environ:
                del os.environ[var]
    
    def test_valid_configuration(self):
        """Test loading valid configuration."""
        with patch.dict(os.environ, {
            "AWS_REGION": "us-east-1",
            "BEDROCK_MODEL_ID": "amazon.nova-lite-v1:0",
            "CORALOGIX_API_KEY": "test-api-key-12345"
        }):
            config = Configuration.load()
            self.assertEqual(config.aws_region, "us-east-1")
            self.assertEqual(config.bedrock_model_id, "amazon.nova-lite-v1:0")
            self.assertEqual(config.coralogix_api_key, "test-api-key-12345")
            self.assertEqual(config.coralogix_logs_endpoint, "https://ingress.coralogix.com:443")
            self.assertEqual(config.coralogix_traces_endpoint, "https://ingress.coralogix.com:443")
            self.assertEqual(config.coralogix_metrics_endpoint, "https://ingress.coralogix.com:443")
    
    def test_missing_aws_region(self):
        """Test that missing AWS_REGION raises ConfigurationError."""
        with patch.dict(os.environ, {
            "CORALOGIX_API_KEY": "test-api-key-12345"
        }, clear=True):
            with self.assertRaises(ConfigurationError) as context:
                Configuration.load()
            self.assertIn("AWS_REGION", str(context.exception.message))
    
    def test_invalid_aws_region(self):
        """Test that invalid AWS region raises ConfigurationError."""
        with patch.dict(os.environ, {
            "AWS_REGION": "invalid-region-99",
            "CORALOGIX_API_KEY": "test-api-key-12345"
        }):
            with self.assertRaises(ConfigurationError) as context:
                Configuration.load()
            self.assertIn("Invalid AWS region", str(context.exception.message))
    
    def test_empty_bedrock_model_id(self):
        """Test that empty BEDROCK_MODEL_ID raises ConfigurationError."""
        with patch.dict(os.environ, {
            "AWS_REGION": "us-east-1",
            "BEDROCK_MODEL_ID": "",
            "CORALOGIX_API_KEY": "test-api-key-12345"
        }):
            with self.assertRaises(ConfigurationError) as context:
                Configuration.load()
            self.assertIn("BEDROCK_MODEL_ID cannot be empty", str(context.exception.message))
    
    def test_missing_coralogix_api_key(self):
        """Test that missing CORALOGIX_API_KEY raises ConfigurationError."""
        with patch.dict(os.environ, {
            "AWS_REGION": "us-east-1"
        }, clear=True):
            with self.assertRaises(ConfigurationError) as context:
                Configuration.load()
            self.assertIn("CORALOGIX_API_KEY", str(context.exception.message))
    
    def test_empty_coralogix_api_key(self):
        """Test that empty CORALOGIX_API_KEY raises ConfigurationError."""
        with patch.dict(os.environ, {
            "AWS_REGION": "us-east-1",
            "CORALOGIX_API_KEY": "   "
        }):
            with self.assertRaises(ConfigurationError) as context:
                Configuration.load()
            self.assertIn("CORALOGIX_API_KEY", str(context.exception.message))
    
    def test_invalid_logs_endpoint_not_https(self):
        """Test that non-HTTPS logs endpoint raises ConfigurationError."""
        with patch.dict(os.environ, {
            "AWS_REGION": "us-east-1",
            "CORALOGIX_API_KEY": "test-api-key-12345",
            "OTEL_EXPORTER_OTLP_LOGS_ENDPOINT": "http://ingress.coralogix.com:443"
        }):
            with self.assertRaises(ConfigurationError) as context:
                Configuration.load()
            self.assertIn("Invalid Coralogix logs endpoint URL", str(context.exception.message))
    
    def test_invalid_traces_endpoint_not_https(self):
        """Test that non-HTTPS traces endpoint raises ConfigurationError."""
        with patch.dict(os.environ, {
            "AWS_REGION": "us-east-1",
            "CORALOGIX_API_KEY": "test-api-key-12345",
            "OTEL_EXPORTER_OTLP_ENDPOINT": "http://ingress.coralogix.com:443"
        }):
            with self.assertRaises(ConfigurationError) as context:
                Configuration.load()
            self.assertIn("Invalid Coralogix traces endpoint URL", str(context.exception.message))
    
    def test_invalid_metrics_endpoint_not_https(self):
        """Test that non-HTTPS metrics endpoint raises ConfigurationError."""
        with patch.dict(os.environ, {
            "AWS_REGION": "us-east-1",
            "CORALOGIX_API_KEY": "test-api-key-12345",
            "OTEL_EXPORTER_OTLP_METRICS_ENDPOINT": "http://ingress.coralogix.com:443"
        }):
            with self.assertRaises(ConfigurationError) as context:
                Configuration.load()
            self.assertIn("Invalid Coralogix metrics endpoint URL", str(context.exception.message))
    
    def test_invalid_logs_endpoint_empty(self):
        """Test that empty logs endpoint raises ConfigurationError."""
        with patch.dict(os.environ, {
            "AWS_REGION": "us-east-1",
            "CORALOGIX_API_KEY": "test-api-key-12345",
            "OTEL_EXPORTER_OTLP_LOGS_ENDPOINT": ""
        }):
            with self.assertRaises(ConfigurationError) as context:
                Configuration.load()
            self.assertIn("Invalid Coralogix logs endpoint URL", str(context.exception.message))
    
    def test_invalid_endpoint_malformed(self):
        """Test that malformed endpoint URL raises ConfigurationError."""
        with patch.dict(os.environ, {
            "AWS_REGION": "us-east-1",
            "CORALOGIX_API_KEY": "test-api-key-12345",
            "OTEL_EXPORTER_OTLP_LOGS_ENDPOINT": "https://"
        }):
            with self.assertRaises(ConfigurationError) as context:
                Configuration.load()
            self.assertIn("Invalid Coralogix logs endpoint URL", str(context.exception.message))
    
    def test_valid_custom_endpoints(self):
        """Test that valid custom HTTPS endpoints are accepted."""
        with patch.dict(os.environ, {
            "AWS_REGION": "us-west-2",
            "CORALOGIX_API_KEY": "test-api-key-12345",
            "OTEL_EXPORTER_OTLP_LOGS_ENDPOINT": "https://custom-logs.example.com:8443",
            "OTEL_EXPORTER_OTLP_ENDPOINT": "https://custom-traces.example.com:8443/v1/traces",
            "OTEL_EXPORTER_OTLP_METRICS_ENDPOINT": "https://custom-metrics.example.com:8443/v1/metrics"
        }):
            config = Configuration.load()
            self.assertEqual(config.coralogix_logs_endpoint, "https://custom-logs.example.com:8443")
            self.assertEqual(config.coralogix_traces_endpoint, "https://custom-traces.example.com:8443/v1/traces")
            self.assertEqual(config.coralogix_metrics_endpoint, "https://custom-metrics.example.com:8443/v1/metrics")
    
    def test_default_bedrock_model_id(self):
        """Test that BEDROCK_MODEL_ID has correct default value."""
        with patch.dict(os.environ, {
            "AWS_REGION": "eu-west-1",
            "CORALOGIX_API_KEY": "test-api-key-12345"
        }):
            config = Configuration.load()
            self.assertEqual(config.bedrock_model_id, "amazon.nova-lite-v1:0")
    
    def test_all_valid_aws_regions(self):
        """Test that all documented AWS regions are accepted."""
        valid_regions = [
            "us-east-1", "us-east-2", "us-west-1", "us-west-2",
            "eu-west-1", "eu-west-2", "eu-west-3", "eu-central-1", "eu-north-1", "eu-south-1",
            "ap-south-1", "ap-northeast-1", "ap-northeast-2", "ap-northeast-3",
            "ap-southeast-1", "ap-southeast-2", "ap-east-1",
            "ca-central-1", "sa-east-1", "me-south-1", "af-south-1",
            "us-gov-east-1", "us-gov-west-1",
            "cn-north-1", "cn-northwest-1"
        ]
        
        for region in valid_regions:
            with patch.dict(os.environ, {
                "AWS_REGION": region,
                "CORALOGIX_API_KEY": "test-api-key-12345"
            }):
                config = Configuration.load()
                self.assertEqual(config.aws_region, region)


if __name__ == "__main__":
    unittest.main()
