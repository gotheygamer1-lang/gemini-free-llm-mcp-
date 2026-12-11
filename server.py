
import os
from fastmcp import FastMCP
from fastmcp.server.auth import StaticTokenVerifier
from google import genai

api_key = os.environ.get("GEMINI_API_KEY")
auth_token = os.environ.get("MCP_AUTH_TOKEN")

if not api_key:
    raise RuntimeError("GEMINI_API_KEY is missing")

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

mcp = FastMCP("Gemini MCP Server", auth=auth)
client = genai.Client(api_key=api_key)

@mcp.tool()
def ask_gemini(prompt: str) -> str:
    """Ask Gemini AI a question."""
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )
    return response.text or "No response from Gemini."

@mcp.tool()
def gemini_status() -> str:
    """Check Gemini API configuration."""
    return "Gemini API is configured."

if __name__ == "__main__":
    mcp.run(
        transport="http",
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "10000"))
    )
import os
from fastmcp import FastMCP
from fastmcp.server.auth import StaticTokenVerifier
from google import genai

api_key = os.environ.get("GEMINI_API_KEY")
auth_token = os.environ.get("MCP_AUTH_TOKEN")

if not api_key:
    raise RuntimeError("GEMINI_API_KEY is missing")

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

mcp = FastMCP("Gemini MCP Server", auth=auth)
client = genai.Client(api_key=api_key)

@mcp.tool()
def ask_gemini(prompt: str) -> str:
    """Ask Gemini AI a question."""
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )
    return response.text or "No response from Gemini."

@mcp.tool()
def gemini_status() -> str:
    """Check Gemini API configuration."""
    return "Gemini API is configured."

if __name__ == "__main__":
    mcp.run(
        transport="http",
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "10000"))
)
