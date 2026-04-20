import aws_cdk as cdk
import aws_cdk.aws_ec2 as ec2
import aws_cdk.aws_elasticache as elasticache
import aws_cdk.aws_iam as iam
import aws_cdk.aws_lambda as lambda_
import aws_cdk.aws_ssm as ssm
from constructs import Construct


class RedisStack(cdk.Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs):
        super().__init__(scope, construct_id, **kwargs)

        branch = self.node.try_get_context("branch") or "unknown"

        vpc = ec2.Vpc.from_vpc_attributes(
            self,
            "ImportedVpc",
            vpc_id=cdk.Fn.import_value("HfMlPlatformVpcId"),
            availability_zones=["us-east-1a", "us-east-1b"],
        )

        # Label SG — attached to any service that needs Redis access.
        # No inbound rules. Outbound allow-all by CDK default.
        self.sg_redis_access = ec2.SecurityGroup(
            self,
            "RedisAccessSg",
            vpc=vpc,
            security_group_name="hf-ml-platform-redis-access",
            description="Attach to any service that needs access to Redis",
        )

        # Attached to the ElastiCache cluster.
        # Allows port 6379 inbound from anything carrying sg-redis-access.
        sg_redis = ec2.SecurityGroup(
            self,
            "RedisSg",
            vpc=vpc,
            security_group_name="hf-ml-platform-redis",
            description="Redis - allows inbound 6379 from redis-access group",
        )

        sg_redis.add_ingress_rule(
            peer=self.sg_redis_access,
            connection=ec2.Port.tcp(6379),
            description="Allow Redis from redis-access group",
        )

        subnet_id_1 = cdk.Fn.import_value("HfMlPlatformPrivateSubnetId1")
        subnet_id_2 = cdk.Fn.import_value("HfMlPlatformPrivateSubnetId2")

        subnet_group = elasticache.CfnSubnetGroup(
            self,
            "RedisSubnetGroup",
            description="Private subnets for hf-ml-platform Redis",
            subnet_ids=[subnet_id_1, subnet_id_2],
            cache_subnet_group_name="hf-ml-platform-redis",
        )

        self.cluster = elasticache.CfnCacheCluster(
            self,
            "RedisCluster",
            cluster_name="hf-ml-platform-redis",
            engine="redis",
            cache_node_type="cache.t4g.micro",
            num_cache_nodes=1,
            cache_subnet_group_name=subnet_group.ref,
            vpc_security_group_ids=[sg_redis.security_group_id],
        )

        ssm.StringParameter(
            self,
            "RedisHost",
            parameter_name="/hf-ml-platform/redis/host",
            string_value=self.cluster.attr_redis_endpoint_address,
        )

        ssm.StringParameter(
            self,
            "RedisPort",
            parameter_name="/hf-ml-platform/redis/port",
            string_value=self.cluster.attr_redis_endpoint_port,
        )

        ssm.StringParameter(
            self,
            "RedisAccessSgId",
            parameter_name="/hf-ml-platform/redis/access-sg-id",
            string_value=self.sg_redis_access.security_group_id,
        )

        lambda_role = iam.Role(
            self,
            "TestRedisLambdaRole",
            role_name="hf-ml-platform-test-redis-lambda",
            assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "service-role/AWSLambdaVPCAccessExecutionRole"
                ),
            ],
        )

        subnet_1 = ec2.Subnet.from_subnet_id(self, "PrivateSubnet1", subnet_id_1)
        subnet_2 = ec2.Subnet.from_subnet_id(self, "PrivateSubnet2", subnet_id_2)

        lambda_.Function(
            self,
            "TestRedisLambda",
            function_name="hf-ml-platform-test-redis",
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler="test_redis.handler",
            code=lambda_.Code.from_asset("lambda/"),
            role=lambda_role,
            vpc=vpc,
            vpc_subnets=ec2.SubnetSelection(subnets=[subnet_1, subnet_2]),
            security_groups=[self.sg_redis_access],
            environment={
                "REDIS_HOST": self.cluster.attr_redis_endpoint_address,
                "REDIS_PORT": self.cluster.attr_redis_endpoint_port,
            },
            timeout=cdk.Duration.seconds(30),
        )

        cdk.Tags.of(self).add("Project", "hf-ml-platform")
        cdk.Tags.of(self).add("ManagedBy", "cdk")
        cdk.Tags.of(self).add("Branch", branch)
