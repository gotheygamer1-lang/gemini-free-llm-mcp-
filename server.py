import os
from fastmcp import FastMCP
from google import genai

mcp = FastMCP("Gemini MCP Server")

client = genai.Client(
    api_key=os.environ.get("GEMINI_API_KEY")
)

@mcp.tool()
def ask_gemini(prompt: str) -> str:
    """Ask Gemini AI a question."""
    if not os.environ.get("GEMINI_API_KEY"):
        return "Error: GEMINI_API_KEY is missing."

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )
    return response.text or "No response from Gemini."

@mcp.tool()
def gemini_status() -> str:
    """Check whether the Gemini API key is configured."""
    return "Gemini API key is configured." if os.environ.get("GEMINI_API_KEY") else "Gemini API key is missing."

if __name__ == "__main__":
    mcp.run(
        transport="http",
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "10000"))
    )
