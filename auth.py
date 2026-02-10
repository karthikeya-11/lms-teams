"""
auth.py - SSO Authentication Manager
Handles Microsoft SSO authentication and session management
"""

import logging
from datetime import datetime, timedelta
from dataclasses import dataclass
from typing import Dict, Optional

from botbuilder.core import TurnContext, MessageFactory, CardFactory
from botbuilder.schema import (
    Attachment, OAuthCard, CardAction, ActionTypes, Activity, ActivityTypes,
    TokenResponse
)

logger = logging.getLogger(__name__)


@dataclass
class SessionData:
    """User session data"""
    auth_token: str
    last_activity: datetime
    employee_name: str = ""
    email: str = ""
    employee_id: str = ""


class AuthManager:
    """Manages SSO authentication and sessions"""
    
    def __init__(self, session_timeout_minutes: int = 60):
        self.sessions: Dict[str, SessionData] = {}
        self.session_timeout = timedelta(minutes=session_timeout_minutes)
        logger.info(f"🔐 AuthManager initialized (SSO Mode, {session_timeout_minutes}min timeout)")
    
    def get_user_id(self, turn_context: TurnContext) -> str:
        """Extract user ID from turn context"""
        return turn_context.activity.from_property.id
    
    def is_session_valid(self, user_id: str) -> bool:
        """Check if user session is valid"""
        if user_id not in self.sessions:
            return False
        
        session = self.sessions[user_id]
        time_elapsed = datetime.utcnow() - session.last_activity
        
        if time_elapsed > self.session_timeout:
            logger.info(f"⏰ Session expired for user: {user_id}")
            del self.sessions[user_id]
            return False
        
        # Update last activity
        session.last_activity = datetime.utcnow()
        return True
    
    def create_session(self, user_id: str, auth_token: str, 
                      employee_name: str = "", email: str = "", 
                      employee_id: str = "") -> None:
        """Create a new session for user"""
        self.sessions[user_id] = SessionData(
            auth_token=auth_token,
            last_activity=datetime.utcnow(),
            employee_name=employee_name,
            email=email,
            employee_id=employee_id
        )
        logger.info(f"✅ Session created for: {employee_name} ({email})")
    
    def get_session(self, user_id: str) -> Optional[SessionData]:
        """Get session data for user"""
        return self.sessions.get(user_id)
    
    def delete_session(self, user_id: str) -> None:
        """Delete user session"""
        if user_id in self.sessions:
            session = self.sessions[user_id]
            logger.info(f"🚪 Session deleted for: {session.employee_name}")
            del self.sessions[user_id]
    
    def get_active_sessions_count(self) -> int:
        """Get count of active sessions"""
        return len(self.sessions)


class OAuthHelper:
    """Helper for OAuth/SSO operations"""
    
    @staticmethod
    async def get_token_from_user(turn_context: TurnContext, connection_name: str) -> Optional[TokenResponse]:
        """
        Try to get existing token for user without prompting
        Returns TokenResponse if user is already signed in, None otherwise
        """
        try:
            adapter = turn_context.adapter
            user_id = turn_context.activity.from_property.id
            
            logger.info(f"🔍 Checking for existing token for user: {user_id}")
            
            # Try to get token silently (no magic code)
            token_response = await adapter.get_user_token(
                turn_context,
                connection_name,
                magic_code=None
            )
            
            if token_response and token_response.token:
                logger.info(f"✅ Found existing token for user: {user_id}")
                return token_response
            else:
                logger.info(f"ℹ️  No existing token for user: {user_id}")
                return None
                
        except Exception as e:
            logger.error(f"❌ Error checking token: {e}")
            return None
    
    @staticmethod
    async def initiate_sso_signin(turn_context: TurnContext, connection_name: str) -> bool:
        """
        Initiate SSO sign-in flow using Teams-compatible method
        Returns True if successful, False otherwise
        """
        try:
            user_id = turn_context.activity.from_property.id
            adapter = turn_context.adapter
            
            logger.info(f"🔐 Initiating SSO for user: {user_id}")
            logger.info(f"   Connection: {connection_name}")
            
            # Check if adapter supports OAuth
            if not hasattr(adapter, 'get_sign_in_resource_from_user'):
                logger.error("❌ Adapter doesn't support OAuth (use BotFrameworkAdapter)")
                return False
            
            # Get sign-in resource
            logger.info("   Requesting sign-in resource...")
            sign_in_resource = await adapter.get_sign_in_resource_from_user(
                turn_context,
                connection_name,
                user_id,
                None  # final_redirect
            )
            
            if not sign_in_resource:
                logger.error("❌ Failed to get sign-in resource")
                return False
            
            logger.info(f"   ✅ Got sign-in link: {sign_in_resource.sign_in_link[:50]}...")
            
            # Send OAuth card
            await OAuthHelper.send_oauth_card(
                turn_context,
                connection_name,
                sign_in_resource.sign_in_link,
                "Sign in with Microsoft"
            )
            
            logger.info("   ✅ OAuth card sent successfully")
            return True
            
        except Exception as e:
            logger.error(f"❌ SSO initiation failed: {e}", exc_info=True)
            return False
    
    @staticmethod
    async def send_oauth_card(turn_context: TurnContext, connection_name: str, 
                              sign_in_link: str, title: str = "Sign In") -> None:
        """Send OAuth card to user"""
        card = OAuthCard(
            text="Please sign in to continue",
            connection_name=connection_name,
            buttons=[
                CardAction(
                    type=ActionTypes.signin,
                    title=title,
                    value=sign_in_link
                )
            ]
        )
        
        activity = Activity(
            type=ActivityTypes.message,
            attachments=[
                Attachment(
                    content_type="application/vnd.microsoft.card.oauth",
                    content=card
                )
            ]
        )
        
        await turn_context.send_activity(activity)
    
    @staticmethod
    async def handle_token_response(turn_context: TurnContext) -> Optional[TokenResponse]:
        """
        Handle incoming token response from OAuth flow
        Returns TokenResponse if successful, None otherwise
        """
        try:
            # Check if this is a token response event
            if turn_context.activity.type == ActivityTypes.invoke:
                if turn_context.activity.name == "signin/verifyState":
                    logger.info("🎫 Received signin/verifyState event")
                    # Token is in the value
                    return turn_context.activity.value
                elif turn_context.activity.name == "signin/tokenExchange":
                    logger.info("🎫 Received signin/tokenExchange event")
                    return turn_context.activity.value
            
            # Check if this is an event with token
            if turn_context.activity.type == ActivityTypes.event:
                if turn_context.activity.name == "tokens/response":
                    logger.info("🎫 Received tokens/response event")
                    token_response = TokenResponse().deserialize(turn_context.activity.value)
                    return token_response
            
            return None
            
        except Exception as e:
            logger.error(f"❌ Error handling token response: {e}")
            return None
