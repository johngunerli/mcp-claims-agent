import requests

MCP_URL = "http://127.0.0.1:8000/mcp"
HEADERS = {
    "Content-Type": "application/json",
    "Accept": "application/json, text/event-stream",
}

# List tools
list_payload = {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}
resp = requests.post(MCP_URL, headers=HEADERS, json=list_payload)
print("Available tools:", resp.text)

# Call hello tool
call_payload = {
    "jsonrpc": "2.0",
    "id": 2,
    "method": "tools/call",
    "params": {"name": "hello", "arguments": {"name": "John"}},
}
resp = requests.post(MCP_URL, headers=HEADERS, json=call_payload)
print("Tool response:", resp.text)
