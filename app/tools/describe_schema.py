# app/tools/describe_schema.py
import pytest
from httpx import AsyncClient
from app.core.api_client import get_api_client
from app.llm.llm_client import LLMClient
import structlog

log = structlog.get_logger()

class DescribeSchemaTool:
    name = "describe_schema"
    description = "Describes available fund data fields and API capabilities from Scripbox mutual fund API."

    def __init__(self):
        self.llm = LLMClient()

    async def run(self, input: dict) -> dict:
        data_type = input.get("data_type", "all")  # all, fund_fields, filters, performance
        
        try:
            # Provide comprehensive API schema information
            if data_type == "fund_fields" or data_type == "all":
                fund_fields = await self._get_fund_fields_info()
                
                if data_type == "fund_fields":
                    return fund_fields
            
            if data_type == "filters" or data_type == "all":
                filter_info = await self._get_filter_capabilities()
                
                if data_type == "filters":
                    return filter_info
            
            if data_type == "performance" or data_type == "all":
                performance_info = await self._get_performance_metrics()
                
                if data_type == "performance":
                    return performance_info
            
            # For "all" or unknown types, return comprehensive schema
            api_client = await get_api_client()
            
            # Get sample data to demonstrate structure
            sample_result = await api_client.search_funds(
                query="",
                items_per_page=3
            )
            
            sample_funds = sample_result.get('data', {}).get('items', [])[:2]
            
            schema_info = {
                "api_info": {
                    "name": "Scripbox Mutual Fund API",
                    "base_url": "https://api.scripbox.com",
                    "primary_endpoint": "/instruments/v2/mutual-funds/search",
                    "method": "POST",
                    "description": "Comprehensive mutual fund search and data API"
                },
                "fund_fields": await self._get_fund_fields_info(),
                "filter_capabilities": await self._get_filter_capabilities(),
                "performance_metrics": await self._get_performance_metrics(),
                "sample_data": sample_funds
            }
            
            # Generate summary using LLM
            summary = await self.llm.summarize(
                user_prompt="Describe the Scripbox mutual fund API schema and capabilities",
                sql="API Schema Documentation",
                sample_rows=sample_funds,
                row_count=len(sample_funds)
            )
            
            return {
                "schema": schema_info,
                "summary": summary
            }

        except Exception as e:
            log.error("Schema description failed", error=str(e))
            return {"error": "Could not retrieve API schema information. Please try again."}

    async def _get_fund_fields_info(self):
        """Return information about available fund data fields"""
        return {
            "basic_info": {
                "fund_id": "Unique fund identifier",
                "name": "Fund name",
                "full_name": "Complete fund name with plan details",
                "amc_name": "Asset Management Company name",
                "amc_short_name": "AMC abbreviated name",
                "isin_code": "ISIN identification code"
            },
            "classification": {
                "asset_class": "Primary asset class (Equity, Debt, Hybrid)",
                "sub_asset_class": "Detailed category (Large Cap, Mid Cap, etc.)",
                "sebi_category_name": "SEBI regulatory category"
            },
            "financial_metrics": {
                "aum": "Assets Under Management (in rupees)",
                "nav": "Net Asset Value",
                "nav_date": "NAV calculation date",
                "expense_ratio": "Fund expense ratio as decimal",
                "min_initial_investment_amount": "Minimum investment amount"
            },
            "performance": {
                "return_1year": "1-year return as decimal (0.15 = 15%)",
                "return_3year": "3-year return as decimal",
                "return_5year": "5-year return as decimal",
                "return_10year": "10-year return as decimal",
                "return_since_launch": "Return since fund launch",
                "catreturn3y": "Category average 3-year return"
            },
            "investment_options": {
                "is_sip_allowed": "SIP investment allowed",
                "is_direct": "Direct plan indicator",
                "is_dividend": "Dividend option",
                "is_active_status": "Fund active status",
                "is_nfo": "New Fund Offer status"
            },
            "ratings_risk": {
                "fund_recommendation_rating": "Fund rating (1-5)",
                "risk_level": "Risk category (Low, Medium, High)",
                "fund_score": "Overall fund score"
            }
        }

    async def _get_filter_capabilities(self):
        """Return information about available filters"""
        return {
            "attribute_filters": {
                "asset_class": {
                    "type": "equality",
                    "values": ["Equity", "Debt", "Hybrid"],
                    "description": "Filter by primary asset class"
                },
                "sub_asset_class": {
                    "type": "equality", 
                    "values": ["Large Cap", "Mid Cap", "Small Cap", "Multi Cap", "Corporate Bond", "etc."],
                    "description": "Filter by detailed fund category"
                },
                "risk_level": {
                    "type": "equality",
                    "values": ["Low", "Medium", "High", "Very High"],
                    "description": "Filter by risk classification"
                },
                "is_direct": {
                    "type": "boolean",
                    "values": [True, False],
                    "description": "Filter for direct vs regular plans"
                },
                "is_sip_allowed": {
                    "type": "boolean", 
                    "values": [True, False],
                    "description": "Filter funds allowing SIP"
                },
                "status": {
                    "type": "equality",
                    "values": ["ACT", "INA"],
                    "description": "Fund status (Active/Inactive)"
                }
            },
            "search_capabilities": {
                "text_search": "Search by fund name, AMC name, or keywords",
                "combined_filters": "Multiple filters can be combined with AND logic",
                "pagination": "Support for page_index and items_per_page"
            }
        }

    async def _get_performance_metrics(self):
        """Return information about performance data"""
        return {
            "return_periods": {
                "return_1year": "Trailing 1-year performance",
                "return_3year": "Trailing 3-year performance", 
                "return_5year": "Trailing 5-year performance",
                "return_10year": "Trailing 10-year performance",
                "return_since_launch": "Performance since fund inception"
            },
            "comparative_metrics": {
                "catreturn3y": "Category average 3-year return",
                "fund_recommendation_rating": "Professional rating (1-5 scale)",
                "fund_score": "Comprehensive fund scoring"
            },
            "risk_metrics": {
                "risk_level": "Qualitative risk assessment",
                "expense_ratio": "Annual expense as percentage of AUM"
            },
            "format_notes": {
                "decimal_format": "Returns are in decimal format (0.15 = 15%)",
                "currency": "AUM in Indian Rupees", 
                "dates": "Dates in YYYY-MM-DD format"
            }
        }
