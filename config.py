"""
config.py - Configuration for Teams Bot with SSO
Connects to localhost Flask API with LangGraph agent
"""

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class BotConfig:
    """Bot Framework Configuration"""
    
    # Server Configuration
    HOST = os.getenv("HOST", "localhost")
    PORT = int(os.getenv("BOT_PORT", 3978))
    
    # Bot Identity (from Azure Bot Registration)
    MICROSOFT_APP_ID = os.getenv("MICROSOFT_APP_ID", "")
    MICROSOFT_APP_PASSWORD = os.getenv("MICROSOFT_APP_PASSWORD", "")
    MICROSOFT_APP_TENANT_ID = os.getenv("MICROSOFT_APP_TENANT_ID", "")
    
    # OAuth / SSO Configuration (SSO ONLY MODE)
    OAUTH_CONNECTION_NAME = os.getenv("OAUTH_CONNECTION_NAME", "AADConnection")
    ENABLE_SSO = True  # Fixed to True for SSO-only mode
    
    # Backend API Configuration (LOCALHOST)
    API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:5001")
    LOGIN_API_ENDPOINT = f"{API_BASE_URL}/api/login"
    CHAT_API_ENDPOINT = f"{API_BASE_URL}/api/chat"
    SSO_VERIFY_ENDPOINT = f"{API_BASE_URL}/api/verify-sso"
    
    # Session Configuration
    SESSION_TIMEOUT_MINUTES = int(os.getenv("SESSION_TIMEOUT_MINUTES", 60))
    API_TIMEOUT = int(os.getenv("API_TIMEOUT", 120))  # 120 seconds for LangGraph agent processing
    
    # Logging Configuration
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    
    @classmethod
    def validate(cls):
        """Validate configuration and return list of issues"""
        issues = []
        
        if not cls.MICROSOFT_APP_ID:
            issues.append("⚠️  MICROSOFT_APP_ID is not set (required for production)")
        
        if not cls.MICROSOFT_APP_PASSWORD:
            issues.append("⚠️  MICROSOFT_APP_PASSWORD is not set (required for production)")
        
        if not cls.OAUTH_CONNECTION_NAME:
            issues.append("❌ OAUTH_CONNECTION_NAME is not set (required for SSO)")
        
        return issues
    
    @classmethod
    def print_config(cls):
        """Print current configuration for debugging"""
        print("\n" + "=" * 80)
        print("📋 TEAMS BOT SSO CONFIGURATION")
        print("=" * 80)
        print(f"🌐 Server:")
        print(f"   Host: {cls.HOST}")
        print(f"   Port: {cls.PORT}")
        print(f"   Bot Endpoint: http://{cls.HOST}:{cls.PORT}/api/messages")
        print()
        print(f"🤖 Bot Identity:")
        print(f"   App ID: {cls.MICROSOFT_APP_ID if cls.MICROSOFT_APP_ID else '⚠️  NOT SET (OK for local testing)'}")
        print(f"   App Password: {'*' * 20 if cls.MICROSOFT_APP_PASSWORD else '⚠️  NOT SET (OK for local testing)'}")
        print(f"   Tenant ID: {cls.MICROSOFT_APP_TENANT_ID if cls.MICROSOFT_APP_TENANT_ID else '⚠️  NOT SET'}")
        print()
        print(f"🔐 OAuth/SSO:")
        print(f"   Mode: SSO ONLY")
        print(f"   Connection Name: {cls.OAUTH_CONNECTION_NAME}")
        print()
        print(f"🌍 Backend API (Flask + LangGraph):")
        print(f"   Base URL: {cls.API_BASE_URL}")
        print(f"   Login: {cls.LOGIN_API_ENDPOINT}")
        print(f"   Chat: {cls.CHAT_API_ENDPOINT}")
        print(f"   SSO Verify: {cls.SSO_VERIFY_ENDPOINT}")
        print()
        print(f"⚙️  Settings:")
        print(f"   Session Timeout: {cls.SESSION_TIMEOUT_MINUTES} minutes")
        print(f"   API Timeout: {cls.API_TIMEOUT} seconds")
        print(f"   Log Level: {cls.LOG_LEVEL}")
        print("=" * 80)
        print()
        
        # Validate and show issues
        issues = cls.validate()
        if issues:
            print("⚠️  CONFIGURATION NOTES:")
            for issue in issues:
                print(f"   {issue}")
            print()
        else:
            print("✅ Configuration valid!")
            print()
        
        return True
