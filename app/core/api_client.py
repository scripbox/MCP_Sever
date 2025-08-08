import httpx
import json
from typing import Dict, List, Any, Optional
from app.core.config import settings
import structlog
import asyncio

log = structlog.get_logger()

class ScripboxAPIClient:
    """Scripbox API client for mutual fund data"""
    
    def __init__(self):
        self.base_url = settings.SCRIPBOX_API_BASE_URL
        self.catalog_base_url = settings.SCRIPBOX_CATALOG_BASE_URL
        self.timeout = settings.SCRIPBOX_API_TIMEOUT
        self.max_retries = settings.SCRIPBOX_MAX_RETRIES
        self.client = None

    async def init_client(self):
        """Initialize the HTTP client"""
        if not self.client:
            self.client = httpx.AsyncClient(
                timeout=httpx.Timeout(self.timeout),
                headers={
                    'Content-Type': 'application/json',
                    'Accept': 'application/json, text/plain, */*',
                    'Cache-Control': 'no-cache',
                    'User-Agent': 'MCP-Server/1.0'
                }
            )
        return self.client

    async def close_client(self):
        """Close the HTTP client"""
        if self.client:
            await self.client.aclose()
            self.client = None

    async def search_funds(self, 
                          query: str = "", 
                          filters: Optional[List[Dict]] = None,
                          includes: Optional[List[str]] = None,
                          page_index: int = 1,
                          items_per_page: int = 100) -> Dict[str, Any]:
        """
        Search for mutual funds using the Scripbox API
        """
        client = await self.init_client()
        
        # Default includes for comprehensive fund data
        default_includes = [
            "fund_id", "name", "amc_name", "amc_short_name", "asset_class", 
            "sub_asset_class", "sebi_category_name", "aum", "nav", "nav_date",
            "return_1year", "return_3year", "return_5year", "return_since_launch",
            "fund_recommendation_rating", "min_initial_investment_amount",
            "is_sip_allowed", "expense_ratio", "risk_level", "is_active_status",
            "is_direct", "inception_date", "full_name", "isin_code"
        ]
        
        if includes is None:
            includes = default_includes
        
        # Default filters for active, direct, growth funds
        default_filters = [
            {"type": "attribute", "name": "is_dividend", "operator": "eq", "values": [False], "inverse": False},
            {"type": "attribute", "name": "openended", "operator": "eq", "values": [True], "inverse": False},
            {"type": "attribute", "name": "status", "operator": "eq", "values": ["ACT"], "inverse": False},
            {"type": "attribute", "name": "option", "operator": "eq", "values": ["growth"], "inverse": False},
            {"type": "attribute", "name": "is_direct", "operator": "eq", "values": [True], "inverse": False},
            {"type": "attribute", "name": "is_nfo", "operator": "eq", "values": [False], "inverse": False},
            {"type": "attribute", "name": "is_etf_fund", "operator": "eq", "values": [False], "inverse": False}
        ]
        
        if filters:
            default_filters.extend(filters)
        
        payload = {
            "api_version": settings.SCRIPBOX_API_VERSION,
            "context": "search_fund",
            "data": {
                "kind": "fund",
                "filter": {"and": default_filters},
                "includes": includes,
                "query": query,
                "page_index": page_index,
                "items_per_page": min(items_per_page, 1000)  # API limit
            }
        }
        
        try:
            url = f"{self.base_url}/instruments/v2/mutual-funds/search"
            log.info("Making API request", url=url, query=query)
            
            response = await client.post(url, json=payload)
            response.raise_for_status()
            
            result = response.json()
            log.info("API request successful", count=len(result.get('data', {}).get('items', [])))
            return result
            
        except httpx.HTTPStatusError as e:
            log.error("API HTTP error", status_code=e.response.status_code, error=str(e))
            raise Exception(f"API request failed: {e.response.status_code}")
        except Exception as e:
            log.error("API request failed", error=str(e))
            raise Exception(f"API request failed: {str(e)}")

    async def get_fund_performance(self, fund_ids: List[str]) -> Dict[str, Any]:
        """Get performance data for specific funds"""
        filters = [
            {"type": "attribute", "name": "fund_id", "operator": "eq", "values": fund_ids, "inverse": False}
        ]
        
        includes = [
            "fund_id", "name", "return_1year", "return_3year", "return_5year", 
            "return_since_launch", "aum", "nav", "risk_level", "fund_recommendation_rating"
        ]
        
        return await self.search_funds(filters=filters, includes=includes, items_per_page=len(fund_ids))

    async def get_funds_by_criteria(self, 
                                   asset_class: Optional[str] = None,
                                   amc_name: Optional[str] = None,
                                   min_aum: Optional[float] = None,
                                   risk_level: Optional[str] = None) -> Dict[str, Any]:
        """Get funds filtered by specific criteria"""
        filters = []
        
        if asset_class:
            filters.append({
                "type": "attribute", "name": "asset_class", 
                "operator": "eq", "values": [asset_class], "inverse": False
            })
        
        if amc_name:
            filters.append({
                "type": "attribute", "name": "amc_name", 
                "operator": "eq", "values": [amc_name], "inverse": False
            })
        
        if risk_level:
            filters.append({
                "type": "attribute", "name": "risk_level", 
                "operator": "eq", "values": [risk_level], "inverse": False
            })
        
        # Note: min_aum filtering might need to be done post-API call
        # as the API may not support numerical comparisons
        
        return await self.search_funds(filters=filters)

# Global client instance
api_client = None

async def init_api_client():
    """Initialize the global API client"""
    global api_client
    api_client = ScripboxAPIClient()
    await api_client.init_client()
    return api_client

async def get_api_client():
    """Get the global API client instance"""
    global api_client
    if api_client is None:
        await init_api_client()
    return api_client

async def close_api_client():
    """Close the global API client"""
    global api_client
    if api_client:
        await api_client.close_client()
        api_client = None 