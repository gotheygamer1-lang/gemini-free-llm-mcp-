
import os
import time
import random

from fastmcp import FastMCP
from fastmcp.server.auth import StaticTokenVerifier
from google import genai
from groq import Groq

# CONFIGURATION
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

groq_client = (
    Groq(api_key=GROQ_KEY, max_retries=1, timeout=60)
    if GROQ_KEY else None
)


# GEMINI WITH RETRIES
def ask_gemini_provider(prompt: str) -> str:
    if not gemini_client:
        raise RuntimeError("Gemini API key missing")

    last_error = None

    for attempt in range(3):
        try:
            response = gemini_client.models.generate_content(
                model=GEMINI_MODEL,
                contents=prompt
            )

            if response.text:
                return response.text

            raise RuntimeError("Gemini returned empty response")

        except Exception as error:
            last_error = error

            if attempt < 2:
                time.sleep((2 ** attempt) + random.uniform(0, 0.5))

    raise RuntimeError(str(last_error))


# GROQ OFFICIAL SDK
def ask_groq_provider(prompt: str) -> str:
    if not groq_client:
        raise RuntimeError("Groq API key missing")

    response = groq_client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {"role": "user", "content": prompt}
        ],
        temperature=0.7,
        max_completion_tokens=2048
    )

    answer = response.choices[0].message.content

    if not answer:
        raise RuntimeError("Groq returned empty response")

    return answer


# MAIN AI TOOL
@mcp.tool()
def ask_gemini(prompt: str) -> str:
    """Ask AI using Gemini first and Groq as automatic fallback."""

    errors = []

    try:
        answer = ask_gemini_provider(prompt)
        return "Provider: Gemini\n\n" + answer

    except Exception as error:
        errors.append("Gemini failed: " + str(error))

    try:
        answer = ask_groq_provider(prompt)
        return "Provider: Groq (Automatic Fallback)\n\n" + answer

    except Exception as error:
        errors.append("Groq failed: " + str(error))

    return "ALL PROVIDERS FAILED\n\n" + "\n\n".join(errors)


# PROVIDER STATUS
@mcp.tool()
def gemini_status() -> str:
    """Check API access for configured providers."""

    results = []

    if not gemini_client:
        results.append("Gemini: API key missing")
    else:
        try:
            gemini_client.models.get(model=GEMINI_MODEL)
            results.append("Gemini: Model access OK")
        except Exception as error:
            results.append("Gemini test failed: " + str(error)[:400])

    if not groq_client:
        results.append("Groq: API key missing")
    else:
        try:
            models = groq_client.models.list()
            available = [
                model.id for model in models.data
            ]

            if GROQ_MODEL in available:
                results.append("Groq: Model access OK")
            else:
                results.append(
                    "Groq: Connected, but configured model unavailable"
                )

        except Exception as error:
            results.append("Groq test failed: " + str(error)[:400])

    return "\n".join(results)


# START SERVER
if __name__ == "__main__":
    mcp.run(
        transport="http",
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "10000"))
    )
