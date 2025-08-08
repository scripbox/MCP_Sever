# app/tools/risk_return_scatter.py
import pytest
from httpx import AsyncClient
from app.core.api_client import get_api_client
from app.llm.llm_client import LLMClient
import structlog
from typing import List, Dict

log = structlog.get_logger()

class RiskReturnScatterTool:
    name = "risk_return_scatter"
    description = "Generate risk-return scatter plot data for mutual funds using Scripbox API data."

    def __init__(self):
        self.llm = LLMClient()

    async def run(self, input: dict) -> dict:
        asset_class = input.get("asset_class")
        time_period = input.get("time_period", "3year")
        limit = min(int(input.get("limit", 50)), 200)
        min_aum = input.get("min_aum", 0)

        allowed_periods = ["1year", "3year", "5year", "since_launch"]
        if time_period not in allowed_periods:
            return {"error": f"Invalid time_period. Choose from: {allowed_periods}"}

        try:
            api_client = await get_api_client()
            
            # Build filters for API request
            filters = []
            if asset_class:
                filters.append({
                    "type": "attribute", 
                    "name": "asset_class", 
                    "operator": "eq", 
                    "values": [asset_class], 
                    "inverse": False
                })
            
            log.info("Generating risk-return scatter data", asset_class=asset_class, time_period=time_period)
            
            # Get fund data for analysis
            result = await api_client.search_funds(
                query="",  # Get all funds
                filters=filters,
                items_per_page=limit
            )
            
            funds = result.get('data', {}).get('items', [])
            
            if not funds:
                return {"error": "No funds found for risk-return analysis."}
            
            # Process risk-return data
            scatter_data = await self._generate_risk_return_data(funds, time_period, min_aum)
            
            if not scatter_data["plot_points"]:
                return {"error": f"No valid risk-return data available for the selected criteria."}
            
            # Generate LLM summary
            sample_points = scatter_data["plot_points"][:5]
            
            summary = await self.llm.summarize(
                user_prompt=f"Risk-return analysis for {len(scatter_data['plot_points'])} funds over {time_period}",
                sql=f"API Risk-Return Analysis: {time_period} period",
                sample_rows=sample_points,
                row_count=len(scatter_data["plot_points"])
            )

            return {
                "plot_data": scatter_data["plot_points"],
                "statistics": scatter_data["statistics"],
                "time_period": time_period,
                "asset_class": asset_class,
                "summary": summary,
                "count": len(scatter_data["plot_points"])
            }

        except Exception as e:
            log.error("Risk-return analysis failed", error=str(e))
            return {"error": "Risk-return analysis failed. Please verify inputs or try again."}

    async def _generate_risk_return_data(self, funds: List[Dict], time_period: str, min_aum: float) -> Dict:
        """Generate risk-return scatter plot data"""
        
        return_field = f"return_{time_period}"
        plot_points = []
        
        # Risk mapping (qualitative to quantitative)
        risk_mapping = {
            "Low": 1,
            "Medium": 2,
            "High": 3,
            "Very High": 4,
            "Moderate": 2,  # Alternative mapping
            "Conservative": 1,
            "Aggressive": 4
        }
        
        valid_returns = []
        valid_risks = []
        
        for fund in funds:
            fund_return = fund.get(return_field)
            risk_level = fund.get("risk_level", "")
            aum = fund.get("aum", 0)
            expense_ratio = fund.get("expense_ratio", 0)
            
            # Apply AUM filter
            if min_aum > 0 and aum < min_aum:
                continue
            
            # Only include funds with valid return and risk data
            if fund_return is not None and risk_level and risk_level in risk_mapping:
                risk_score = risk_mapping[risk_level]
                
                # Enhanced risk score using expense ratio as proxy for additional risk metrics
                # Higher expense ratio can indicate higher management risk
                adjusted_risk_score = risk_score
                if expense_ratio > 0:
                    expense_adjustment = min(expense_ratio * 50, 1.0)  # Cap adjustment at 1.0
                    adjusted_risk_score += expense_adjustment
                
                point_data = {
                    "fund_id": fund.get("fund_id", ""),
                    "name": fund.get("name", ""),
                    "amc_name": fund.get("amc_name", ""),
                    "asset_class": fund.get("asset_class", ""),
                    "risk_score": round(adjusted_risk_score, 2),
                    "risk_level": risk_level,
                    "return_value": round(fund_return * 100, 2),  # Convert to percentage
                    "aum": aum,
                    "expense_ratio": expense_ratio,
                    "fund_rating": fund.get("fund_recommendation_rating", 0),
                    "nav": fund.get("nav", 0)
                }
                
                plot_points.append(point_data)
                valid_returns.append(fund_return)
                valid_risks.append(adjusted_risk_score)
        
        # Calculate statistics
        statistics = {}
        if valid_returns and valid_risks:
            statistics = {
                "total_funds": len(plot_points),
                "avg_return": round(sum(valid_returns) / len(valid_returns) * 100, 2),
                "max_return": round(max(valid_returns) * 100, 2),
                "min_return": round(min(valid_returns) * 100, 2),
                "avg_risk_score": round(sum(valid_risks) / len(valid_risks), 2),
                "max_risk_score": round(max(valid_risks), 2),
                "min_risk_score": round(min(valid_risks), 2)
            }
            
            # Calculate risk-return efficiency (return per unit of risk)
            efficiencies = []
            for i in range(len(valid_returns)):
                if valid_risks[i] > 0:
                    efficiency = valid_returns[i] / valid_risks[i]
                    efficiencies.append(efficiency)
            
            if efficiencies:
                statistics["avg_efficiency"] = round(sum(efficiencies) / len(efficiencies) * 100, 2)
                statistics["best_efficiency"] = round(max(efficiencies) * 100, 2)
                
                # Find most efficient fund
                best_efficiency_idx = efficiencies.index(max(efficiencies))
                statistics["most_efficient_fund"] = plot_points[best_efficiency_idx]["name"]
        
        # Sort by return descending for better presentation
        plot_points.sort(key=lambda x: x["return_value"], reverse=True)
        
        # Add quadrant analysis
        if statistics:
            avg_return = statistics["avg_return"]
            avg_risk = statistics["avg_risk_score"]
            
            for point in plot_points:
                # Categorize into quadrants
                if point["return_value"] >= avg_return and point["risk_score"] <= avg_risk:
                    point["quadrant"] = "High Return, Low Risk"  # Ideal
                elif point["return_value"] >= avg_return and point["risk_score"] > avg_risk:
                    point["quadrant"] = "High Return, High Risk"
                elif point["return_value"] < avg_return and point["risk_score"] <= avg_risk:
                    point["quadrant"] = "Low Return, Low Risk"
                else:
                    point["quadrant"] = "Low Return, High Risk"  # Avoid
        
        return {
            "plot_points": plot_points,
            "statistics": statistics
        }
