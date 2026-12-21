from pathlib import Path
from typing import Any

from constructs import Construct
import aws_cdk as cdk
from aws_cdk import (
    Duration,
    RemovalPolicy,
    Stack,
    aws_apigatewayv2 as apigatewayv2,
    aws_apigatewayv2_integrations as apigatewayv2_integrations,
    aws_cloudfront as cloudfront,
    aws_cloudfront_origins as cloudfront_origins,
    aws_cloudwatch as cloudwatch,
    aws_cloudwatch_actions as cloudwatch_actions,
    aws_iam as iam,
    aws_lambda as lambda_,
    aws_logs as logs,
    aws_s3 as s3,
    aws_s3_deployment as s3_deployment,
    aws_sns as sns,
    aws_sns_subscriptions as sns_subscriptions,
)


class ClaimMatcherStack(Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        **kwargs: Any,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        infrastructure_directory = Path(__file__).resolve().parent
        site_directory = infrastructure_directory / ".build" / "frontend-assets" / "browser"
        backend_directory = infrastructure_directory / ".build" / "backend"
        email = cdk.CfnParameter(
            self,
            "AlarmEmail",
            type="String",
            description="Email address for service alarm notifications.",
            min_length=3,
            allowed_pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$",
            constraint_description="Enter a valid email address.",
        )

        notifications = sns.Topic(
            self,
            "OperationsNotifications",
            display_name="Claim Matcher operational alerts",
        )
        notifications.add_subscription(sns_subscriptions.EmailSubscription(email.value_as_string))

        site_bucket = s3.Bucket(
            self,
            "FrontendBucket",
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            encryption=s3.BucketEncryption.S3_MANAGED,
            enforce_ssl=True,
            versioned=False,
            removal_policy=RemovalPolicy.DESTROY,
            auto_delete_objects=True,
        )

        backend_logs = logs.LogGroup(
            self,
            "BackendLogGroup",
            log_group_name="/aws/lambda/claim-matcher-backend",
            retention=logs.RetentionDays.ONE_WEEK,
            removal_policy=RemovalPolicy.DESTROY,
        )

        runtime_role = iam.Role(
            self,
            "BackendRuntimeRole",
            assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"),
            description="Writes the backend's short-retention CloudWatch logs only.",
        )
        runtime_role.add_to_policy(
            iam.PolicyStatement(
                actions=[
                    "logs:CreateLogGroup",
                    "logs:CreateLogStream",
                    "logs:PutLogEvents",
                ],
                resources=[backend_logs.log_group_arn],
            )
        )
        runtime_role.add_to_policy(
            iam.PolicyStatement(
                actions=["sns:Publish"],
                resources=[notifications.topic_arn],
            )
        )

        backend = lambda_.DockerImageFunction(
            self,
            "BackendFunction",
            function_name="claim-matcher-backend",
            code=lambda_.DockerImageCode.from_image_asset(str(backend_directory)),
            role=runtime_role,
            memory_size=1024,
            timeout=Duration.seconds(28),
            log_group=backend_logs,
            logging_format=lambda_.LoggingFormat.JSON,
            application_log_level_v2=lambda_.ApplicationLogLevel.INFO,
            system_log_level_v2=lambda_.SystemLogLevel.INFO,
            environment={
                "ERROR_NOTIFICATION_TOPIC_ARN": notifications.topic_arn,
                "LOG_LEVEL": "INFO",
            },
        )

        integration = apigatewayv2_integrations.HttpLambdaIntegration("BackendIntegration", backend)
        api = apigatewayv2.HttpApi(
            self,
            "BackendApi",
            default_integration=integration,
            create_default_stage=False,
        )
        api.add_stage(
            "DefaultStage",
            stage_name="$default",
            auto_deploy=True,
            throttle=apigatewayv2.ThrottleSettings(rate_limit=25, burst_limit=50),
        )

        security_headers = cloudfront.ResponseHeadersPolicy(
            self,
            "SecurityHeaders",
            security_headers_behavior=cloudfront.ResponseSecurityHeadersBehavior(
                content_type_options=cloudfront.ResponseHeadersContentTypeOptions(override=True),
                frame_options=cloudfront.ResponseHeadersFrameOptions(
                    frame_option=cloudfront.HeadersFrameOption.DENY,
                    override=True,
                ),
                referrer_policy=cloudfront.ResponseHeadersReferrerPolicy(
                    referrer_policy=cloudfront.HeadersReferrerPolicy.STRICT_ORIGIN_WHEN_CROSS_ORIGIN,
                    override=True,
                ),
                strict_transport_security=cloudfront.ResponseHeadersStrictTransportSecurity(
                    access_control_max_age=Duration.seconds(31_536_000),
                    include_subdomains=True,
                    preload=True,
                    override=True,
                ),
            ),
        )

        api_origin = cloudfront_origins.HttpOrigin(
            f"{api.api_id}.execute-api.{self.region}.{self.url_suffix}",
            protocol_policy=cloudfront.OriginProtocolPolicy.HTTPS_ONLY,
            origin_path="",
        )
        api_behavior = cloudfront.BehaviorOptions(
            origin=api_origin,
            viewer_protocol_policy=cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
            allowed_methods=cloudfront.AllowedMethods.ALLOW_ALL,
            cached_methods=cloudfront.CachedMethods.CACHE_GET_HEAD,
            cache_policy=cloudfront.CachePolicy.CACHING_DISABLED,
            origin_request_policy=cloudfront.OriginRequestPolicy.ALL_VIEWER_EXCEPT_HOST_HEADER,
            compress=True,
            response_headers_policy=security_headers,
        )

        distribution = cloudfront.Distribution(
            self,
            "FrontendDistribution",
            default_root_object="index.html",
            default_behavior=cloudfront.BehaviorOptions(
                origin=cloudfront_origins.S3BucketOrigin.with_origin_access_control(site_bucket),
                viewer_protocol_policy=cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
                allowed_methods=cloudfront.AllowedMethods.ALLOW_GET_HEAD_OPTIONS,
                cached_methods=cloudfront.CachedMethods.CACHE_GET_HEAD_OPTIONS,
                compress=True,
                response_headers_policy=security_headers,
            ),
            additional_behaviors={
                "/v1/*": api_behavior,
                "/health": api_behavior,
            },
            http_version=cloudfront.HttpVersion.HTTP2_AND_3,
        )

        s3_deployment.BucketDeployment(
            self,
            "DeployFrontend",
            sources=[s3_deployment.Source.asset(str(site_directory))],
            destination_bucket=site_bucket,
            distribution=distribution,
            distribution_paths=["/*"],
            prune=True,
        )

        error_alarm = cloudwatch.Alarm(
            self,
            "BackendErrorsAlarm",
            alarm_name="claim-matcher-backend-errors",
            alarm_description="Backend Lambda reported at least one error in five minutes.",
            metric=backend.metric_errors(period=Duration.minutes(5), statistic="Sum"),
            threshold=1,
            evaluation_periods=1,
            datapoints_to_alarm=1,
            treat_missing_data=cloudwatch.TreatMissingData.NOT_BREACHING,
        )
        error_alarm.add_alarm_action(cloudwatch_actions.SnsAction(notifications))

        cdk.CfnOutput(
            self,
            "WebsiteUrl",
            value=f"https://{distribution.distribution_domain_name}",
        )
        cdk.CfnOutput(
            self,
            "ApiThrottle",
            value="25 requests/second; burst 50 (shared by all callers)",
        )

        cdk.Tags.of(self).add("Project", "claim-matcher")
