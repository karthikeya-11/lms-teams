"""
main.py - Teams Bot SSO Launcher
Entry point for the Teams bot with SSO authentication
"""

import asyncio
import logging
from aiohttp import web
from aiohttp.web import Request, Response

from botbuilder.core import BotFrameworkAdapter, BotFrameworkAdapterSettings
from botbuilder.schema import Activity

from config import BotConfig
from bot import LeaveBotSSO

# Configure logging
logging.basicConfig(
    level=getattr(logging, BotConfig.LOG_LEVEL.upper()),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class BotServer:
    """Bot server with SSO authentication"""
    
    def __init__(self):
        self.adapter = None
        self.bot = None
        self.app = None
    
    def initialize(self):
        """Initialize bot components"""
        logger.info("\n" + "=" * 80)
        logger.info("🚀 STARTING TEAMS BOT WITH SSO")
        logger.info("=" * 80)
        
        # Step 1: Print configuration
        logger.info("\n📋 Configuration:")
        BotConfig.print_config()
        
        # Step 2: Create adapter
        logger.info("📋 Creating Bot Framework Adapter...")
        try:
            # For local testing: empty credentials disable auth validation
            # For production: use actual App ID and Password
            settings = BotFrameworkAdapterSettings(
                app_id=BotConfig.MICROSOFT_APP_ID,
                app_password=BotConfig.MICROSOFT_APP_PASSWORD
            )
            self.adapter = BotFrameworkAdapter(settings)
            
            # Log authentication mode
            if not BotConfig.MICROSOFT_APP_ID:
                logger.info("   ℹ️  Running in LOCAL MODE (no authentication)")
                logger.info("   ⚠️  Not suitable for production!")
            else:
                logger.info("   ℹ️  Running in PRODUCTION MODE (with authentication)")
            
            # Set error handler
            async def on_error(context, error):
                logger.error(f"❌ Adapter Error: {error}", exc_info=True)
                await context.send_activity("Sorry, an error occurred.")
            
            self.adapter.on_turn_error = on_error
            
            logger.info("   ✅ Adapter created successfully")
            
            # Check OAuth support
            if hasattr(self.adapter, 'get_sign_in_resource_from_user'):
                logger.info("   ✅ OAuth/SSO supported")
            else:
                logger.warning("   ⚠️  OAuth/SSO may not be supported")
            
        except Exception as e:
            logger.error(f"   ❌ Failed to create adapter: {e}")
            return False
        
        # Step 3: Create bot
        logger.info("\n📋 Creating Bot Instance...")
        try:
            self.bot = LeaveBotSSO(connection_name=BotConfig.OAUTH_CONNECTION_NAME)
            logger.info("   ✅ Bot created successfully")
        except Exception as e:
            logger.error(f"   ❌ Failed to create bot: {e}")
            return False
        
        # Step 4: Create web app
        logger.info("\n📋 Creating Web Server...")
        try:
            self.app = web.Application()
            self.app.router.add_post("/api/messages", self.messages_handler)
            self.app.router.add_get("/health", self.health_handler)
            self.app.router.add_get("/", self.index_handler)
            
            logger.info("   ✅ Web server configured")
            logger.info("   Routes:")
            logger.info("      POST /api/messages - Bot endpoint")
            logger.info("      GET  /health - Health check")
            logger.info("      GET  / - Info page")
        except Exception as e:
            logger.error(f"   ❌ Failed to create web server: {e}")
            return False
        
        logger.info("\n" + "=" * 80)
        logger.info("✅ INITIALIZATION COMPLETE")
        logger.info("=" * 80)
        logger.info(f"\n🌐 Server: http://{BotConfig.HOST}:{BotConfig.PORT}")
        logger.info(f"📨 Bot Endpoint: http://{BotConfig.HOST}:{BotConfig.PORT}/api/messages")
        logger.info(f"💚 Health Check: http://{BotConfig.HOST}:{BotConfig.PORT}/health")
        logger.info(f"\n💡 IMPORTANT:")
        logger.info(f"   1. Make sure Flask API is running on: {BotConfig.API_BASE_URL}")
        logger.info(f"   2. For local testing: Use ngrok to tunnel to port {BotConfig.PORT}")
        logger.info(f"   3. Update Azure Bot messaging endpoint with ngrok URL")
        logger.info(f"\n🔧 ngrok command:")
        logger.info(f"   ngrok http {BotConfig.PORT}")
        logger.info("\n⏳ Starting server...\n")
        
        return True
    
    async def messages_handler(self, req: Request) -> Response:
        """Handle incoming bot messages"""
        try:
            # Validate content type
            if "application/json" not in req.headers.get("Content-Type", ""):
                logger.warning("⚠️  Invalid content type")
                return Response(status=415, text="Content-Type must be application/json")
            
            # Parse activity
            body = await req.json()
            activity = Activity().deserialize(body)
            auth_header = req.headers.get("Authorization", "")
            
            # Log activity
            logger.info(f"📬 Received: {activity.type} from {activity.from_property.id if activity.from_property else 'unknown'}")
            
            # Process activity
            await self.adapter.process_activity(activity, auth_header, self.bot.on_turn)
            
            return Response(status=200)
        
        except Exception as e:
            logger.error(f"❌ Error processing message: {e}", exc_info=True)
            return Response(status=500, text=str(e))
    
    async def health_handler(self, req: Request) -> Response:
        """Health check endpoint"""
        return web.json_response({
            "status": "healthy",
            "bot": "TeamsBot SSO",
            "sso_enabled": True,
            "backend_api": BotConfig.API_BASE_URL,
            "active_sessions": self.bot.auth_manager.get_active_sessions_count()
        })
    
    async def index_handler(self, req: Request) -> Response:
        """Info page"""
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Teams Bot SSO</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 40px; background: #f5f5f5; }}
                .container {{ max-width: 800px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
                h1 {{ color: #0078d4; }}
                .status {{ padding: 10px; margin: 10px 0; border-radius: 5px; }}
                .success {{ background: #d4edda; color: #155724; }}
                .info {{ background: #d1ecf1; color: #0c5460; }}
                code {{ background: #f4f4f4; padding: 2px 6px; border-radius: 3px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>🤖 Teams Bot with SSO Authentication</h1>
                <div class="status success">
                    <strong>✅ Bot is running</strong>
                </div>
                
                <h2>Configuration</h2>
                <div class="status info">
                    <strong>Bot Endpoint:</strong> <code>POST /api/messages</code><br>
                    <strong>Health Check:</strong> <code>GET /health</code><br>
                    <strong>Backend API:</strong> <code>{BotConfig.API_BASE_URL}</code><br>
                    <strong>SSO Connection:</strong> <code>{BotConfig.OAUTH_CONNECTION_NAME}</code>
                </div>
                
                <h2>🧪 Testing Instructions</h2>
                <ol>
                    <li>Start Flask API on <code>{BotConfig.API_BASE_URL}</code></li>
                    <li>Run: <code>ngrok http {BotConfig.PORT}</code></li>
                    <li>Update Azure Bot messaging endpoint with ngrok URL</li>
                    <li>Test in Bot Framework Emulator or Teams</li>
                </ol>
                
                <h2>Active Sessions</h2>
                <p><strong>{self.bot.auth_manager.get_active_sessions_count()}</strong> active user(s)</p>
            </div>
        </body>
        </html>
        """
        return Response(text=html, content_type="text/html")
    
    async def start(self):
        """Start the web server"""
        runner = web.AppRunner(self.app)
        await runner.setup()
        site = web.TCPSite(runner, BotConfig.HOST, BotConfig.PORT)
        await site.start()
        
        logger.info(f"✅ Server started successfully!")
        logger.info(f"🌐 Listening on http://{BotConfig.HOST}:{BotConfig.PORT}")
        
        # Keep running
        await asyncio.Event().wait()


async def main():
    """Main entry point"""
    server = BotServer()
    
    if not server.initialize():
        logger.error("\n❌ INITIALIZATION FAILED")
        logger.error("Please fix the issues above and try again.\n")
        return
    
    try:
        await server.start()
    except KeyboardInterrupt:
        logger.info("\n\n👋 Bot stopped by user")
    except Exception as e:
        logger.error(f"\n\n❌ Fatal error: {e}", exc_info=True)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("\n👋 Goodbye!")
