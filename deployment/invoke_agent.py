"""Invoke deployed Strands Bedrock Coralogix Agent."""

import boto3
import json
import sys
import uuid


def invoke_agent(agent_runtime_arn, prompt, region='us-east-1'):
    """
    Invoke the deployed agent.
    
    Args:
        agent_runtime_arn: ARN of the deployed agent runtime
        prompt: Text prompt to send to the agent
        region: AWS region (default: us-east-1)
    """
    # Create AgentCore client
    client = boto3.client('bedrock-agentcore', region_name=region)
    
    # Generate session ID (must be 33+ characters)
    session_id = str(uuid.uuid4()) + str(uuid.uuid4())[:5]
    
    print("=== Invoking Strands Bedrock Coralogix Agent ===")
    print(f"Agent ARN: {agent_runtime_arn}")
    print(f"Session ID: {session_id}")
    print(f"Prompt: {prompt}")
    print("")
    
    try:
        # Prepare payload
        payload = json.dumps({"prompt": prompt}).encode()
        
        # Invoke agent
        response = client.invoke_agent_runtime(
            agentRuntimeArn=agent_runtime_arn,
            runtimeSessionId=session_id,
            payload=payload,
            qualifier="DEFAULT"
        )
        
        # Read response
        response_body = response['response'].read()
        response_data = json.loads(response_body)
        
        print("=== Agent Response ===")
        print(json.dumps(response_data, indent=2))
        print("")
        
        # Display key information
        if 'response' in response_data:
            print("Response Text:")
            print(response_data['response'])
            print("")
        
        if 'trace_id' in response_data:
            print(f"Trace ID: {response_data['trace_id']}")
        
        if 'token_usage' in response_data:
            usage = response_data['token_usage']
            print(f"Token Usage: {usage['total_tokens']} total "
                  f"({usage['input_tokens']} input, {usage['output_tokens']} output)")
        
        if 'response_time_ms' in response_data:
            print(f"Response Time: {response_data['response_time_ms']:.2f}ms")
        
        if 'error' in response_data:
            print(f"Error: {response_data['error']}")
        
        print("")
        return response_data
        
    except Exception as e:
        print(f"ERROR: Failed to invoke agent: {str(e)}")
        sys.exit(1)


def main():
    """Main invocation function."""
    # Check command line arguments
    if len(sys.argv) < 2:
        print("Usage: python deployment/invoke_agent.py <agent_runtime_arn> [prompt]")
        print("")
        print("Example:")
        print("  python deployment/invoke_agent.py \\")
        print("    arn:aws:bedrock-agentcore:us-east-1:123456789012:runtime/my-agent-abc123 \\")
        print("    'What is artificial intelligence?'")
        sys.exit(1)
    
    agent_runtime_arn = sys.argv[1]
    prompt = sys.argv[2] if len(sys.argv) > 2 else "Hello, how are you?"
    
    # Invoke agent
    invoke_agent(agent_runtime_arn, prompt)


if __name__ == "__main__":
    main()
