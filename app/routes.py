# app/routes.py
from app.tools.risk_return_scatter import RiskReturnScatterTool
from app.tools.nav_trend_analysis import NavTrendAnalysisTool
from app.tools.sector_analysis import SectorAnalysisTool
from app.tools.correlate_performance import CorrelatePerformanceTool
from app.tools.analyze_performance import AnalyzePerformanceTool
from app.tools.search_funds import SearchFundsTool
from app.tools.describe_schema import DescribeSchemaTool
from fastapi import APIRouter, Request
import structlog

from app.tools.postgres_query import PostgresQueryTool
from app.llm.llm_client import LLMClient
import re

router = APIRouter()
log = structlog.get_logger()

postgres_query_tool = PostgresQueryTool()
llm_client = LLMClient()

@router.get("/ping")
async def ping():
    log.info("Health check ping received")
    return {"status": "ok", "message": "MCP Server is running"}

@router.post("/postgres_query")
async def postgres_query(request: Request):
    body = await request.json()
    return await postgres_query_tool.run(body)


describe_schema_tool = DescribeSchemaTool()

@router.post("/describe_schema")
async def describe_schema(request: Request):
    body = await request.json()
    return await describe_schema_tool.run(body)

search_funds_tool = SearchFundsTool()


@router.post("/search_funds")
async def search_funds(request: Request):
    body = await request.json()
    return await search_funds_tool.run(body)

analyze_performance_tool = AnalyzePerformanceTool()

@router.post("/analyze_performance")
async def analyze_performance(request: Request):
    body = await request.json()
    return await analyze_performance_tool.run(body)


correlate_performance_tool = CorrelatePerformanceTool()

@router.post("/correlate_performance")
async def correlate_performance(request: Request):
    body = await request.json()
    return await correlate_performance_tool.run(body)

sector_analysis_tool = SectorAnalysisTool()

@router.post("/sector_analysis")
async def sector_analysis(request: Request):
    body = await request.json()
    return await sector_analysis_tool.run(body)


nav_trend_tool = NavTrendAnalysisTool()

@router.post("/nav_trend_analysis")
async def nav_trend_analysis(request: Request):
    body = await request.json()
    return await nav_trend_tool.run(body)

risk_return_tool = RiskReturnScatterTool()

@router.post("/risk_return_scatter")
async def risk_return_scatter(request: Request):
    body = await request.json()
    return await risk_return_tool.run(body)

@router.post("/chat")
async def chat(request: Request):
    body = await request.json()
    user_prompt = body.get("prompt", "")
    if not user_prompt:
        return {"error": "No prompt provided."}
    # Use the chat method for conversational responses
    response = await llm_client.chat(user_prompt)
    return {"response": response}

@router.post("/nl2sql")
async def nl2sql(request: Request):
    body = await request.json()
    user_prompt = body.get("prompt", "")
    if not user_prompt:
        return {"error": "No prompt provided."}
    
    # Step 1: Use LLM to generate SQL with detailed schema context
    schema_context = """
    The database has a table called 'finances_fund' with these key columns:
    - fund_id (UUID, primary key)
    - name (text, fund name)
    - amc_name (text, asset management company)
    - asset_class (text, e.g., 'Equity', 'Debt', 'Hybrid')
    - sub_asset_class (text, more specific category)
    - sebi_category_name (text, SEBI category)
    - aum (numeric, assets under management in rupees)
    - nav (numeric, net asset value)
    - nav_date (date, NAV date)
    - return_1year (numeric, 1-year return as decimal, e.g., 0.18 = 18%)
    - return_3year (numeric, 3-year return as decimal)
    - return_5year (numeric, 5-year return as decimal)
    - return_since_launch (numeric, return since launch as decimal)
    - risk_level (text, e.g., 'High', 'Medium', 'Low')
    - fund_recommendation_rating (integer, 1-5 rating)
    - min_initial_investment (numeric, minimum investment amount)
    - is_sip_allowed (boolean, SIP allowed)
    - fund_expense_ratio (numeric, expense ratio as decimal)
    - is_active_status (boolean, fund active status)
    """
    
    sql_prompt = f"""
    {schema_context}
    
    Convert the following question to a valid SQL SELECT query for the mutual fund database.
    Use the table name 'finances_fund' and appropriate column names from the schema above.
    Only output the SQL query, do not explain or add anything else. Do not use code blocks.
    
    Question: {user_prompt}
    """
    
    # Use the chat method instead of summarize for SQL generation
    sql_query = await llm_client.chat(sql_prompt)
    sql_query = sql_query.strip()
    
    # Clean up and extract SELECT
    sql_query = re.sub(r'```.*?```', '', sql_query, flags=re.DOTALL)
    sql_query = sql_query.replace('sql', '').replace('SQL', '').strip('`').strip()
    lines = sql_query.splitlines()
    select_lines = [line for line in lines if line.strip().lower().startswith('select')]
    if select_lines:
        sql_query = select_lines[0].strip()
    else:
        match = re.search(r'(select .*)', sql_query, re.IGNORECASE)
        if match:
            sql_query = match.group(1).strip()
        else:
            # Fallback: treat as general chat
            chat_response = await llm_client.chat(user_prompt)
            return {"response": chat_response}
    
    # Log the generated SQL for debugging
    log.info("Generated SQL from natural language", user_prompt=user_prompt, sql_query=sql_query)
    
    # Step 2: Execute the SQL
    postgres_query_tool = PostgresQueryTool()
    result = await postgres_query_tool.run({"query": sql_query})
    
    # Fallback to chat if:
    # - SQL is not a SELECT
    # - SQL execution fails
    # - SQL returns no rows
    # - SQL is empty or not meaningful
    if (
        not sql_query
        or not sql_query.lower().startswith("select")
        or result.get("error", "").startswith("Only SELECT queries are allowed")
        or result.get("error", "").startswith("Query execution failed")
        or (isinstance(result, dict) and ("count" in result and result["count"] == 0))
        or (isinstance(result, dict) and ("response" in result and not result["response"]))
    ):
        # For very broad prompts, optionally return a schema summary
        if "insight" in user_prompt.lower() or "database" in user_prompt.lower():
            schema_tool = DescribeSchemaTool()
            schema = await schema_tool.run({})
            return {"response": f"{schema.get('summary', '')}\nTables: {', '.join(schema.get('tables', []))}"}
        # Otherwise, fallback to LLM chat
        chat_response = await llm_client.chat(user_prompt)
        return {"response": chat_response}
    
    # Step 3: Return both the SQL and the summary/response
    return {"sql": sql_query, **result}