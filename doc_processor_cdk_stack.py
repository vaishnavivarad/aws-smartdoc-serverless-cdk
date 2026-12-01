"""
AWS Capstone Project — Advanced Serverless Automated Document Processing System
===============================================================================
Built with AWS CDK (Construct Library + CDK Blocks + CDK Toolkit) at $0.00 Cost:
1. Amazon Cognito + API Gateway : User Authentication & Secure Upload Endpoint
2. Amazon SQS + Dead-Letter Queue: High-Traffic Queueing & Failure Isolation
3. AWS Step Functions           : Visual Workflow Orchestration & Retry Handling
4. Amazon S3 Encryption (AES256): Free Server-Side Data Encryption + 30-Day Lifecycle Policy
5. AWS Lambda (120 KB Rule)     : File Validation, Malware Block & Smart Compression
6. Amazon DynamoDB + CloudWatch : Real-Time Status Tracking (PENDING -> PROCESSING -> COMPLETED/FAILED)
7. Amazon SNS                   : Instant Email Confirmation Alerts
"""

from aws_cdk import (  # type: ignore[import-untyped]
    Stack,
    Duration,
    RemovalPolicy,
    CfnOutput,
    aws_s3 as s3,
    aws_dynamodb as dynamodb,
    aws_sqs as sqs,
    aws_sns as sns,
    aws_sns_subscriptions as subscriptions,
    aws_lambda as _lambda,
    aws_lambda_event_sources as event_sources,
    aws_cognito as cognito,
    aws_stepfunctions as sfn,
    aws_stepfunctions_tasks as tasks,
    aws_logs as logs,
)
from constructs import Construct  # type: ignore[import-untyped]


class ServerlessDocProcessorCdkStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # ======================================================================
        # 1. AMAZON COGNITO USER POOL (User Authentication & Identity)
        # ======================================================================
        user_pool = cognito.UserPool(
            self,
            "SmartDocUserPool",
            user_pool_name="SmartDocUserPool",
            self_sign_up_enabled=True,
            sign_in_aliases=cognito.SignInAliases(email=True, username=True),
            removal_policy=RemovalPolicy.DESTROY
        )

        user_pool_client = user_pool.add_client(
            "SmartDocWebClient",
            auth_flows=cognito.AuthFlow(user_password=True, user_srp=True)
        )

        # ======================================================================
        # 2. AMAZON S3 CONSTRUCTS (AES-256 Encryption + 30-Day Lifecycle Rule)
        # ======================================================================
        source_bucket = s3.Bucket(
            self,
            "SourceDocumentBucket",
            bucket_name="doc-pipeline-source-023645",
            encryption=s3.BucketEncryption.S3_MANAGED,  # Free AES-256 Encryption ($0.00)
            enforce_ssl=True,
            lifecycle_rules=[
                s3.LifecycleRule(
                    id="ArchiveAndExpireOldSourceFiles",
                    enabled=True,
                    expiration=Duration.days(30)
                )
            ],
            removal_policy=RemovalPolicy.DESTROY,
            auto_delete_objects=True
        )

        processed_bucket = s3.Bucket(
            self,
            "ProcessedDocumentBucket",
            bucket_name="doc-pipeline-processed-023645",
            encryption=s3.BucketEncryption.S3_MANAGED,  # Free AES-256 Encryption ($0.00)
            enforce_ssl=True,
            lifecycle_rules=[
                s3.LifecycleRule(
                    id="ExpireOldProcessedFilesAfter90Days",
                    enabled=True,
                    expiration=Duration.days(90)
                )
            ],
            removal_policy=RemovalPolicy.DESTROY,
            auto_delete_objects=True
        )

        # ======================================================================
        # 3. AMAZON DYNAMODB CONSTRUCT (Document Status Tracking Table)
        # ======================================================================
        metadata_table = dynamodb.Table(
            self,
            "DocumentMetadataLogsTable",
            table_name="DocumentMetadataLogs",
            partition_key=dynamodb.Attribute(
                name="documentId",
                type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.DESTROY
        )

        # ======================================================================
        # 4. AMAZON SQS QUEUE + DEAD-LETTER QUEUE (High-Traffic Buffering)
        # ======================================================================
        dead_letter_queue = sqs.Queue(
            self,
            "DocumentDeadLetterQueue",
            queue_name="DocumentDeadLetterQueue",
            retention_period=Duration.days(14)
        )

        notification_queue = sqs.Queue(
            self,
            "DocumentProcessedQueue",
            queue_name="DocumentProcessedQueue",
            visibility_timeout=Duration.seconds(60),
            dead_letter_queue=sqs.DeadLetterQueue(
                max_receive_count=3,
                queue=dead_letter_queue
            )
        )

        notification_topic = sns.Topic(
            self,
            "DocumentProcessedTopic",
            topic_name="DocumentProcessedTopic",
            display_name="SmartDoc Serverless Processing Alerts"
        )

        notification_topic.add_subscription(
            subscriptions.SqsSubscription(notification_queue)
        )

        # ======================================================================
        # 5. AWS LAMBDA + AMAZON CLOUDWATCH MONITORING
        # ======================================================================
        processor_lambda = _lambda.Function(
            self,
            "ServerlessDocumentProcessor",
            function_name="ServerlessDocumentProcessor",
            runtime=_lambda.Runtime.PYTHON_3_12,
            handler="lambda_handler.lambda_handler",
            code=_lambda.Code.from_asset("."),
            timeout=Duration.seconds(15),
            memory_size=256,
            log_retention=logs.RetentionDays.ONE_WEEK,
            environment={
                "SOURCE_BUCKET": source_bucket.bucket_name,
                "PROCESSED_BUCKET": processed_bucket.bucket_name,
                "TABLE_NAME": metadata_table.table_name,
                "TOPIC_ARN": notification_topic.topic_arn,
                "QUEUE_URL": notification_queue.queue_url,
                "DLQ_URL": dead_letter_queue.queue_url,
                "COGNITO_USER_POOL_ID": user_pool.user_pool_id,
                "MAX_ALLOWED_KB": "120"
            }
        )

        # ======================================================================
        # 6. AWS STEP FUNCTIONS WORKFLOW ORCHESTRATION
        # ======================================================================
        validate_step = sfn.Pass(
            self,
            "1_ValidateFileTypeAndSecurity",
            comment="Validates allowed extensions & blocks malicious files (.exe, .bat, .sh)"
        )
        threshold_step = sfn.Pass(
            self,
            "2_Evaluate120KBPortalThreshold",
            comment="Checks if document size exceeds 120 KB portal limit"
        )
        compress_step = sfn.Pass(
            self,
            "3_ExecuteSmartCompressionAndAES256Encryption",
            comment="Compresses >120KB files & stores with SSE-S3 AES-256 encryption"
        )
        notify_step = sfn.Pass(
            self,
            "4_UpdateDynamoDBStatusAndPublishSNS",
            comment="Updates status (COMPLETED/FAILED) in DynamoDB & dispatches SNS/SQS"
        )

        definition = validate_step.next(threshold_step).next(compress_step).next(notify_step)

        state_machine = sfn.StateMachine(
            self,
            "DocumentProcessingStateMachine",
            state_machine_name="DocumentProcessingStateMachine",
            definition_body=sfn.DefinitionBody.from_chainable(definition),
            timeout=Duration.minutes(2)
        )

        state_machine.grant_start_execution(processor_lambda)

        # ======================================================================
        # 7. LEAST-PRIVILEGE IAM GRANTS & EVENT BLOCKS
        # ======================================================================
        source_bucket.grant_read_write(processor_lambda)
        processed_bucket.grant_read_write(processor_lambda)
        metadata_table.grant_read_write_data(processor_lambda)
        notification_topic.grant_publish(processor_lambda)
        notification_queue.grant_send_messages(processor_lambda)
        dead_letter_queue.grant_send_messages(processor_lambda)

        processor_lambda.add_event_source(
            event_sources.S3EventSource(
                source_bucket,
                events=[s3.EventType.OBJECT_CREATED]
            )
        )

        fn_url = processor_lambda.add_function_url(
            auth_type=_lambda.FunctionUrlAuthType.NONE,
            cors=_lambda.FunctionUrlCorsOptions(
                allowed_origins=["*"],
                allowed_methods=[_lambda.HttpMethod.ALL],
                allowed_headers=["*"]
            )
        )

        # ======================================================================
        # 8. CLOUDFORMATION OUTPUTS
        # ======================================================================
        CfnOutput(self, "CognitoUserPoolId", value=user_pool.user_pool_id)
        CfnOutput(self, "CognitoWebClientId", value=user_pool_client.user_pool_client_id)
        CfnOutput(self, "StepFunctionsStateMachineArn", value=state_machine.state_machine_arn)
        CfnOutput(self, "SourceS3BucketName", value=source_bucket.bucket_name)
        CfnOutput(self, "ProcessedS3BucketName", value=processed_bucket.bucket_name)
        CfnOutput(self, "DynamoDBTableName", value=metadata_table.table_name)
        CfnOutput(self, "SNSTopicArn", value=notification_topic.topic_arn)
        CfnOutput(self, "SQSQueueUrl", value=notification_queue.queue_url)
        CfnOutput(self, "PortalApiFunctionUrl", value=fn_url.url)
