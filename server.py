
import os
import json
import urllib.request
import urllib.error

from fastmcp import FastMCP
from fastmcp.server.auth import StaticTokenVerifier
from google import genai

api_key = os.environ.get("GEMINI_API_KEY")
groq_key = os.environ.get("GROQ_API_KEY")
auth_token = os.environ.get("MCP_AUTH_TOKEN")

if not auth_token:
    raise RuntimeError("MCP_AUTH_TOKEN is missing")

auth = StaticTokenVerifier(
    tokens={
        auth_token: {
            "sub": "admin",
            "client_id": "mcp-client"
        }
    }
)

mcp = FastMCP("Free AI MCP Server", auth=auth)

gemini_client = genai.Client(api_key=api_key) if api_key else None


def ask_groq(prompt: str) -> str:
    if not groq_key:
        raise RuntimeError("GROQ_API_KEY is missing")

    url = "https://api.groq.com/openai/v1/chat/completions"

    payload = {
        "model": "openai/gpt-oss-20b",
        "messages": [
            {"role": "user", "content": prompt}
        ]
    }

    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {groq_key}",
            "Content-Type": "application/json"
        },
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=60) as response:
        result = json.loads(response.read().decode("utf-8"))

    return result["choices"][0]["message"]["content"]


@mcp.tool()
def ask_gemini(prompt: str) -> str:
    """Ask AI. Automatically try Groq if Gemini fails."""

    errors = []

    if gemini_client:
        try:
            response = gemini_client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt
            )
            if response.text:
                return "Provider: Gemini\n\n" + response.text
            errors.append("Gemini returned an empty response.")
        except Exception as e:
            errors.append("Gemini failed: " + str(e))

    if groq_key:
        try:
            answer = ask_groq(prompt)
            return "Provider: Groq (fallback)\n\n" + answer
        except Exception as e:
            errors.append("Groq failed: " + str(e))
    else:
        errors.append("Groq API key is missing.")

    return "All AI providers failed:\n" + "\n".join(errors)


@mcp.tool()
def gemini_status() -> str:
    """Check which AI providers are configured."""

    return (
        "Gemini: " + ("Configured" if api_key else "Missing") + "\n" +
        "Groq: " + ("Configured" if groq_key else "Missing")
    )


if __name__ == "__main__":
    mcp.run(
        transport="http",
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "10000"))
    )
