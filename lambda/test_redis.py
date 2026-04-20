import os
import redis


def handler(event, context):
    r = redis.Redis(
        host=os.environ["REDIS_HOST"],
        port=int(os.environ["REDIS_PORT"]),
        decode_responses=True,
    )

    command = event.get("command", "PING").upper()
    args = event.get("args", [])

    result = r.execute_command(command, *args)
    return {"status": "ok", "result": result}
