# app/tools/analyze_performance.py
import pytest
from httpx import AsyncClient
from app.core.api_client import get_api_client
from app.llm.llm_client import LLMClient
import structlog

log = structlog.get_logger()

class AnalyzePerformanceTool:
    name = "analyze_performance"
    description = "Compare performance metrics of specified mutual funds using Scripbox API data."

    def __init__(self):
        self.llm = LLMClient()

    async def run(self, input: dict) -> dict:
        fund_names = input.get("fund_names", [])
        fund_ids = input.get("fund_ids", [])
        
        if not fund_names and not fund_ids:
            return {"error": "Please provide either fund_names or fund_ids for performance analysis."}

        try:
            api_client = await get_api_client()
            
            # Search for funds if names provided
            all_funds = []
            
            if fund_names:
                for fund_name in fund_names:
                    result = await api_client.search_funds(
                        query=fund_name,
                        items_per_page=10  # Get top matches for each name
                    )
                    funds = result.get('data', {}).get('items', [])
                    if funds:
                        # Take the best match (first result)
                        all_funds.append(funds[0])
                    else:
                        log.warning("Fund not found", fund_name=fund_name)
            
            if fund_ids:
                # Get funds by specific IDs
                filters = [
                    {"type": "attribute", "name": "fund_id", "operator": "eq", "values": fund_ids, "inverse": False}
                ]
                result = await api_client.search_funds(filters=filters, items_per_page=len(fund_ids))
                id_funds = result.get('data', {}).get('items', [])
                all_funds.extend(id_funds)
            
            if not all_funds:
                return {"error": "No funds found for the provided names or IDs."}

            # Transform and analyze performance data
            performance_data = []
            for fund in all_funds:
                perf = {
                    "fund_id": fund.get("fund_id", ""),
                    "name": fund.get("name", ""),
                    "amc_name": fund.get("amc_name", ""),
                    "asset_class": fund.get("asset_class", ""),
                    "aum": fund.get("aum", 0),
                    "nav": fund.get("nav", 0),
                    "return_1year": fund.get("return_1year", 0),
                    "return_3year": fund.get("return_3year", 0),
                    "return_5year": fund.get("return_5year", 0),
                    "return_since_launch": fund.get("return_since_launch", 0),
                    "expense_ratio": fund.get("expense_ratio", 0),
                    "fund_recommendation_rating": fund.get("fund_recommendation_rating", 0),
                    "risk_level": fund.get("risk_level", ""),
                    "inception_date": fund.get("inception_date", "")
                }
                performance_data.append(perf)

            # Sort by 3-year return for better comparison
            performance_data.sort(key=lambda x: x.get('return_3year', 0), reverse=True)
            
            row_count = len(performance_data)
            sample_rows = performance_data[:5]  # First 5 for LLM analysis

            # Generate performance analysis summary
            query_description = f"Performance analysis of {len(all_funds)} funds"
            if fund_names:
                query_description += f": {', '.join(fund_names[:3])}"
                if len(fund_names) > 3:
                    query_description += f" and {len(fund_names) - 3} more"

            summary = await self.llm.summarize(
                user_prompt=query_description,
                sql=f"API Performance Analysis: {len(all_funds)} funds compared",
                sample_rows=sample_rows,
                row_count=row_count
            )

            return {
                "performance_data": performance_data,
                "summary": summary,
                "count": row_count
            }

        except Exception as e:
            log.error("Performance analysis failed", error=str(e))
            return {"error": "Performance analysis failed. Please verify fund names/IDs or try again."}
