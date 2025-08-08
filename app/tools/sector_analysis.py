# app/tools/sector_analysis.py
import pytest
from httpx import AsyncClient
from app.core.api_client import get_api_client
from app.llm.llm_client import LLMClient
import structlog
from collections import defaultdict

log = structlog.get_logger()

class SectorAnalysisTool:
    name = "sector_analysis"
    description = "Analyze mutual fund distribution across asset classes, AMCs, and categories using Scripbox API data."

    def __init__(self):
        self.llm = LLMClient()

    async def run(self, input: dict) -> dict:
        analysis_type = input.get("analysis_type", "asset_class")  # asset_class, amc, category, risk
        min_aum = input.get("min_aum", 0)
        limit = min(int(input.get("limit", 500)), 1000)

        try:
            api_client = await get_api_client()
            
            log.info("Performing sector analysis", analysis_type=analysis_type, min_aum=min_aum)
            
            # Get comprehensive fund data for analysis
            result = await api_client.search_funds(
                query="",  # Get all funds
                items_per_page=limit
            )
            
            funds = result.get('data', {}).get('items', [])
            
            if not funds:
                return {"error": "No fund data available for sector analysis."}
            
            # Filter by minimum AUM if specified
            if min_aum > 0:
                funds = [fund for fund in funds if fund.get('aum', 0) >= min_aum]
            
            # Perform analysis based on type
            if analysis_type == "asset_class":
                analysis_result = await self._analyze_by_asset_class(funds)
            elif analysis_type == "amc":
                analysis_result = await self._analyze_by_amc(funds)
            elif analysis_type == "category":
                analysis_result = await self._analyze_by_category(funds)
            elif analysis_type == "risk":
                analysis_result = await self._analyze_by_risk(funds)
            else:
                # Default to asset class analysis
                analysis_result = await self._analyze_by_asset_class(funds)
            
            # Generate LLM summary
            sample_data = analysis_result["summary_data"][:5]
            
            summary = await self.llm.summarize(
                user_prompt=f"Sector analysis by {analysis_type} with {len(funds)} funds",
                sql=f"API Sector Analysis: {analysis_type} grouping",
                sample_rows=sample_data,
                row_count=len(analysis_result["summary_data"])
            )

            return {
                "analysis_type": analysis_type,
                "summary_data": analysis_result["summary_data"],
                "detailed_breakdown": analysis_result["detailed_breakdown"],
                "total_funds": len(funds),
                "summary": summary
            }

        except Exception as e:
            log.error("Sector analysis failed", error=str(e))
            return {"error": "Sector analysis failed. Please try again."}

    async def _analyze_by_asset_class(self, funds):
        """Analyze funds by asset class"""
        asset_class_data = defaultdict(lambda: {
            'count': 0, 'total_aum': 0, 'avg_return_1year': 0, 
            'avg_return_3year': 0, 'funds': []
        })
        
        for fund in funds:
            asset_class = fund.get('asset_class', 'Unknown')
            aum = fund.get('aum', 0)
            
            asset_class_data[asset_class]['count'] += 1
            asset_class_data[asset_class]['total_aum'] += aum
            asset_class_data[asset_class]['funds'].append(fund)
        
        # Calculate averages and create summary
        summary_data = []
        for asset_class, data in asset_class_data.items():
            if data['count'] > 0:
                # Calculate average returns
                returns_1y = [f.get('return_1year', 0) for f in data['funds'] if f.get('return_1year') is not None]
                returns_3y = [f.get('return_3year', 0) for f in data['funds'] if f.get('return_3year') is not None]
                
                avg_return_1y = sum(returns_1y) / len(returns_1y) if returns_1y else 0
                avg_return_3y = sum(returns_3y) / len(returns_3y) if returns_3y else 0
                
                summary_data.append({
                    'asset_class': asset_class,
                    'fund_count': data['count'],
                    'total_aum': data['total_aum'],
                    'avg_aum': data['total_aum'] / data['count'],
                    'avg_return_1year': avg_return_1y,
                    'avg_return_3year': avg_return_3y
                })
        
        # Sort by total AUM
        summary_data.sort(key=lambda x: x['total_aum'], reverse=True)
        
        return {
            "summary_data": summary_data,
            "detailed_breakdown": dict(asset_class_data)
        }

    async def _analyze_by_amc(self, funds):
        """Analyze funds by Asset Management Company"""
        amc_data = defaultdict(lambda: {
            'count': 0, 'total_aum': 0, 'avg_rating': 0, 'funds': []
        })
        
        for fund in funds:
            amc_name = fund.get('amc_name', 'Unknown')
            aum = fund.get('aum', 0)
            
            amc_data[amc_name]['count'] += 1
            amc_data[amc_name]['total_aum'] += aum
            amc_data[amc_name]['funds'].append(fund)
        
        summary_data = []
        for amc_name, data in amc_data.items():
            if data['count'] > 0:
                # Calculate average rating
                ratings = [f.get('fund_recommendation_rating', 0) for f in data['funds'] 
                          if f.get('fund_recommendation_rating') is not None]
                avg_rating = sum(ratings) / len(ratings) if ratings else 0
                
                summary_data.append({
                    'amc_name': amc_name,
                    'fund_count': data['count'],
                    'total_aum': data['total_aum'],
                    'avg_aum': data['total_aum'] / data['count'],
                    'avg_rating': avg_rating
                })
        
        summary_data.sort(key=lambda x: x['total_aum'], reverse=True)
        
        return {
            "summary_data": summary_data,
            "detailed_breakdown": dict(amc_data)
        }

    async def _analyze_by_category(self, funds):
        """Analyze funds by sub-asset class category"""
        category_data = defaultdict(lambda: {
            'count': 0, 'total_aum': 0, 'avg_expense_ratio': 0, 'funds': []
        })
        
        for fund in funds:
            category = fund.get('sub_asset_class', 'Unknown')
            aum = fund.get('aum', 0)
            
            category_data[category]['count'] += 1
            category_data[category]['total_aum'] += aum
            category_data[category]['funds'].append(fund)
        
        summary_data = []
        for category, data in category_data.items():
            if data['count'] > 0:
                # Calculate average expense ratio
                expense_ratios = [f.get('expense_ratio', 0) for f in data['funds'] 
                                if f.get('expense_ratio') is not None]
                avg_expense = sum(expense_ratios) / len(expense_ratios) if expense_ratios else 0
                
                summary_data.append({
                    'category': category,
                    'fund_count': data['count'],
                    'total_aum': data['total_aum'],
                    'avg_aum': data['total_aum'] / data['count'],
                    'avg_expense_ratio': avg_expense
                })
        
        summary_data.sort(key=lambda x: x['total_aum'], reverse=True)
        
        return {
            "summary_data": summary_data,
            "detailed_breakdown": dict(category_data)
        }

    async def _analyze_by_risk(self, funds):
        """Analyze funds by risk level"""
        risk_data = defaultdict(lambda: {
            'count': 0, 'total_aum': 0, 'avg_return': 0, 'funds': []
        })
        
        for fund in funds:
            risk_level = fund.get('risk_level', 'Unknown')
            aum = fund.get('aum', 0)
            
            risk_data[risk_level]['count'] += 1
            risk_data[risk_level]['total_aum'] += aum
            risk_data[risk_level]['funds'].append(fund)
        
        summary_data = []
        for risk_level, data in risk_data.items():
            if data['count'] > 0:
                # Calculate average 3-year return
                returns = [f.get('return_3year', 0) for f in data['funds'] 
                          if f.get('return_3year') is not None]
                avg_return = sum(returns) / len(returns) if returns else 0
                
                summary_data.append({
                    'risk_level': risk_level,
                    'fund_count': data['count'],
                    'total_aum': data['total_aum'],
                    'avg_aum': data['total_aum'] / data['count'],
                    'avg_return_3year': avg_return
                })
        
        # Sort by risk level (custom order)
        risk_order = {'Low': 1, 'Medium': 2, 'High': 3, 'Very High': 4, 'Unknown': 5}
        summary_data.sort(key=lambda x: risk_order.get(x['risk_level'], 5))
        
        return {
            "summary_data": summary_data,
            "detailed_breakdown": dict(risk_data)
        }
