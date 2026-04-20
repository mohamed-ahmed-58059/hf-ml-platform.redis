import aws_cdk as cdk
from src.redis_stack import RedisStack

app = cdk.App()

RedisStack(
    app,
    "HfMlPlatformRedisStack",
    env=cdk.Environment(region="us-east-1"),
)

app.synth()
