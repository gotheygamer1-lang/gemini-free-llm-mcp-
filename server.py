
import os
import json
import urllib.request
import urllib.error

from fastmcp import FastMCP
from fastmcp.server.auth import StaticTokenVerifier
from google import genai

# ---------------- CONFIGURATION ----------------

GEMINI_KEY = os.environ.get("GEMINI_API_KEY")
GROQ_KEY = os.environ.get("GROQ_API_KEY")
AUTH_TOKEN = os.environ.get("MCP_AUTH_TOKEN")

GEMINI_MODEL = "gemini-3.5-flash-lite"
GROQ_MODEL = "openai/gpt-oss-20b"

if not AUTH_TOKEN:
    raise RuntimeError("MCP_AUTH_TOKEN is missing")

auth = StaticTokenVerifier(
    tokens={
        AUTH_TOKEN: {
            "sub": "admin",
            "client_id": "mcp-client"
        }
    }
)

mcp = FastMCP("Free AI MCP Server", auth=auth)

gemini_client = (
    genai.Client(api_key=GEMINI_KEY)
    if GEMINI_KEY else None
)

# ---------------- GEMINI ----------------

def ask_gemini_provider(prompt: str) -> str:
    if not gemini_client:
        raise RuntimeError("GEMINI_API_KEY is missing")

    response = gemini_client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt
    )

    if not response.text:
        raise RuntimeError("Gemini returned an empty response")

    return response.text


# ---------------- GROQ ----------------

def groq_request(endpoint: str, method="GET", payload=None):
    if not GROQ_KEY:
        raise RuntimeError("GROQ_API_KEY is missing")

    url = "https://api.groq.com/openai/v1/" + endpoint

    headers = {
        "Authorization": "Bearer " + GROQ_KEY,
        "Content-Type": "application/json"
    }

    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")

    request = urllib.request.Request(
        url,
        data=data,
        headers=headers,
        method=method
    )

    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.loads(response.read().decode("utf-8"))

    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Groq HTTP {error.code}: {detail[:700]}"
        )


def ask_groq_provider(prompt: str) -> str:
    result = groq_request(
        "chat/completions",
        method="POST",
        payload={
            "model": GROQ_MODEL,
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.7,
            "max_completion_tokens": 2048
        }
    )

    choices = result.get("choices", [])

    if not choices:
        raise RuntimeError("Groq returned no answer")

    answer = choices[0]["message"].get("content")

    if not answer:
        raise RuntimeError("Groq returned an empty response")

    return answer


# ---------------- MAIN AI TOOL ----------------

@mcp.tool()
def ask_gemini(prompt: str) -> str:
    """
    Ask AI using Gemini first.
    Automatically switch to Groq if Gemini fails.
    """

    errors = []

    # Try Gemini first
    try:
        answer = ask_gemini_provider(prompt)
        return "Provider: Gemini\n\n" + answer

    except Exception as error:
        errors.append("Gemini error: " + str(error))

    # Automatic fallback to Groq
    try:
        answer = ask_groq_provider(prompt)
        return (
            "Provider: Groq (Automatic Fallback)\n\n"
            + answer
        )

    except Exception as error:
        errors.append("Groq error: " + str(error))

    return (
        "ALL AI PROVIDERS FAILED\n\n"
        + "\n\n".join(errors)
    )


# ---------------- PROVIDER STATUS ----------------

@mcp.tool()
def gemini_status() -> str:
    """
    Check actual API access and model availability.
    """

    results = []

    # Test Gemini model access
    if not gemini_client:
        results.append("Gemini: API key missing")
    else:
        try:
            gemini_client.models.get(model=GEMINI_MODEL)
            results.append(
                f"Gemini: API access OK ({GEMINI_MODEL})"
            )
        except Exception as error:
            results.append(
                "Gemini: API test failed - " + str(error)[:500]
            )

    # Test Groq API key and model availability
    if not GROQ_KEY:
        results.append("Groq: API key missing")
    else:
        try:
            data = groq_request("models")
            available = [
                model.get("id")
                for model in data.get("data", [])
            ]

            if GROQ_MODEL in available:
                results.append(
                    f"Groq: API access OK ({GROQ_MODEL})"
                )
            else:
                results.append(
                    "Groq: Key accepted, but configured model "
                    "was not found in available models."
                )

        except Exception as error:
            results.append(
                "Groq: API test failed - " + str(error)[:500]
            )

    return "\n".join(results)


# ---------------- START SERVER ----------------

if __name__ == "__main__":
    mcp.run(
        transport="http",
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "10000"))
    )
