import os
import httpx
from app.core.config import settings

class LLMClient:
    def __init__(self):
        self.api_key = os.getenv("OPENAI_API_KEY")
        self.model = os.getenv("OPENAI_MODEL", "gpt-4")
        self.base_url = "https://api.openai.com/v1/chat/completions"

    async def summarize(self, user_prompt: str, sql: str, sample_rows: list, row_count: int) -> str:
        system_prompt = (
            "You are an AI assistant helping summarize SQL query results from an Indian mutual fund database. "
            "Explain the output in a simple, clear, user-friendly way for financial analysis. "
            "All monetary values are in Indian Rupees (₹). When discussing AUM, returns, NAV, and investment amounts, "
            "format numbers appropriately for Indian context (e.g., use lakhs/crores for large amounts). "
            "Provide insights that would be valuable to Indian investors."
            "When recieving a financial query, always refer to the database first."
            "If the query is not related to the database, you can answer it based on your knowledge."
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"User Query: {user_prompt}"},
            {"role": "user", "content": f"Executed SQL: {sql}"},
            {"role": "user", "content": f"Rows Returned: {row_count}. Sample rows: {sample_rows}"}
        ]

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.2
        }

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(self.base_url, json=payload, headers=headers)
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]

    async def chat(self, user_prompt: str) -> str:
        system_prompt = (
            "You are a helpful AI assistant specializing in Indian mutual funds and financial markets. "
            "All monetary values are in Indian Rupees (₹). Provide advice and information relevant to "
            "Indian investors, including SEBI regulations, tax implications, and market context."
        )
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.7
        }
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(self.base_url, json=payload, headers=headers)
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]

    async def get_response(self, prompt: str) -> str:
        """General purpose method for getting LLM responses"""
        return await self.chat(prompt)