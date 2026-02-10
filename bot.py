"""
bot.py - Teams Bot with SSO Authentication
Connects to Flask API with LangGraph agent integration
"""

import logging
import asyncio
import aiohttp
from botbuilder.core import ActivityHandler, TurnContext, MessageFactory
from botbuilder.schema import Activity, ActivityTypes

from config import BotConfig
from auth import AuthManager, OAuthHelper
from cards import AdaptiveCardFactory

logger = logging.getLogger(__name__)


class LeaveBotSSO(ActivityHandler):
    """Teams Bot with SSO-only authentication"""
    
    def __init__(self, connection_name: str = "AADConnection"):
        super().__init__()
        self.connection_name = connection_name
        self.auth_manager = AuthManager(BotConfig.SESSION_TIMEOUT_MINUTES)
        self.http_session = None
        
        logger.info(f"🤖 LeaveBotSSO initialized")
        logger.info(f"   SSO Connection: {self.connection_name}")
        logger.info(f"   Backend API: {BotConfig.API_BASE_URL}")
    
    async def on_turn(self, turn_context: TurnContext):
        """Main turn handler"""
        try:
            # Create HTTP session if needed
            if not self.http_session:
                self.http_session = aiohttp.ClientSession(
                    timeout=aiohttp.ClientTimeout(total=BotConfig.API_TIMEOUT)
                )
            
            await super().on_turn(turn_context)
            
        except Exception as e:
            logger.error(f"❌ Error in on_turn: {e}", exc_info=True)
            await turn_context.send_activity(
                MessageFactory.text("An unexpected error occurred. Please try again.")
            )
    
    async def on_message_activity(self, turn_context: TurnContext):
        """Handle incoming messages"""
        user_id = self.auth_manager.get_user_id(turn_context)
        text = turn_context.activity.text.strip() if turn_context.activity.text else ""
        
        logger.info(f"📨 Message from {user_id}: {text[:100]}")
        
        # Handle adaptive card submit (button clicks)
        if turn_context.activity.value:
            await self._handle_card_action(turn_context)
            return
        
        # Check for logout command
        if text.lower() in ["logout", "signout", "exit", "quit"]:
            await self._handle_logout(turn_context, user_id)
            return
        
        # Check if message is a 6-digit magic code and user is not authenticated
        if self._is_magic_code(text) and not self.auth_manager.is_session_valid(user_id):
            logger.info(f"   🔢 Magic code detected, attempting exchange...")
            await self._exchange_magic_code(turn_context, text)
            return
        
        # Check if user has valid session
        if not self.auth_manager.is_session_valid(user_id):
            # Silently initiate SSO on first message (no card shown)
            logger.info(f"   🔐 No valid session, initiating silent SSO...")
            await self._initiate_silent_sso(turn_context)
            return
        
        # Process authenticated message through backend API
        await self._process_authenticated_message(turn_context, user_id, text)
    
    async def on_event_activity(self, turn_context: TurnContext):
        """Handle event activities (token responses)"""
        logger.info(f"🎫 Event activity: {turn_context.activity.name}")
        
        if turn_context.activity.name == "tokens/response":
            # User completed SSO flow and we got the token
            await self._handle_token_event(turn_context)
        else:
            await super().on_event_activity(turn_context)
    
    async def on_invoke_activity(self, turn_context: TurnContext):
        """Handle invoke activities (SSO sign-in)"""
        logger.info(f"📞 Invoke activity: {turn_context.activity.name}")
        
        if turn_context.activity.name == "signin/verifyState":
            # Handle SSO verification
            await self._handle_signin_verify(turn_context)
        elif turn_context.activity.name == "signin/tokenExchange":
            # Handle token exchange
            await self._handle_token_exchange(turn_context)
        else:
            await super().on_invoke_activity(turn_context)
    
    async def on_members_added_activity(self, members_added, turn_context: TurnContext):
        """Welcome new members"""
        for member in members_added:
            if member.id != turn_context.activity.recipient.id:
                logger.info(f"👋 New member added: {member.id}")
                await turn_context.send_activity(
                    MessageFactory.text("👋 Welcome to the tech.at.core HR Assistant! Send your first message to get started.")
                )
    
    # === AUTHENTICATION HANDLERS ===
    
    @staticmethod
    def _is_magic_code(text: str) -> bool:
        """Check if text is a 6-digit magic code"""
        clean_text = text.strip()
        return len(clean_text) == 6 and clean_text.isdigit()
    
    async def _exchange_magic_code(self, turn_context: TurnContext, magic_code: str):
        """Exchange 6-digit magic code for token"""
        user_id = self.auth_manager.get_user_id(turn_context)
        
        logger.info(f"🔐 Exchanging magic code for: {user_id}")
        
        try:
            # Try to exchange the magic code for a token
            token_response = await turn_context.adapter.get_user_token(
                turn_context,
                self.connection_name,
                magic_code=magic_code
            )
            
            if token_response and token_response.token:
                logger.info("   ✅ Magic code exchange successful")
                await self._verify_token_with_backend(turn_context, token_response.token)
            else:
                logger.warning("   ⚠️  Invalid magic code or token unavailable")
                await turn_context.send_activity(
                    MessageFactory.text("❌ Invalid code. Please check and try again, or click the sign-in button above.")
                )
        except Exception as e:
            logger.error(f"❌ Error exchanging magic code: {e}")
            await turn_context.send_activity(
                MessageFactory.text("❌ Code exchange failed. Please try again or use the sign-in button.")
            )
    
    async def _initiate_silent_sso(self, turn_context: TurnContext):
        """Silently initiate SSO sign-in without showing card"""
        user_id = self.auth_manager.get_user_id(turn_context)
        
        logger.info(f"🔐 Silently initiating SSO for: {user_id}")
        
        try:
            # Try to get token silently from Teams
            token_response = await turn_context.adapter.get_user_token(
                turn_context,
                self.connection_name,
                magic_code=None
            )
            
            if token_response and token_response.token:
                logger.info("   ✅ Got token from Teams, verifying with backend...")
                await self._verify_token_with_backend(turn_context, token_response.token)
            else:
                logger.info("   ℹ️  No token from Teams, attempting auto magic code exchange...")
                await self._auto_exchange_magic_code(turn_context)
        except Exception as e:
            logger.error(f"❌ Error in silent SSO: {e}")
            await turn_context.send_activity(
                MessageFactory.text("❌ Authentication failed. Please try again.")
            )
    
    async def _auto_exchange_magic_code(self, turn_context: TurnContext):
        """Automatically attempt magic code exchange for authentication"""
        user_id = self.auth_manager.get_user_id(turn_context)
        
        logger.info(f"🔄 Attempting auto magic code exchange for: {user_id}")
        
        try:
            # This call triggers OTP generation and auto-exchanges if available
            magic_code_response = await turn_context.adapter.get_user_token(
                turn_context,
                self.connection_name,
                magic_code=None
            )
            
            if magic_code_response and magic_code_response.token:
                logger.info("   ✅ Auto magic code exchange successful")
                await self._verify_token_with_backend(turn_context, magic_code_response.token)
            else:
                logger.warning("   ⚠️  Auto magic code exchange unavailable, showing login card as fallback")
                # Fallback: Show OAuth card for manual sign-in
                await self._show_signin_card_fallback(turn_context)
        except Exception as e:
            logger.error(f"❌ Error in auto magic code exchange: {e}")
            logger.info("   Showing login card as fallback...")
            # Fallback: Show OAuth card for manual sign-in
            await self._show_signin_card_fallback(turn_context)
    
    async def _handle_card_action(self, turn_context: TurnContext):
        """Handle adaptive card button clicks"""
        data = turn_context.activity.value
        action = data.get("action") if data else None
        
        logger.info(f"🎯 Card action: {action}")
        
        if action == "sso_login":
            await self._initiate_sso(turn_context)
        elif action == "retry_login":
            await turn_context.send_activity(
                MessageFactory.attachment(AdaptiveCardFactory.create_welcome_sso_card())
            )
        else:
            logger.warning(f"⚠️  Unknown action: {action}")
    
    async def _show_signin_card_fallback(self, turn_context: TurnContext):
        """Show OAuth sign-in card as fallback when silent SSO fails"""
        user_id = self.auth_manager.get_user_id(turn_context)
        
        logger.info(f"📋 Showing sign-in card fallback for: {user_id}")
        
        try:
            # Get sign-in resource for OAuth card
            adapter = turn_context.adapter
            
            if not hasattr(adapter, 'get_sign_in_resource_from_user'):
                logger.error("❌ Adapter doesn't support OAuth")
                await turn_context.send_activity(
                    MessageFactory.text("❌ Sign-in not available. Please try again later.")
                )
                return
            
            # Get sign-in link
            sign_in_resource = await adapter.get_sign_in_resource_from_user(
                turn_context,
                self.connection_name,
                user_id,
                None
            )
            
            if sign_in_resource:
                logger.info("   ✅ Sending OAuth sign-in card")
                
                # Send message explaining the sign-in process
                await turn_context.send_activity(
                    MessageFactory.text(
                        "🔐 Please sign in to continue. Click the button below to sign in with Microsoft.\n\n"
                        "After signing in, if you receive a 6-digit code, please paste it here in the chat."
                    )
                )
                
                # Send OAuth card
                await OAuthHelper.send_oauth_card(
                    turn_context,
                    self.connection_name,
                    sign_in_resource.sign_in_link,
                    "🔓 Sign in with Microsoft"
                )
            else:
                logger.error("❌ Failed to get sign-in resource")
                await turn_context.send_activity(
                    MessageFactory.text("❌ Could not generate sign-in link. Please try again.")
                )
        
        except Exception as e:
            logger.error(f"❌ Error showing sign-in card: {e}", exc_info=True)
            await turn_context.send_activity(
                MessageFactory.text("❌ An error occurred. Please try again later.")
            )
    
    async def _initiate_sso(self, turn_context: TurnContext):
        """Initiate SSO sign-in flow"""
        user_id = self.auth_manager.get_user_id(turn_context)
        
        logger.info(f"🔐 Initiating SSO for: {user_id}")
        
        # First, check if user already has a token
        token_response = await OAuthHelper.get_token_from_user(
            turn_context,
            self.connection_name
        )
        
        if token_response and token_response.token:
            logger.info("   ✅ User already has valid token, verifying with backend...")
            await self._verify_token_with_backend(turn_context, token_response.token)
        else:
            logger.info("   📝 No existing token, starting OAuth flow...")
            success = await OAuthHelper.initiate_sso_signin(
                turn_context,
                self.connection_name
            )
            
            if success:
                # Inform user about magic code possibility
                await turn_context.send_activity(
                    MessageFactory.text(
                        "After signing in, if you receive a 6-digit code, please enter it here in the chat."
                    )
                )
            else:
                await turn_context.send_activity(
                    MessageFactory.attachment(
                        AdaptiveCardFactory.create_error_card(
                            "Failed to initiate sign-in. Please make sure SSO is configured correctly."
                        )
                    )
                )
    

    async def _handle_token_event(self, turn_context: TurnContext):
        """Handle token response event"""
        try:
            token_response = OAuthHelper.handle_token_response(turn_context)
            
            if token_response and hasattr(token_response, 'token'):
                token = token_response.token
                logger.info(f"✅ Received token from event")
                await self._verify_token_with_backend(turn_context, token)
            else:
                logger.error("❌ Invalid token response")
                await turn_context.send_activity(
                    MessageFactory.attachment(
                        AdaptiveCardFactory.create_error_card(
                            "Failed to get authentication token."
                        )
                    )
                )
        except Exception as e:
            logger.error(f"❌ Error handling token event: {e}", exc_info=True)
    
    async def _handle_signin_verify(self, turn_context: TurnContext):
        """Handle signin/verifyState invoke"""
        logger.info("🔍 Handling signin/verifyState")
        # Send empty response
        await turn_context.send_activity(Activity(type=ActivityTypes.invoke_response))
    
    async def _handle_token_exchange(self, turn_context: TurnContext):
        """Handle signin/tokenExchange invoke - this is for Teams SSO"""
        logger.info("🔄 Handling signin/tokenExchange")
        
        try:
            # Try to exchange the token
            value = turn_context.activity.value
            if value and 'token' in value:
                token = value['token']
                logger.info("   ✅ Got token from exchange")
                
                # Verify with backend
                await self._verify_token_with_backend(turn_context, token)
                
                # Send success response
                await turn_context.send_activity(
                    Activity(
                        type=ActivityTypes.invoke_response,
                        value={'status': 200}
                    )
                )
            else:
                # No token in exchange, try to get it
                token_response = await turn_context.adapter.get_user_token(
                    turn_context,
                    self.connection_name,
                    magic_code=None
                )
                
                if token_response and token_response.token:
                    logger.info("   ✅ Got token from adapter")
                    await self._verify_token_with_backend(turn_context, token_response.token)
                    
                    await turn_context.send_activity(
                        Activity(
                            type=ActivityTypes.invoke_response,
                            value={'status': 200}
                        )
                    )
                else:
                    logger.warning("   ⚠️  No token available")
                    await turn_context.send_activity(
                        Activity(
                            type=ActivityTypes.invoke_response,
                            value={'status': 412, 'body': 'Token not available'}
                        )
                    )
                    
        except Exception as e:
            logger.error(f"❌ Error in token exchange: {e}", exc_info=True)
            await turn_context.send_activity(
                Activity(
                    type=ActivityTypes.invoke_response,
                    value={'status': 500, 'body': str(e)}
                )
            )
    
    async def _verify_token_with_backend(self, turn_context: TurnContext, microsoft_token: str):
        """Verify Microsoft token with Flask backend and create session"""
        user_id = self.auth_manager.get_user_id(turn_context)
        
        logger.info(f"🔍 Verifying token with backend for user: {user_id}")
        
        try:
            # Call backend SSO verification endpoint
            url = BotConfig.SSO_VERIFY_ENDPOINT
            headers = {"Content-Type": "application/json"}
            payload = {"token": microsoft_token}
            
            logger.info(f"   Calling: {url}")
            
            async with self.http_session.post(url, json=payload, headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    # Extract user info
                    employee_name = data.get("employee_name", "Employee")
                    email = data.get("email", "")
                    employee_id = data.get("employee_id", "")
                    api_token = data.get("token", "")
                    
                    logger.info(f"   ✅ Backend verification successful")
                    logger.info(f"   User: {employee_name} ({email})")
                    
                    # Create session
                    self.auth_manager.create_session(
                        user_id=user_id,
                        auth_token=api_token,
                        employee_name=employee_name,
                        email=email,
                        employee_id=employee_id
                    )
                    
                    # Send welcome message with user name (silent auth success)
                    await turn_context.send_activity(
                        MessageFactory.text(f"✅ Welcome {employee_name}! You're now signed in.")
                    )
                    
                else:
                    error_text = await response.text()
                    logger.error(f"   ❌ Backend verification failed: {response.status}")
                    logger.error(f"   Response: {error_text}")
                    
                    await turn_context.send_activity(
                        MessageFactory.attachment(
                            AdaptiveCardFactory.create_error_card(
                                f"Authentication failed. Your email might not be registered in the system. ({response.status})"
                            )
                        )
                    )
        
        except Exception as e:
            logger.error(f"❌ Error verifying token with backend: {e}", exc_info=True)
            await turn_context.send_activity(
                MessageFactory.attachment(
                    AdaptiveCardFactory.create_error_card(
                        f"Failed to connect to backend API. Make sure the Flask server is running on {BotConfig.API_BASE_URL}"
                    )
                )
            )
    
    async def _handle_logout(self, turn_context: TurnContext, user_id: str):
        """Handle logout"""
        logger.info(f"🚪 Logout requested for: {user_id}")
        
        # Delete session
        self.auth_manager.delete_session(user_id)
        
        # Sign out from Bot Framework (optional)
        try:
            adapter = turn_context.adapter
            if hasattr(adapter, 'sign_out_user'):
                await adapter.sign_out_user(turn_context, self.connection_name)
                logger.info("   ✅ Signed out from Bot Framework")
        except Exception as e:
            logger.warning(f"   ⚠️  Could not sign out from Bot Framework: {e}")
        
        # Send logout card
        await turn_context.send_activity(
            MessageFactory.attachment(AdaptiveCardFactory.create_logout_card())
        )
    
    # === MESSAGE PROCESSING ===
    
    async def _process_authenticated_message(self, turn_context: TurnContext, user_id: str, text: str):
        """Process message from authenticated user through backend API"""
        session = self.auth_manager.get_session(user_id)
        if not session:
            logger.error(f"❌ No session found for user: {user_id}")
            return
        
        logger.info(f"💬 Processing message for: {session.employee_name}")
        
        # Send typing indicator
        await turn_context.send_activity(Activity(type=ActivityTypes.typing))
        
        try:
            # Call backend chat endpoint (connected to LangGraph agent)
            url = BotConfig.CHAT_API_ENDPOINT
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {session.auth_token}"
            }
            payload = {"message": text}
            
            logger.info(f"   📡 Calling backend: {url}")
            
            try:
                async with self.http_session.post(url, json=payload, headers=headers) as response:
                    if response.status == 401:
                        # Token expired
                        logger.warning("   ⚠️  Token expired, deleting session")
                        self.auth_manager.delete_session(user_id)
                        await turn_context.send_activity(
                            MessageFactory.text("Your session has expired. Please sign in again.")
                        )
                        await turn_context.send_activity(
                            MessageFactory.attachment(AdaptiveCardFactory.create_welcome_sso_card())
                        )
                        return
                    
                    elif response.status == 200:
                        data = await response.json()
                        
                        # Extract response from agent
                        history = data.get("full_history", [])
                        if history:
                            last_msg = history[-1]
                            content = last_msg.get("content", "No response")
                            
                            # Handle different content types
                            if isinstance(content, str):
                                reply = content
                            elif isinstance(content, list):
                                parts = [c.get('text', '') for c in content if isinstance(c, dict)]
                                reply = "\n".join(p for p in parts if p) or "No response"
                            else:
                                reply = str(content)
                            
                            logger.info(f"   ✅ Got response from agent ({len(reply)} chars)")
                            await turn_context.send_activity(MessageFactory.text(reply))
                        else:
                            await turn_context.send_activity(MessageFactory.text("I couldn't generate a response. Please try again."))
                    
                    else:
                        error_text = await response.text()
                        logger.error(f"   ❌ Backend error: {response.status}")
                        logger.error(f"   Response: {error_text}")
                        await turn_context.send_activity(
                            MessageFactory.text("Sorry, I encountered an error processing your request.")
                        )
            
            except asyncio.TimeoutError:
                logger.error("   ⏱️  Request timeout - Backend API took too long to respond")
                await turn_context.send_activity(
                    MessageFactory.text(
                        "The request took too long to process. Your query may have been complex or the server is busy. Please try again in a moment."
                    )
                )
        
        except Exception as e:
            logger.error(f"❌ Error calling backend API: {e}", exc_info=True)
            await turn_context.send_activity(
                MessageFactory.text(
                    f"Could not connect to the backend API. Make sure the Flask server is running on {BotConfig.API_BASE_URL}"
                )
            )
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.http_session:
            await self.http_session.close()
