# app/tools/nav_trend_analysis.py
import pytest
from httpx import AsyncClient
from app.core.api_client import get_api_client
from app.llm.llm_client import LLMClient
import structlog
from typing import List, Dict

log = structlog.get_logger()

class NavTrendAnalysisTool:
    name = "nav_trend_analysis"
    description = "Analyze NAV trends and performance patterns for mutual funds using Scripbox API data."

    def __init__(self):
        self.llm = LLMClient()

    async def run(self, input: dict) -> dict:
        fund_names = input.get("fund_names", [])
        fund_ids = input.get("fund_ids", [])
        asset_class = input.get("asset_class")
        time_analysis = input.get("time_analysis", "performance_comparison")  # performance_comparison, nav_analysis
        limit = min(int(input.get("limit", 20)), 100)

        try:
            api_client = await get_api_client()
            
            # Get funds for NAV trend analysis
            target_funds = []
            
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
                            target_funds.append(funds[0])
                
                if fund_ids:
                    filters = [
                        {"type": "attribute", "name": "fund_id", "operator": "eq", "values": fund_ids, "inverse": False}
                    ]
                    result = await api_client.search_funds(filters=filters, items_per_page=len(fund_ids))
                    id_funds = result.get('data', {}).get('items', [])
                    target_funds.extend(id_funds)
            
            elif asset_class:
                # Get funds by asset class
                filters = [
                    {"type": "attribute", "name": "asset_class", "operator": "eq", "values": [asset_class], "inverse": False}
                ]
                result = await api_client.search_funds(filters=filters, items_per_page=limit)
                target_funds = result.get('data', {}).get('items', [])
            
            else:
                # Get diverse funds for general analysis
                result = await api_client.search_funds(query="", items_per_page=limit)
                target_funds = result.get('data', {}).get('items', [])
            
            if not target_funds:
                return {"error": "No funds found for NAV trend analysis."}

            # Perform trend analysis
            if time_analysis == "performance_comparison":
                trend_data = await self._analyze_performance_trends(target_funds)
            elif time_analysis == "nav_analysis":
                trend_data = await self._analyze_nav_characteristics(target_funds)
            else:
                # Default to performance comparison
                trend_data = await self._analyze_performance_trends(target_funds)
            
            # Generate LLM summary
            sample_data = trend_data["analysis_results"][:5]
            
            summary = await self.llm.summarize(
                user_prompt=f"NAV trend analysis for {len(target_funds)} funds using {time_analysis}",
                sql=f"API NAV Analysis: {time_analysis}",
                sample_rows=sample_data,
                row_count=len(trend_data["analysis_results"])
            )

            return {
                "analysis_type": time_analysis,
                "trend_data": trend_data["analysis_results"],
                "summary_stats": trend_data["summary_stats"],
                "fund_count": len(target_funds),
                "summary": summary
            }

        except Exception as e:
            log.error("NAV trend analysis failed", error=str(e))
            return {"error": "NAV trend analysis failed. Please verify inputs or try again."}

    async def _analyze_performance_trends(self, funds: List[Dict]) -> Dict:
        """Analyze performance trends across different time periods"""
        
        analysis_results = []
        performance_stats = {
            "avg_1year": 0, "avg_3year": 0, "avg_5year": 0,
            "best_1year": {"return": 0, "fund": ""}, 
            "best_3year": {"return": 0, "fund": ""},
            "best_5year": {"return": 0, "fund": ""}
        }
        
        valid_1year = []
        valid_3year = []
        valid_5year = []
        
        for fund in funds:
            fund_analysis = {
                "fund_id": fund.get("fund_id", ""),
                "name": fund.get("name", ""),
                "amc_name": fund.get("amc_name", ""),
                "asset_class": fund.get("asset_class", ""),
                "current_nav": fund.get("nav", 0),
                "nav_date": fund.get("nav_date", ""),
                "return_1year": fund.get("return_1year", 0),
                "return_3year": fund.get("return_3year", 0),
                "return_5year": fund.get("return_5year", 0),
                "return_since_launch": fund.get("return_since_launch", 0),
                "inception_date": fund.get("inception_date", ""),
                "trend_analysis": {}
            }
            
            # Analyze return progression
            returns = [
                fund_analysis["return_1year"],
                fund_analysis["return_3year"], 
                fund_analysis["return_5year"]
            ]
            
            # Determine trend pattern
            if returns[0] and returns[1] and returns[2]:
                if returns[0] > returns[1] > returns[2]:
                    trend_pattern = "Improving"
                elif returns[0] < returns[1] < returns[2]:
                    trend_pattern = "Declining"
                else:
                    trend_pattern = "Mixed"
            else:
                trend_pattern = "Insufficient Data"
            
            fund_analysis["trend_analysis"] = {
                "pattern": trend_pattern,
                "short_term_performance": "Strong" if returns[0] > 0.15 else "Moderate" if returns[0] > 0.08 else "Weak",
                "consistency": "High" if abs(returns[1] - returns[0]) < 0.05 else "Medium" if abs(returns[1] - returns[0]) < 0.1 else "Low"
            }
            
            analysis_results.append(fund_analysis)
            
            # Track performance statistics
            if fund_analysis["return_1year"]:
                valid_1year.append(fund_analysis["return_1year"])
                if fund_analysis["return_1year"] > performance_stats["best_1year"]["return"]:
                    performance_stats["best_1year"] = {"return": fund_analysis["return_1year"], "fund": fund_analysis["name"]}
            
            if fund_analysis["return_3year"]:
                valid_3year.append(fund_analysis["return_3year"])
                if fund_analysis["return_3year"] > performance_stats["best_3year"]["return"]:
                    performance_stats["best_3year"] = {"return": fund_analysis["return_3year"], "fund": fund_analysis["name"]}
            
            if fund_analysis["return_5year"]:
                valid_5year.append(fund_analysis["return_5year"])
                if fund_analysis["return_5year"] > performance_stats["best_5year"]["return"]:
                    performance_stats["best_5year"] = {"return": fund_analysis["return_5year"], "fund": fund_analysis["name"]}
        
        # Calculate averages
        performance_stats["avg_1year"] = sum(valid_1year) / len(valid_1year) if valid_1year else 0
        performance_stats["avg_3year"] = sum(valid_3year) / len(valid_3year) if valid_3year else 0
        performance_stats["avg_5year"] = sum(valid_5year) / len(valid_5year) if valid_5year else 0
        
        # Sort by 3-year performance
        analysis_results.sort(key=lambda x: x.get("return_3year", 0), reverse=True)
        
        return {
            "analysis_results": analysis_results,
            "summary_stats": performance_stats
        }

    async def _analyze_nav_characteristics(self, funds: List[Dict]) -> Dict:
        """Analyze NAV characteristics and patterns"""
        
        analysis_results = []
        nav_stats = {
            "avg_nav": 0, "highest_nav": {"value": 0, "fund": ""}, 
            "lowest_nav": {"value": float('inf'), "fund": ""},
            "avg_aum": 0, "total_funds": len(funds)
        }
        
        valid_navs = []
        valid_aums = []
        
        for fund in funds:
            nav_value = fund.get("nav", 0)
            aum_value = fund.get("aum", 0)
            
            fund_analysis = {
                "fund_id": fund.get("fund_id", ""),
                "name": fund.get("name", ""),
                "amc_name": fund.get("amc_name", ""),
                "current_nav": nav_value,
                "nav_date": fund.get("nav_date", ""),
                "aum": aum_value,
                "inception_date": fund.get("inception_date", ""),
                "expense_ratio": fund.get("expense_ratio", 0),
                "min_investment": fund.get("min_initial_investment_amount", 0),
                "nav_characteristics": {}
            }
            
            # Categorize NAV level
            if nav_value > 100:
                nav_category = "High NAV"
            elif nav_value > 50:
                nav_category = "Medium NAV"
            elif nav_value > 0:
                nav_category = "Low NAV"
            else:
                nav_category = "No Data"
            
            # Categorize fund size by AUM
            if aum_value > 10000000000:  # 10 billion
                size_category = "Large"
            elif aum_value > 5000000000:  # 5 billion
                size_category = "Medium"
            elif aum_value > 0:
                size_category = "Small"
            else:
                size_category = "No Data"
            
            fund_analysis["nav_characteristics"] = {
                "nav_category": nav_category,
                "size_category": size_category,
                "expense_bucket": "Low" if fund_analysis["expense_ratio"] < 0.01 else "Medium" if fund_analysis["expense_ratio"] < 0.02 else "High"
            }
            
            analysis_results.append(fund_analysis)
            
            # Track NAV statistics
            if nav_value > 0:
                valid_navs.append(nav_value)
                if nav_value > nav_stats["highest_nav"]["value"]:
                    nav_stats["highest_nav"] = {"value": nav_value, "fund": fund_analysis["name"]}
                if nav_value < nav_stats["lowest_nav"]["value"]:
                    nav_stats["lowest_nav"] = {"value": nav_value, "fund": fund_analysis["name"]}
            
            if aum_value > 0:
                valid_aums.append(aum_value)
        
        # Calculate averages
        nav_stats["avg_nav"] = sum(valid_navs) / len(valid_navs) if valid_navs else 0
        nav_stats["avg_aum"] = sum(valid_aums) / len(valid_aums) if valid_aums else 0
        
        # Sort by NAV value
        analysis_results.sort(key=lambda x: x.get("current_nav", 0), reverse=True)
        
        return {
            "analysis_results": analysis_results,
            "summary_stats": nav_stats
        }
