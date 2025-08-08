from dotenv import load_dotenv
import os

load_dotenv()

class Settings:
    # Scripbox API Configuration
    SCRIPBOX_API_BASE_URL = os.getenv("SCRIPBOX_API_BASE_URL", "https://api.scripbox.com")
    SCRIPBOX_CATALOG_BASE_URL = os.getenv("SCRIPBOX_CATALOG_BASE_URL", "https://catalogueweb.scripbox.net")
    SCRIPBOX_API_VERSION = os.getenv("SCRIPBOX_API_VERSION", "1.0")
    SCRIPBOX_API_TIMEOUT = int(os.getenv("SCRIPBOX_API_TIMEOUT", 30))
    SCRIPBOX_MAX_RETRIES = int(os.getenv("SCRIPBOX_MAX_RETRIES", 3))
    
    # Legacy database config (keep for backward compatibility during migration)
    POSTGRES_HOST = os.getenv("POSTGRES_HOST")
    POSTGRES_PORT = int(os.getenv("POSTGRES_PORT", 5432))
    POSTGRES_DATABASE = os.getenv("POSTGRES_DATABASE")
    POSTGRES_USER = os.getenv("POSTGRES_USER")
    POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD")
    POSTGRES_SSL_MODE = os.getenv("POSTGRES_SSL_MODE", "disable")
    CONNECTION_POOL_SIZE = int(os.getenv("CONNECTION_POOL_SIZE", 10))

    MCP_SERVER_NAME = os.getenv("MCP_SERVER_NAME", "scripbox-mutual-funds")
    
    # Ollama configuration for company server
    OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3")
    OLLAMA_TIMEOUT = int(os.getenv("OLLAMA_TIMEOUT", 60))

settings = Settings()
