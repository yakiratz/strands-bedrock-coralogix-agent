"""Configuration management for Strands Bedrock Coralogix Agent."""

import os
from dataclasses import dataclass
from typing import Optional

from .errors import ConfigurationError


@dataclass
class Configuration:
    """Agent configuration loaded from environment variables."""
    
    aws_region: str
    bedrock_model_id: str = "amazon.nova-lite-v1:0"
    bedrock_timeout_seconds: int = 30
    bedrock_max_retries: int = 3
    coralogix_api_key: str = ""
    coralogix_logs_endpoint: str = "https://ingress.eu1.coralogix.com:443/v1/logs"
    coralogix_traces_endpoint: str = "https://ingress.eu1.coralogix.com:443/v1/traces"
    coralogix_metrics_endpoint: str = "https://ingress.eu1.coralogix.com:443/v1/metrics"
    disable_adot_observability: bool = True
    
    @staticmethod
    def load() -> "Configuration":
        """
        Load and validate configuration from environment variables.
        
        Reads configuration from environment variables and validates required values.
        OTEL environment variables are set lazily when needed, not at load time.
        
        Environment Variables:
            AWS_REGION: AWS region for Bedrock (required)
            BEDROCK_MODEL_ID: Bedrock model identifier (default: "amazon.nova-lite-v1:0")
            CORALOGIX_API_KEY: Coralogix API key for authentication (required)
        
        Returns:
            Configuration: Validated configuration object
            
        Raises:
            ConfigurationError: If required variables are missing or invalid
        """
        # Read AWS_REGION (required)
        aws_region = os.environ.get("AWS_REGION", "").strip()
        if not aws_region:
            raise ConfigurationError(
                message="AWS_REGION environment variable is required",
                trace_id="",
                details={"variable": "AWS_REGION"}
            )
        
        # Validate AWS region format (basic validation)
        if not _is_valid_aws_region(aws_region):
            raise ConfigurationError(
                message=f"Invalid AWS region format: {aws_region}",
                trace_id="",
                details={"variable": "AWS_REGION", "value": aws_region}
            )
        
        # Read BEDROCK_MODEL_ID (optional, has default)
        bedrock_model_id = os.environ.get("BEDROCK_MODEL_ID", "amazon.nova-lite-v1:0").strip()
        
        # Validate Bedrock model ID is non-empty
        if not bedrock_model_id:
            raise ConfigurationError(
                message="BEDROCK_MODEL_ID cannot be empty",
                trace_id="",
                details={"variable": "BEDROCK_MODEL_ID"}
            )
        
        # Read CORALOGIX_API_KEY (required)
        coralogix_api_key = os.environ.get("CORALOGIX_API_KEY", "").strip()
        if not coralogix_api_key:
            raise ConfigurationError(
                message="CORALOGIX_API_KEY environment variable is required",
                trace_id="",
                details={"variable": "CORALOGIX_API_KEY"}
            )
        
        # Validate Coralogix endpoint URLs
        # EU1 region endpoints (for team URL: heroku-54771.coralogix.com)
        # Old domain: coralogix.com → New domain: eu1.coralogix.com
        # OTLP HTTP requires the full path including /v1/traces
        coralogix_logs_endpoint = "https://ingress.eu1.coralogix.com:443/v1/logs"
        coralogix_traces_endpoint = "https://ingress.eu1.coralogix.com:443/v1/traces"
        coralogix_metrics_endpoint = "https://ingress.eu1.coralogix.com:443/v1/metrics"
        
        # Allow override from environment variables (for testing)
        if "OTEL_EXPORTER_OTLP_LOGS_ENDPOINT" in os.environ:
            coralogix_logs_endpoint = os.environ["OTEL_EXPORTER_OTLP_LOGS_ENDPOINT"].strip()
        if "OTEL_EXPORTER_OTLP_ENDPOINT" in os.environ:
            coralogix_traces_endpoint = os.environ["OTEL_EXPORTER_OTLP_ENDPOINT"].strip()
        if "OTEL_EXPORTER_OTLP_METRICS_ENDPOINT" in os.environ:
            coralogix_metrics_endpoint = os.environ["OTEL_EXPORTER_OTLP_METRICS_ENDPOINT"].strip()
        
        # Validate all endpoint URLs are valid HTTPS URLs
        if not _is_valid_https_url(coralogix_logs_endpoint):
            raise ConfigurationError(
                message=f"Invalid Coralogix logs endpoint URL: {coralogix_logs_endpoint}",
                trace_id="",
                details={"variable": "OTEL_EXPORTER_OTLP_LOGS_ENDPOINT", "value": coralogix_logs_endpoint}
            )
        
        if not _is_valid_https_url(coralogix_traces_endpoint):
            raise ConfigurationError(
                message=f"Invalid Coralogix traces endpoint URL: {coralogix_traces_endpoint}",
                trace_id="",
                details={"variable": "OTEL_EXPORTER_OTLP_ENDPOINT", "value": coralogix_traces_endpoint}
            )
        
        if not _is_valid_https_url(coralogix_metrics_endpoint):
            raise ConfigurationError(
                message=f"Invalid Coralogix metrics endpoint URL: {coralogix_metrics_endpoint}",
                trace_id="",
                details={"variable": "OTEL_EXPORTER_OTLP_METRICS_ENDPOINT", "value": coralogix_metrics_endpoint}
            )
        
        # Create configuration object
        config = Configuration(
            aws_region=aws_region,
            bedrock_model_id=bedrock_model_id,
            coralogix_api_key=coralogix_api_key,
            coralogix_logs_endpoint=coralogix_logs_endpoint,
            coralogix_traces_endpoint=coralogix_traces_endpoint,
            coralogix_metrics_endpoint=coralogix_metrics_endpoint
        )
        
        # DON'T set OTEL environment variables here - do it lazily when needed
        # This speeds up module import time significantly
        
        return config


def _is_valid_aws_region(region: str) -> bool:
    """
    Validate AWS region format.
    
    Args:
        region: AWS region string to validate
        
    Returns:
        bool: True if region format is valid
    """
    # Basic validation: region should match pattern like us-east-1, eu-west-2, etc.
    # Valid regions have format: <geo>-<direction>-<number> or <geo>-<direction>
    valid_regions = {
        # US regions
        "us-east-1", "us-east-2", "us-west-1", "us-west-2",
        # EU regions
        "eu-west-1", "eu-west-2", "eu-west-3", "eu-central-1", "eu-north-1", "eu-south-1",
        # Asia Pacific regions
        "ap-south-1", "ap-northeast-1", "ap-northeast-2", "ap-northeast-3",
        "ap-southeast-1", "ap-southeast-2", "ap-east-1",
        # Other regions
        "ca-central-1", "sa-east-1", "me-south-1", "af-south-1",
        # GovCloud
        "us-gov-east-1", "us-gov-west-1",
        # China regions
        "cn-north-1", "cn-northwest-1"
    }
    return region in valid_regions


def _is_valid_https_url(url: str) -> bool:
    """
    Validate that a URL is a valid HTTPS URL.
    
    Args:
        url: URL string to validate
        
    Returns:
        bool: True if URL is a valid HTTPS URL
    """
    if not url:
        return False
    
    # Must start with https://
    if not url.startswith("https://"):
        return False
    
    # Basic validation: must have a domain after https://
    # Remove https:// prefix and check for domain
    domain_part = url[8:]  # Remove "https://"
    
    # Must have at least a domain name
    if not domain_part or domain_part.startswith("/"):
        return False
    
    # Check for valid characters (basic check)
    # Domain can contain alphanumeric, dots, hyphens, colons (for port), and slashes (for path)
    import re
    # Pattern: domain (with optional port) and optional path
    pattern = r'^[a-zA-Z0-9]([a-zA-Z0-9\-\.]*[a-zA-Z0-9])?(:[0-9]+)?(/.*)?$'
    return bool(re.match(pattern, domain_part))


def _configure_otel_environment(config: Configuration) -> None:
    """
    Configure OTEL environment variables for Coralogix export.
    
    Sets environment variables to configure OTEL exporters to send data
    directly to Coralogix instead of CloudWatch.
    
    Args:
        config: Configuration object with Coralogix settings
    """
    # Disable AgentCore's default CloudWatch export
    os.environ["DISABLE_ADOT_OBSERVABILITY"] = "true"
    
    # Configure OTEL logs exporter
    os.environ["OTEL_LOGS_EXPORTER"] = "otlp"
    os.environ["OTEL_EXPORTER_OTLP_LOGS_ENDPOINT"] = config.coralogix_logs_endpoint
    os.environ["OTEL_EXPORTER_OTLP_LOGS_HEADERS"] = f"Authorization=Bearer {config.coralogix_api_key}"
    
    # Configure OTEL traces exporter
    os.environ["OTEL_TRACES_EXPORTER"] = "otlp"
    os.environ["OTEL_EXPORTER_OTLP_ENDPOINT"] = config.coralogix_traces_endpoint
    os.environ["OTEL_EXPORTER_OTLP_HEADERS"] = f"Authorization=Bearer {config.coralogix_api_key}"
    
    # Configure OTEL metrics exporter
    os.environ["OTEL_METRICS_EXPORTER"] = "otlp"
    os.environ["OTEL_EXPORTER_OTLP_METRICS_ENDPOINT"] = config.coralogix_metrics_endpoint
    os.environ["OTEL_EXPORTER_OTLP_METRICS_HEADERS"] = f"Authorization=Bearer {config.coralogix_api_key}"
