import pytest
from httpx import AsyncClient
from app.core.api_client import get_api_client
from app.llm.llm_client import LLMClient
import structlog
import re

log = structlog.get_logger()

class PostgresQueryTool:
    name = "postgres_query"
    description = "Execute intelligent fund queries using natural language and return summarized insights from Scripbox API."

    def __init__(self):
        self.llm_client = LLMClient()

    async def run(self, input: dict) -> dict:
        user_query = input.get("query", "")
        limit = min(int(input.get("limit", 100)), 1000)

        if not user_query or not user_query.strip():
            return {"error": "Please provide a query or search term."}

        try:
            api_client = await get_api_client()
            
            # Use LLM to understand the query and convert to API parameters
            query_analysis = await self._analyze_query(user_query)
            
            log.info("Executing API query", user_query=user_query, analysis=query_analysis)

            # Execute search based on analysis
            if query_analysis["search_type"] == "general_search":
                result = await api_client.search_funds(
                    query=query_analysis["search_term"],
                    items_per_page=limit
                )
            elif query_analysis["search_type"] == "filtered_search":
                result = await api_client.search_funds(
                    query=query_analysis["search_term"],
                    filters=query_analysis["filters"],
                    items_per_page=limit
                )
            else:
                # Fallback to general search
                result = await api_client.search_funds(
                    query=user_query,
                    items_per_page=limit
                )

            # Extract and transform data
            api_data = result.get('data', {})
            funds = api_data.get('items', [])

            if not funds:
                return {"response": f"No funds found for query: '{user_query}'. Try different search terms or criteria."}

            # Transform to consistent format
            transformed_funds = []
            for fund in funds:
                transformed_fund = {
                    "fund_id": fund.get("fund_id", ""),
                    "name": fund.get("name", ""),
                    "amc_name": fund.get("amc_name", ""),
                    "asset_class": fund.get("asset_class", ""),
                    "sub_asset_class": fund.get("sub_asset_class", ""),
                    "aum": fund.get("aum", 0),
                    "nav": fund.get("nav", 0),
                    "return_1year": fund.get("return_1year", 0),
                    "return_3year": fund.get("return_3year", 0),
                    "return_5year": fund.get("return_5year", 0),
                    "fund_recommendation_rating": fund.get("fund_recommendation_rating", 0),
                    "expense_ratio": fund.get("expense_ratio", 0),
                    "risk_level": fund.get("risk_level", ""),
                    "min_initial_investment": fund.get("min_initial_investment_amount", 0),
                    "is_sip_allowed": fund.get("is_sip_allowed", False)
                }
                transformed_funds.append(transformed_fund)

            row_count = len(transformed_funds)
            sample_rows = transformed_funds[:5]  # First 5 for LLM summary

            # Generate natural language summary
            summary = await self.llm_client.summarize(
                user_prompt=user_query,
                sql=f"API Query: {query_analysis}",
                sample_rows=sample_rows,
                row_count=row_count
            )

            return {"response": summary}

        except Exception as e:
            log.error("API query execution failed", error=str(e))
            return {"error": "Query execution failed. Please check your search terms or try again later."}

    async def _analyze_query(self, user_query: str) -> dict:
        """
        Analyze user query to determine search strategy and extract parameters
        """
        query_lower = user_query.lower()
        
        # Initialize analysis result
        analysis = {
            "search_type": "general_search",
            "search_term": "",
            "filters": []
        }
        
        # Extract fund names or AMC names (common patterns)
        fund_keywords = ["fund", "scheme", "nippon", "icici", "sbi", "hdfc", "axis", "mirae", "kotak", "aditya birla"]
        amc_keywords = ["amc", "asset management", "mutual fund"]
        
        # Look for specific fund/AMC mentions
        for keyword in fund_keywords:
            if keyword in query_lower:
                analysis["search_term"] = user_query
                break
        
        # Detect filter requirements
        if any(word in query_lower for word in ["equity", "debt", "hybrid"]):
            analysis["search_type"] = "filtered_search"
            if "equity" in query_lower:
                analysis["filters"].append({
                    "type": "attribute", "name": "asset_class", 
                    "operator": "eq", "values": ["Equity"], "inverse": False
                })
            elif "debt" in query_lower:
                analysis["filters"].append({
                    "type": "attribute", "name": "asset_class", 
                    "operator": "eq", "values": ["Debt"], "inverse": False
                })
            elif "hybrid" in query_lower:
                analysis["filters"].append({
                    "type": "attribute", "name": "asset_class", 
                    "operator": "eq", "values": ["Hybrid"], "inverse": False
                })
        
        if any(word in query_lower for word in ["large cap", "mid cap", "small cap"]):
            analysis["search_type"] = "filtered_search"
            if "large cap" in query_lower:
                analysis["filters"].append({
                    "type": "attribute", "name": "sub_asset_class", 
                    "operator": "eq", "values": ["Large Cap"], "inverse": False
                })
            elif "mid cap" in query_lower:
                analysis["filters"].append({
                    "type": "attribute", "name": "sub_asset_class", 
                    "operator": "eq", "values": ["Mid Cap"], "inverse": False
                })
            elif "small cap" in query_lower:
                analysis["filters"].append({
                    "type": "attribute", "name": "sub_asset_class", 
                    "operator": "eq", "values": ["Small Cap"], "inverse": False
                })
        
        if any(word in query_lower for word in ["high risk", "medium risk", "low risk"]):
            analysis["search_type"] = "filtered_search"
            if "high risk" in query_lower:
                analysis["filters"].append({
                    "type": "attribute", "name": "risk_level", 
                    "operator": "eq", "values": ["High"], "inverse": False
                })
            elif "medium risk" in query_lower:
                analysis["filters"].append({
                    "type": "attribute", "name": "risk_level", 
                    "operator": "eq", "values": ["Medium"], "inverse": False
                })
            elif "low risk" in query_lower:
                analysis["filters"].append({
                    "type": "attribute", "name": "risk_level", 
                    "operator": "eq", "values": ["Low"], "inverse": False
                })
        
        # If no specific search term was set but we have filters, use original query
        if not analysis["search_term"] and analysis["filters"]:
            analysis["search_term"] = user_query
        elif not analysis["search_term"]:
            analysis["search_term"] = user_query
        
        return analysis
