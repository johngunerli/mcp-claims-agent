# server.py
from fastmcp import FastMCP

mcp = FastMCP("Demo 🚀")


@mcp.tool
def hello(name: str) -> str:
    print(f"Hello called with name: {name}")
    return f"Hello, {name}!"


if __name__ == "__main__":
    mcp.run(transport="http", host="127.0.0.1", port=8000, stateless_http=True)
