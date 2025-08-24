"""
Ollama Client for LLM interactions.
"""

import asyncio
import json
from typing import Dict, List, Any, Optional, AsyncGenerator
import httpx
from pydantic import BaseModel


class OllamaMessage(BaseModel):
    """Ollama message model."""
    role: str
    content: str


class OllamaRequest(BaseModel):
    """Ollama request model."""
    model: str
    messages: List[OllamaMessage]
    stream: bool = False
    options: Optional[Dict[str, Any]] = None


class OllamaResponse(BaseModel):
    """Ollama response model."""
    message: OllamaMessage
    done: bool
    total_duration: Optional[int] = None
    load_duration: Optional[int] = None
    prompt_eval_count: Optional[int] = None
    prompt_eval_duration: Optional[int] = None
    eval_count: Optional[int] = None
    eval_duration: Optional[int] = None


class OllamaClient:
    """Client for interacting with Ollama server."""
    
    def __init__(self, base_url: str = "http://localhost:11434", model: str = "llama3.1:8b"):
        self.base_url = base_url
        self.model = model
        self.client = httpx.AsyncClient(timeout=60.0)
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.client.aclose()
    
    async def chat(self, messages: List[Dict[str, str]], stream: bool = False) -> str:
        """Send a chat request to Ollama."""
        ollama_messages = [OllamaMessage(**msg) for msg in messages]
        request = OllamaRequest(
            model=self.model,
            messages=ollama_messages,
            stream=stream
        )
        
        response = await self.client.post(
            f"{self.base_url}/api/chat",
            json=request.model_dump()
        )
        response.raise_for_status()
        
        if stream:
            # Handle streaming response
            content = ""
            async for line in response.aiter_lines():
                if line:
                    data = json.loads(line)
                    if "message" in data and "content" in data["message"]:
                        content += data["message"]["content"]
                    if data.get("done", False):
                        break
            return content
        else:
            # Handle non-streaming response
            result = response.json()
            return result["message"]["content"]
    
    async def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """Generate a response from a prompt."""
        messages = []
        
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        
        messages.append({"role": "user", "content": prompt})
        
        return await self.chat(messages)
    
    async def analyze_claim(self, claim_data: Dict[str, Any], context: str = "") -> str:
        """Analyze a claim using the LLM."""
        system_prompt = """You are an expert insurance claims analyst. Your task is to analyze insurance claims for potential fraud, assess risk levels, and provide detailed analysis.

Consider the following factors in your analysis:
1. Claim amount vs. typical claims for this type
2. Timeline and circumstances of the incident
3. Claimant history and patterns
4. Supporting documentation quality
5. Inconsistencies or red flags

Provide your analysis in structured format with:
- Risk Level: (Low/Medium/High/Critical)
- Fraud Probability: (0.0-1.0)
- Key Findings: (bullet points)
- Recommendations: (next steps)
- Supporting Evidence: (data points that support your analysis)"""

        prompt = f"""Analyze the following insurance claim:

Claim Data:
{json.dumps(claim_data, indent=2)}

Additional Context:
{context}

Please provide a comprehensive analysis following the structured format specified in the system prompt."""

        return await self.generate(prompt, system_prompt)
    
    async def list_models(self) -> List[str]:
        """List available models in Ollama."""
        response = await self.client.get(f"{self.base_url}/api/tags")
        response.raise_for_status()
        
        result = response.json()
        return [model["name"] for model in result.get("models", [])]
    
    async def pull_model(self, model_name: str) -> bool:
        """Pull a model to Ollama."""
        try:
            response = await self.client.post(
                f"{self.base_url}/api/pull",
                json={"name": model_name}
            )
            response.raise_for_status()
            return True
        except Exception:
            return False
