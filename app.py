#!/usr/bin/env python3
import os
import aws_cdk as cdk  # type: ignore[import-untyped]
from doc_processor_cdk_stack import ServerlessDocProcessorCdkStack

app = cdk.App()

ServerlessDocProcessorCdkStack(
    app,
    "ServerlessDocProcessorCdkStack",
    env=cdk.Environment(
        account=os.getenv("CDK_DEFAULT_ACCOUNT", "954257023645"),
        region=os.getenv("CDK_DEFAULT_REGION", "us-east-1")
    ),
    description="AWS Capstone Project: Serverless Automated Document Processing Pipeline built with AWS CDK Construct Library, CDK Blocks & CDK Toolkit"
)

app.synth()
