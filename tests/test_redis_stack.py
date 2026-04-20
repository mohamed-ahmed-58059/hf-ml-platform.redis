import aws_cdk as cdk
from aws_cdk.assertions import Template
import unittest

from src.redis_stack import RedisStack


class TestRedisStack(unittest.TestCase):
    def setUp(self):
        app = cdk.App()
        stack = RedisStack(
            app,
            "TestRedisStack",
            env=cdk.Environment(region="us-east-1"),
        )
        self.template = Template.from_stack(stack)

    def test_redis_access_sg_exists(self):
        self.template.has_resource_properties(
            "AWS::EC2::SecurityGroup",
            {"GroupName": "hf-ml-platform-redis-access"},
        )

    def test_redis_sg_exists(self):
        self.template.has_resource_properties(
            "AWS::EC2::SecurityGroup",
            {"GroupName": "hf-ml-platform-redis"},
        )

    def test_redis_sg_allows_6379_from_access_sg(self):
        self.template.has_resource_properties(
            "AWS::EC2::SecurityGroupIngress",
            {"IpProtocol": "tcp", "FromPort": 6379, "ToPort": 6379},
        )

    def test_subnet_group_exists(self):
        self.template.has_resource_properties(
            "AWS::ElastiCache::SubnetGroup",
            {"CacheSubnetGroupName": "hf-ml-platform-redis"},
        )

    def test_redis_cluster_exists(self):
        self.template.has_resource_properties(
            "AWS::ElastiCache::CacheCluster",
            {
                "Engine": "redis",
                "CacheNodeType": "cache.t4g.micro",
                "NumCacheNodes": 1,
                "ClusterName": "hf-ml-platform-redis",
            },
        )

    def test_ssm_host_parameter(self):
        self.template.has_resource_properties(
            "AWS::SSM::Parameter",
            {"Name": "/hf-ml-platform/redis/host", "Type": "String"},
        )

    def test_ssm_port_parameter(self):
        self.template.has_resource_properties(
            "AWS::SSM::Parameter",
            {"Name": "/hf-ml-platform/redis/port", "Type": "String"},
        )

    def test_ssm_access_sg_parameter(self):
        self.template.has_resource_properties(
            "AWS::SSM::Parameter",
            {"Name": "/hf-ml-platform/redis/access-sg-id", "Type": "String"},
        )

    def test_lambda_exists(self):
        self.template.has_resource_properties(
            "AWS::Lambda::Function",
            {
                "FunctionName": "hf-ml-platform-test-redis",
                "Runtime": "python3.12",
                "Handler": "test_redis.handler",
            },
        )
