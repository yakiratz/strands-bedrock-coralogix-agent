"""Unit tests for OTEL environment variable configuration."""

import os
import unittest
from unittest.mock import patch

from src.config import Configuration
from src.errors import ConfigurationError


class TestOTELConfiguration(unittest.TestCase):
    """Test OTEL environment variable configuration."""
    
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
    
    def test_disable_adot_observability_set(self):
        """
        Test that DISABLE_ADOT_OBSERVABILITY is set to true.
        
        Property 19: DISABLE_ADOT_OBSERVABILITY Configuration
        Validates: Requirements 11.1, 11.2
        """
        with patch.dict(os.environ, {
            "AWS_REGION": "us-east-1",
            "CORALOGIX_API_KEY": "test-api-key-12345"
        }):
            Configuration.load()
            
            # Verify DISABLE_ADOT_OBSERVABILITY is set to "true"
            self.assertEqual(os.environ.get("DISABLE_ADOT_OBSERVABILITY"), "true")
    
    def test_otel_logs_exporter_configuration(self):
        """
        Test that OTEL logs exporter is configured correctly.
        
        Property 20: OTEL Logs Exporter Configuration
        Validates: Requirements 12.1, 12.2, 12.3, 12.5
        """
        test_api_key = "test-coralogix-api-key-67890"
        
        with patch.dict(os.environ, {
            "AWS_REGION": "us-east-1",
            "CORALOGIX_API_KEY": test_api_key
        }):
            Configuration.load()
            
            # Verify OTEL_LOGS_EXPORTER is set to "otlp"
            self.assertEqual(os.environ.get("OTEL_LOGS_EXPORTER"), "otlp")
            
            # Verify OTEL_EXPORTER_OTLP_LOGS_ENDPOINT is set to Coralogix endpoint
            self.assertEqual(
                os.environ.get("OTEL_EXPORTER_OTLP_LOGS_ENDPOINT"),
                "https://ingress.coralogix.com:443"
            )
            
            # Verify OTEL_EXPORTER_OTLP_LOGS_HEADERS includes Authorization Bearer token
            expected_header = f"Authorization=Bearer {test_api_key}"
            self.assertEqual(
                os.environ.get("OTEL_EXPORTER_OTLP_LOGS_HEADERS"),
                expected_header
            )
    
    def test_otel_traces_exporter_configuration(self):
        """
        Test that OTEL traces exporter is configured correctly.
        
        Property 21: OTEL Traces Exporter Configuration
        Validates: Requirements 13.1, 13.2, 13.3, 13.5
        """
        test_api_key = "test-coralogix-api-key-67890"
        
        with patch.dict(os.environ, {
            "AWS_REGION": "us-east-1",
            "CORALOGIX_API_KEY": test_api_key
        }):
            Configuration.load()
            
            # Verify OTEL_TRACES_EXPORTER is set to "otlp"
            self.assertEqual(os.environ.get("OTEL_TRACES_EXPORTER"), "otlp")
            
            # Verify OTEL_EXPORTER_OTLP_ENDPOINT is set to Coralogix endpoint
            self.assertEqual(
                os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT"),
                "https://ingress.coralogix.com:443"
            )
            
            # Verify OTEL_EXPORTER_OTLP_HEADERS includes Authorization Bearer token
            expected_header = f"Authorization=Bearer {test_api_key}"
            self.assertEqual(
                os.environ.get("OTEL_EXPORTER_OTLP_HEADERS"),
                expected_header
            )
    
    def test_otel_metrics_exporter_configuration(self):
        """
        Test that OTEL metrics exporter is configured correctly.
        
        Property 22: OTEL Metrics Exporter Configuration
        Validates: Requirements 14.1, 14.2, 14.3, 14.5
        """
        test_api_key = "test-coralogix-api-key-67890"
        
        with patch.dict(os.environ, {
            "AWS_REGION": "us-east-1",
            "CORALOGIX_API_KEY": test_api_key
        }):
            Configuration.load()
            
            # Verify OTEL_METRICS_EXPORTER is set to "otlp"
            self.assertEqual(os.environ.get("OTEL_METRICS_EXPORTER"), "otlp")
            
            # Verify OTEL_EXPORTER_OTLP_METRICS_ENDPOINT is set to Coralogix endpoint
            self.assertEqual(
                os.environ.get("OTEL_EXPORTER_OTLP_METRICS_ENDPOINT"),
                "https://ingress.coralogix.com:443"
            )
            
            # Verify OTEL_EXPORTER_OTLP_METRICS_HEADERS includes Authorization Bearer token
            expected_header = f"Authorization=Bearer {test_api_key}"
            self.assertEqual(
                os.environ.get("OTEL_EXPORTER_OTLP_METRICS_HEADERS"),
                expected_header
            )
    
    def test_all_otel_variables_set_together(self):
        """
        Test that all OTEL environment variables are set together in one load() call.
        
        Validates: Requirements 11.1, 11.3, 12.1, 12.2, 12.3, 13.1, 13.2, 13.3, 14.1, 14.2, 14.3
        """
        test_api_key = "comprehensive-test-key-99999"
        
        with patch.dict(os.environ, {
            "AWS_REGION": "eu-west-1",
            "CORALOGIX_API_KEY": test_api_key
        }):
            Configuration.load()
            
            # Verify all OTEL environment variables are set
            self.assertEqual(os.environ.get("DISABLE_ADOT_OBSERVABILITY"), "true")
            
            # Logs
            self.assertEqual(os.environ.get("OTEL_LOGS_EXPORTER"), "otlp")
            self.assertEqual(
                os.environ.get("OTEL_EXPORTER_OTLP_LOGS_ENDPOINT"),
                "https://ingress.coralogix.com:443"
            )
            self.assertEqual(
                os.environ.get("OTEL_EXPORTER_OTLP_LOGS_HEADERS"),
                f"Authorization=Bearer {test_api_key}"
            )
            
            # Traces
            self.assertEqual(os.environ.get("OTEL_TRACES_EXPORTER"), "otlp")
            self.assertEqual(
                os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT"),
                "https://ingress.coralogix.com:443"
            )
            self.assertEqual(
                os.environ.get("OTEL_EXPORTER_OTLP_HEADERS"),
                f"Authorization=Bearer {test_api_key}"
            )
            
            # Metrics
            self.assertEqual(os.environ.get("OTEL_METRICS_EXPORTER"), "otlp")
            self.assertEqual(
                os.environ.get("OTEL_EXPORTER_OTLP_METRICS_ENDPOINT"),
                "https://ingress.coralogix.com:443"
            )
            self.assertEqual(
                os.environ.get("OTEL_EXPORTER_OTLP_METRICS_HEADERS"),
                f"Authorization=Bearer {test_api_key}"
            )
    
    def test_otel_config_with_custom_endpoints(self):
        """
        Test that OTEL configuration works with custom endpoint overrides.
        
        Validates: Requirements 12.2, 13.2, 14.2
        """
        test_api_key = "custom-endpoint-test-key"
        custom_logs_endpoint = "https://custom-logs.coralogix.com:9443"
        custom_traces_endpoint = "https://custom-traces.coralogix.com:9443"
        custom_metrics_endpoint = "https://custom-metrics.coralogix.com:9443"
        
        with patch.dict(os.environ, {
            "AWS_REGION": "ap-southeast-1",
            "CORALOGIX_API_KEY": test_api_key,
            "OTEL_EXPORTER_OTLP_LOGS_ENDPOINT": custom_logs_endpoint,
            "OTEL_EXPORTER_OTLP_ENDPOINT": custom_traces_endpoint,
            "OTEL_EXPORTER_OTLP_METRICS_ENDPOINT": custom_metrics_endpoint
        }):
            Configuration.load()
            
            # Verify custom endpoints are used
            self.assertEqual(
                os.environ.get("OTEL_EXPORTER_OTLP_LOGS_ENDPOINT"),
                custom_logs_endpoint
            )
            self.assertEqual(
                os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT"),
                custom_traces_endpoint
            )
            self.assertEqual(
                os.environ.get("OTEL_EXPORTER_OTLP_METRICS_ENDPOINT"),
                custom_metrics_endpoint
            )
            
            # Verify headers still use the API key
            self.assertEqual(
                os.environ.get("OTEL_EXPORTER_OTLP_LOGS_HEADERS"),
                f"Authorization=Bearer {test_api_key}"
            )
            self.assertEqual(
                os.environ.get("OTEL_EXPORTER_OTLP_HEADERS"),
                f"Authorization=Bearer {test_api_key}"
            )
            self.assertEqual(
                os.environ.get("OTEL_EXPORTER_OTLP_METRICS_HEADERS"),
                f"Authorization=Bearer {test_api_key}"
            )
    
    def test_otel_config_persists_across_multiple_loads(self):
        """
        Test that OTEL configuration persists and can be updated on subsequent loads.
        """
        # First load with one API key
        first_api_key = "first-api-key-11111"
        with patch.dict(os.environ, {
            "AWS_REGION": "us-west-2",
            "CORALOGIX_API_KEY": first_api_key
        }):
            Configuration.load()
            
            self.assertEqual(
                os.environ.get("OTEL_EXPORTER_OTLP_LOGS_HEADERS"),
                f"Authorization=Bearer {first_api_key}"
            )
        
        # Second load with different API key
        second_api_key = "second-api-key-22222"
        with patch.dict(os.environ, {
            "AWS_REGION": "us-west-2",
            "CORALOGIX_API_KEY": second_api_key
        }):
            Configuration.load()
            
            # Verify the headers are updated with new API key
            self.assertEqual(
                os.environ.get("OTEL_EXPORTER_OTLP_LOGS_HEADERS"),
                f"Authorization=Bearer {second_api_key}"
            )
            self.assertEqual(
                os.environ.get("OTEL_EXPORTER_OTLP_HEADERS"),
                f"Authorization=Bearer {second_api_key}"
            )
            self.assertEqual(
                os.environ.get("OTEL_EXPORTER_OTLP_METRICS_HEADERS"),
                f"Authorization=Bearer {second_api_key}"
            )


if __name__ == "__main__":
    unittest.main()
