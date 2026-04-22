# hf-ml-platform.redis

![CI](https://github.com/mohamed-ahmed-58059/hf-ml-platform.redis/actions/workflows/ci.yml/badge.svg)

CDK-managed ElastiCache Redis cluster for the HuggingFace ML Inference Platform. Runs in private subnets with no public access. Used by the rate limiter for token bucket state and policy caching.

---

## Architecture

- **Engine:** Redis
- **Instance:** `cache.t4g.micro` (single node, no cluster mode)
- **Subnets:** Private subnets from `hf-ml-platform.vpc` (looked up via CloudFormation exports)
- **Auth:** None — security is enforced at the network layer via security groups

---

## Security Group Pattern

Two security groups are created:

| SG | Purpose |
|---|---|
| `hf-ml-platform-redis` | Attached to the ElastiCache cluster. Allows port 6379 inbound only from `hf-ml-platform-redis-access`. |
| `hf-ml-platform-redis-access` | Empty label SG. Attach to any service that needs Redis access (ECS tasks, Lambdas, etc.). |

This pattern means you never need to redeploy Redis infra when adding a new service — just attach `sg-redis-access` to it.

---

## Cross-Repo Contract (SSM Parameters)

Other services look up Redis connection details from SSM at runtime:

| Parameter | Value |
|---|---|
| `/hf-ml-platform/redis/host` | Redis cluster endpoint |
| `/hf-ml-platform/redis/port` | Redis port (6379) |
| `/hf-ml-platform/redis/access-sg-id` | Security group ID of `sg-redis-access` |

VPC ID and subnet IDs are read from CloudFormation exports produced by `hf-ml-platform.vpc`.

---

## Lambda: Ad-hoc Redis Runner

The `hf-ml-platform-test-redis` Lambda can execute any Redis command against the live cluster.

Invoke with a command and optional args:

```bash
aws lambda invoke \
  --function-name hf-ml-platform-test-redis \
  --payload '{"command": "PING"}' \
  --cli-binary-format raw-in-base64-out \
  --region us-east-1 \
  --profile devnull \
  /dev/stdout
```

Examples:

```bash
# Check all keys
'{"command": "KEYS", "args": ["*"]}'

# Set a key
'{"command": "SET", "args": ["mykey", "hello"]}'

# Get a key
'{"command": "GET", "args": ["mykey"]}'
```

---

## Deployment

Managed via GitHub Actions. Three workflows:

| Workflow | Trigger | What it does |
|---|---|---|
| `ci.yml` | Every push | Lint, unit tests, `cdk synth` |
| `deploy.yml` | Manual | `cdk deploy` — provisions all resources |
| `destroy.yml` | Manual | `cdk destroy` — tears down all resources |

Authentication uses GitHub OIDC — no long-lived AWS credentials stored anywhere.

The IAM role is managed separately.
