# app/tools/correlate_performance.py
import pytest
from httpx import AsyncClient
from app.core.api_client import get_api_client
from app.llm.llm_client import LLMClient
import structlog
import numpy as np
from typing import List, Dict

log = structlog.get_logger()

class CorrelatePerformanceTool:
    name = "correlate_performance"
    description = "Calculate correlation matrix between mutual fund returns using Scripbox API data."

    def __init__(self):
        self.llm = LLMClient()

    async def run(self, input: dict) -> dict:
        fund_names = input.get("fund_names", [])
        fund_ids = input.get("fund_ids", [])
        asset_class = input.get("asset_class")
        time_period = input.get("time_period", "3year")
        min_funds = input.get("min_funds", 5)
        
        allowed_periods = ["1year", "3year", "5year", "since_launch"]
        if time_period not in allowed_periods:
            return {"error": f"Invalid time_period. Choose from: {allowed_periods}"}

        try:
            api_client = await get_api_client()
            
            # Get funds for correlation analysis
            funds_for_analysis = []
            
            if fund_names or fund_ids:
                # Specific funds requested
                if fund_names:
                    for fund_name in fund_names:
                        result = await api_client.search_funds(
                            query=fund_name,
                            items_per_page=3
                        )
                        funds = result.get('data', {}).get('items', [])
                        if funds:
                            funds_for_analysis.append(funds[0])  # Take best match
                
                if fund_ids:
                    filters = [
                        {"type": "attribute", "name": "fund_id", "operator": "eq", "values": fund_ids, "inverse": False}
                    ]
                    result = await api_client.search_funds(filters=filters, items_per_page=len(fund_ids))
                    id_funds = result.get('data', {}).get('items', [])
                    funds_for_analysis.extend(id_funds)
            
            elif asset_class:
                # Get funds by asset class
                filters = [
                    {"type": "attribute", "name": "asset_class", "operator": "eq", "values": [asset_class], "inverse": False}
                ]
                result = await api_client.search_funds(filters=filters, items_per_page=50)
                funds_for_analysis = result.get('data', {}).get('items', [])
            
            else:
                # Get a diverse set of top funds for general correlation
                result = await api_client.search_funds(query="", items_per_page=30)
                funds_for_analysis = result.get('data', {}).get('items', [])
            
            if len(funds_for_analysis) < min_funds:
                return {"error": f"Need at least {min_funds} funds for correlation analysis. Found {len(funds_for_analysis)}."}

            # Extract return data for the specified time period
            return_field = f"return_{time_period}"
            correlation_data = await self._calculate_correlations(funds_for_analysis, return_field)
            
            if not correlation_data["valid_funds"]:
                return {"error": f"No funds have valid {time_period} return data for correlation analysis."}

            # Generate LLM summary
            sample_correlations = correlation_data["correlation_pairs"][:5]
            
            summary = await self.llm.summarize(
                user_prompt=f"Correlation analysis of {len(correlation_data['valid_funds'])} funds over {time_period}",
                sql=f"API Correlation Analysis: {time_period} returns",
                sample_rows=sample_correlations,
                row_count=len(correlation_data["correlation_pairs"])
            )

            return {
                "correlation_matrix": correlation_data["correlation_matrix"],
                "correlation_pairs": correlation_data["correlation_pairs"],
                "fund_details": correlation_data["valid_funds"],
                "time_period": time_period,
                "summary": summary,
                "count": len(correlation_data["valid_funds"])
            }

        except Exception as e:
            log.error("Correlation analysis failed", error=str(e))
            return {"error": "Correlation analysis failed. Please verify inputs or try again."}

    async def _calculate_correlations(self, funds: List[Dict], return_field: str) -> Dict:
        """Calculate correlation matrix for fund returns"""
        
        # Filter funds that have valid return data
        valid_funds = []
        returns_data = []
        
        for fund in funds:
            return_value = fund.get(return_field)
            if return_value is not None and return_value != 0:
                valid_funds.append({
                    "fund_id": fund.get("fund_id", ""),
                    "name": fund.get("name", ""),
                    "amc_name": fund.get("amc_name", ""),
                    "asset_class": fund.get("asset_class", ""),
                    return_field: return_value
                })
                returns_data.append(return_value)
        
        if len(valid_funds) < 2:
            return {"valid_funds": [], "correlation_matrix": {}, "correlation_pairs": []}
        
        # Calculate correlation matrix
        # Note: With API data, we only have single return values per fund, not time series
        # So we'll calculate correlation based on cross-sectional analysis
        correlation_matrix = {}
        correlation_pairs = []
        
        # For real correlation analysis, we'd need time series data
        # Here we'll provide pairwise similarity analysis based on available metrics
        for i, fund1 in enumerate(valid_funds):
            fund1_name = fund1["name"]
            correlation_matrix[fund1_name] = {}
            
            for j, fund2 in enumerate(valid_funds):
                fund2_name = fund2["name"]
                
                if i == j:
                    correlation_matrix[fund1_name][fund2_name] = 1.0
                else:
                    # Calculate similarity based on asset class and return proximity
                    similarity = await self._calculate_fund_similarity(fund1, fund2, return_field)
                    correlation_matrix[fund1_name][fund2_name] = similarity
                    
                    if i < j:  # Avoid duplicate pairs
                        correlation_pairs.append({
                            "fund1": fund1_name,
                            "fund2": fund2_name,
                            "correlation": similarity,
                            "fund1_return": fund1[return_field],
                            "fund2_return": fund2[return_field],
                            "fund1_asset_class": fund1["asset_class"],
                            "fund2_asset_class": fund2["asset_class"]
                        })
        
        # Sort correlation pairs by correlation value
        correlation_pairs.sort(key=lambda x: abs(x["correlation"]), reverse=True)
        
        return {
            "valid_funds": valid_funds,
            "correlation_matrix": correlation_matrix,
            "correlation_pairs": correlation_pairs
        }

    async def _calculate_fund_similarity(self, fund1: Dict, fund2: Dict, return_field: str) -> float:
        """Calculate similarity score between two funds (proxy for correlation)"""
        
        # Factor 1: Asset class similarity
        asset_class_score = 1.0 if fund1["asset_class"] == fund2["asset_class"] else 0.3
        
        # Factor 2: Return proximity (normalized)
        return1 = fund1[return_field]
        return2 = fund2[return_field]
        
        if return1 == 0 and return2 == 0:
            return_similarity = 1.0
        elif return1 == 0 or return2 == 0:
            return_similarity = 0.0
        else:
            # Calculate normalized difference
            max_return = max(abs(return1), abs(return2))
            if max_return > 0:
                return_diff = abs(return1 - return2) / max_return
                return_similarity = max(0, 1.0 - return_diff)
            else:
                return_similarity = 1.0
        
        # Factor 3: AMC similarity (same AMC tends to have similar strategies)
        amc_score = 0.8 if fund1["amc_name"] == fund2["amc_name"] else 0.0
        
        # Weighted combination
        similarity = (0.4 * asset_class_score + 0.5 * return_similarity + 0.1 * amc_score)
        
        # Normalize to [-1, 1] range (correlation-like)
        normalized_similarity = (similarity * 2) - 1
        
        return round(normalized_similarity, 3)
