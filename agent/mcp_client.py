"""
MCP Client for connecting to FastMCP servers using proper JSON-RPC 2.0 protocol.
"""

import asyncio
import json
from typing import Dict, List, Any, Optional
from datetime import datetime
import httpx
from pydantic import BaseModel


class ToolUsage(BaseModel):
    """Track tool usage information."""

    tool_name: str
    timestamp: str
    arguments: Dict[str, Any]
    success: bool
    error_message: Optional[str] = None
    response_size: int = 0


class MCPClient:
    """Client for interacting with FastMCP servers using JSON-RPC 2.0 protocol."""

    def __init__(self, base_url: str, server_name: str = "Unknown"):
        self.base_url = base_url.rstrip("/")
        self.server_name = server_name
        self.mcp_url = f"{self.base_url}/mcp"
        self.headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        self.client = httpx.AsyncClient()
        self.request_id = 1
        self.tool_usage_log: List[ToolUsage] = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.client.aclose()

    def _get_next_id(self) -> int:
        """Get next request ID."""
        self.request_id += 1
        return self.request_id

    def _parse_sse_response(self, response_text: str) -> Dict[str, Any]:
        """Parse Server-Sent Events response format."""
        try:
            # FastMCP returns SSE format: "event: message\ndata: {...}"
            lines = response_text.strip().split("\n")
            for line in lines:
                if line.startswith("data: "):
                    json_data = line[6:]  # Remove "data: " prefix
                    return json.loads(json_data)
            return {}
        except Exception as e:
            print(f"Error parsing SSE response: {e}")
            return {}

    async def call_tool(
        self, tool_name: str, arguments: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Call a tool on the FastMCP server using JSON-RPC 2.0."""
        start_time = datetime.now()
        error_message = None
        result = {}

        try:
            payload = {
                "jsonrpc": "2.0",
                "id": self._get_next_id(),
                "method": "tools/call",
                "params": {"name": tool_name, "arguments": arguments},
            }

            response = await self.client.post(
                self.mcp_url, headers=self.headers, json=payload
            )
            response.raise_for_status()

            # Parse SSE response
            result = self._parse_sse_response(response.text)
            if "error" in result:
                error_message = str(result["error"])
                print(f"Error calling tool {tool_name}: {result['error']}")
                result = {}
            else:
                result = result.get("result", {})

        except Exception as e:
            error_message = str(e)
            print(f"Error calling tool {tool_name}: {e}")
            result = {}

        # Log tool usage
        usage = ToolUsage(
            tool_name=tool_name,
            timestamp=start_time.isoformat(),
            arguments=arguments,
            success=error_message is None,
            error_message=error_message,
            response_size=len(str(result)),
        )
        self.tool_usage_log.append(usage)

        return result

    async def list_tools(self) -> List[Dict[str, Any]]:
        """List available tools on the FastMCP server using JSON-RPC 2.0."""
        try:
            payload = {
                "jsonrpc": "2.0",
                "id": self._get_next_id(),
                "method": "tools/list",
                "params": {},
            }

            response = await self.client.post(
                self.mcp_url, headers=self.headers, json=payload
            )
            response.raise_for_status()

            # Parse SSE response
            result = self._parse_sse_response(response.text)
            if "error" in result:
                print(f"Error listing tools: {result['error']}")
                return []

            return result.get("result", {}).get("tools", [])

        except Exception as e:
            print(f"Error listing tools: {e}")
            return []

    def get_tool_usage_stats(self) -> Dict[str, Any]:
        """Get statistics about tool usage."""
        if not self.tool_usage_log:
            return {
                "server_name": self.server_name,
                "total_calls": 0,
                "successful_calls": 0,
                "failed_calls": 0,
                "tools_used": [],
                "usage_summary": {},
            }

        total_calls = len(self.tool_usage_log)
        successful_calls = sum(1 for usage in self.tool_usage_log if usage.success)
        failed_calls = total_calls - successful_calls

        # Count usage per tool
        tool_counts = {}
        tool_errors = {}
        for usage in self.tool_usage_log:
            tool_counts[usage.tool_name] = tool_counts.get(usage.tool_name, 0) + 1
            if not usage.success:
                if usage.tool_name not in tool_errors:
                    tool_errors[usage.tool_name] = []
                tool_errors[usage.tool_name].append(usage.error_message)

        return {
            "server_name": self.server_name,
            "total_calls": total_calls,
            "successful_calls": successful_calls,
            "failed_calls": failed_calls,
            "success_rate": (
                (successful_calls / total_calls) * 100 if total_calls > 0 else 0
            ),
            "tools_used": list(tool_counts.keys()),
            "usage_summary": tool_counts,
            "errors": tool_errors if tool_errors else None,
        }

    def get_detailed_usage_log(self) -> List[Dict[str, Any]]:
        """Get detailed log of all tool usage."""
        return [usage.model_dump() for usage in self.tool_usage_log]

    def clear_usage_log(self):
        """Clear the tool usage log."""
        self.tool_usage_log.clear()

    async def get_resources(self) -> List[Dict[str, Any]]:
        """Get available resources from the FastMCP server."""
        try:
            response = await self.client.get(f"{self.base_url}/resources")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"Error getting resources: {e}")
            return []
