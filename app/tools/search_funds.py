# app/tools/search_funds.py
import pytest
from httpx import AsyncClient
from app.core.api_client import get_api_client
from app.llm.llm_client import LLMClient
import structlog

log = structlog.get_logger()

class SearchFundsTool:
    name = "search_funds"
    description = "Search mutual funds based on fund name, AMC, AUM, risk level, fees, and eligibility filters using Scripbox API."

    def __init__(self):
        self.llm = LLMClient()

    async def run(self, input: dict) -> dict:
        fund_name = input.get("fund_name")
        amc_name = input.get("amc_name") 
        asset_class = input.get("asset_class")
        min_aum = input.get("min_aum")
        risk_level = input.get("risk_level")
        active_only = input.get("active_only", True)  # Default to active funds
        limit = min(int(input.get("limit", 50)), 100)

        try:
            api_client = await get_api_client()
            
            # Build API filters
            filters = []
            query = ""
            
            # Set search query (fund name takes priority)
            if fund_name:
                query = fund_name
            elif amc_name:
                query = amc_name
            
            # Add specific filters
            if amc_name and not fund_name:  # Only filter by AMC if not searching by name
                filters.append({
                    "type": "attribute", 
                    "name": "amc_name", 
                    "operator": "eq", 
                    "values": [amc_name], 
                    "inverse": False
                })
            
            if asset_class:
                filters.append({
                    "type": "attribute", 
                    "name": "asset_class", 
                    "operator": "eq", 
                    "values": [asset_class], 
                    "inverse": False
                })
                
            if risk_level:
                filters.append({
                    "type": "attribute", 
                    "name": "risk_level", 
                    "operator": "eq", 
                    "values": [risk_level], 
                    "inverse": False
                })

            # Call Scripbox API
            log.info("Searching funds via API", query=query, filters=filters)
            
            result = await api_client.search_funds(
                query=query,
                filters=filters,
                items_per_page=limit
            )
            
            # Extract fund data from API response
            api_data = result.get('data', {})
            funds = api_data.get('items', [])
            
            if not funds:
                return {
                    "results": [],
                    "summary": "No funds found matching the search criteria.",
                    "count": 0
                }
            
            # Filter by min_aum if specified (post-API filtering)
            if min_aum:
                funds = [fund for fund in funds if fund.get('aum', 0) >= min_aum]
            
            # Transform API data to match expected format
            transformed_funds = []
            for fund in funds:
                transformed_fund = {
                    "name": fund.get("name", ""),
                    "amc_name": fund.get("amc_name", ""),
                    "asset_class": fund.get("asset_class", ""),
                    "aum": fund.get("aum", 0),
                    "risk_level": fund.get("risk_level", ""),
                    "fund_recommendation_rating": fund.get("fund_recommendation_rating", 0),
                    "min_initial_investment": fund.get("min_initial_investment_amount", 0),
                    "is_sip_allowed": fund.get("is_sip_allowed", False),
                    "fund_expense_ratio": fund.get("expense_ratio", 0),
                    "return_1year": fund.get("return_1year", 0),
                    "return_3year": fund.get("return_3year", 0),
                    "return_5year": fund.get("return_5year", 0)
                }
                transformed_funds.append(transformed_fund)
            
            # Sort by AUM descending (matching original behavior)
            transformed_funds.sort(key=lambda x: x.get('aum', 0), reverse=True)
            
            # Take only the requested number of results
            sample_funds = transformed_funds[:5]  # First 5 for LLM summary
            row_count = len(transformed_funds)

            # Generate summary using LLM
            summary = await self.llm.summarize(
                user_prompt="Search funds using eligibility, risk, AUM, and fee filters",
                sql=f"API search: query='{query}', filters={filters}",
                sample_rows=sample_funds,
                row_count=row_count
            )

            return {
                "results": sample_funds,
                "summary": summary,
                "count": row_count
            }

        except Exception as e:
            log.error("Fund search failed", error=str(e))
            return {"error": "Fund search failed. Please verify parameters or try again."}
