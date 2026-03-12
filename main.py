import json
import re
import asyncio
from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse
from deployer import deploy

app = FastAPI()

HELP_TEXT = """I can deploy microservices on this server!

**Usage:**
- `deploy xolabot`
- `deploy router`
- `deploy xolabot PR 123 branch feature-xyz`

I will:
1. Pull `master`  OR  fetch PR branch
2. Read `.nvmrc` and set Node version via nvm
3. Run `npm ci`
4. Run `npm run build` (for xolabot, router)
5. Run `pm2 restart <app>`
"""


def extract_deploy_intent(message: str):
    """
    Extract (app_name, pr_number, branch) from messages like:
      'deploy xolabot'
      'deploy xolabot PR 123 branch feature-fix'
    """
    match = re.search(
        r"\b(?:deploy|restart|redeploy)\s+([\w\-]+)"
        r"(?:\s+(?:PR|pull.request)\s+(\d+)\s+branch\s+([\w\-/]+))?",
        message,
        re.IGNORECASE,
    )
    if not match:
        return None, None, None
    return match.group(1), match.group(2), match.group(3)


def sse_message(content: str) -> str:
    payload = {"choices": [{"delta": {"content": content + "\n"}, "finish_reason": None}]}
    return f"data: {json.dumps(payload)}\n\n"


def sse_done() -> str:
    payload = {"choices": [{"delta": {}, "finish_reason": "stop"}]}
    return f"data: {json.dumps(payload)}\n\ndata: [DONE]\n\n"


async def stream_deploy(app_name: str, pr_number: str, branch: str):
    for line in deploy(app_name, pr_number, branch):
        yield sse_message(line)
        await asyncio.sleep(0)
    yield sse_done()


async def stream_text(text: str):
    yield sse_message(text)
    yield sse_done()


@app.post("/")
async def copilot_handler(request: Request):
    body = await request.json()

    messages = body.get("messages", [])
    user_message = ""
    for msg in reversed(messages):
        if msg.get("role") == "user":
            user_message = msg.get("content", "")
            break

    app_name, pr_number, branch = extract_deploy_intent(user_message)

    if not app_name:
        return StreamingResponse(stream_text(HELP_TEXT), media_type="text/event-stream")

    return StreamingResponse(
        stream_deploy(app_name, pr_number, branch),
        media_type="text/event-stream",
    )


@app.get("/health")
def health():
    return {"status": "ok"}
