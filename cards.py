"""
cards.py - Adaptive Card Factory
Creates all UI cards for Teams bot
"""

import logging
from botbuilder.schema import Attachment

logger = logging.getLogger(__name__)


class AdaptiveCardFactory:
    """Factory for creating adaptive cards"""
    
    @staticmethod
    def create_welcome_sso_card() -> Attachment:
        """
        Create welcome card with SSO sign-in button
        """
        logger.info("Creating SSO welcome card")
        
        card = {
            "type": "AdaptiveCard",
            "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
            "version": "1.4",
            "body": [
                {
                    "type": "Container",
                    "style": "emphasis",
                    "items": [
                        {
                            "type": "TextBlock",
                            "text": "🏢 tech.at.core",
                            "weight": "Bolder",
                            "size": "ExtraLarge",
                            "horizontalAlignment": "Center",
                            "color": "Accent"
                        },
                        {
                            "type": "TextBlock",
                            "text": "Leave Management System",
                            "size": "Medium",
                            "horizontalAlignment": "Center",
                            "spacing": "None"
                        }
                    ]
                },
                {
                    "type": "TextBlock",
                    "text": "Welcome! Please sign in with your Microsoft account to access your leave information.",
                    "wrap": True,
                    "spacing": "Medium",
                    "horizontalAlignment": "Center"
                },
                {
                    "type": "Container",
                    "style": "good",
                    "spacing": "Medium",
                    "items": [
                        {
                            "type": "ColumnSet",
                            "columns": [
                                {
                                    "type": "Column",
                                    "width": "auto",
                                    "items": [
                                        {
                                            "type": "TextBlock",
                                            "text": "🔒",
                                            "size": "Large"
                                        }
                                    ]
                                },
                                {
                                    "type": "Column",
                                    "width": "stretch",
                                    "items": [
                                        {
                                            "type": "TextBlock",
                                            "text": "Secure Single Sign-On",
                                            "weight": "Bolder",
                                            "size": "Medium"
                                        },
                                        {
                                            "type": "TextBlock",
                                            "text": "Use your Microsoft credentials",
                                            "size": "Small",
                                            "isSubtle": True,
                                            "spacing": "None"
                                        }
                                    ]
                                }
                            ]
                        }
                    ]
                }
            ],
            "actions": [
                {
                    "type": "Action.Submit",
                    "title": "🔐 Sign in with Microsoft",
                    "style": "positive",
                    "data": {
                        "action": "sso_login"
                    }
                }
            ]
        }
        
        return Attachment(
            content_type="application/vnd.microsoft.card.adaptive",
            content=card
        )
    
    @staticmethod
    def create_success_card(employee_name: str, email: str) -> Attachment:
        """
        Create success card after authentication
        """
        logger.info(f"Creating success card for: {employee_name}")
        
        card = {
            "type": "AdaptiveCard",
            "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
            "version": "1.4",
            "body": [
                {
                    "type": "Container",
                    "style": "good",
                    "items": [
                        {
                            "type": "TextBlock",
                            "text": "✅ Successfully Signed In",
                            "weight": "Bolder",
                            "size": "Large",
                            "color": "Good",
                            "horizontalAlignment": "Center"
                        }
                    ]
                },
                {
                    "type": "ColumnSet",
                    "spacing": "Medium",
                    "columns": [
                        {
                            "type": "Column",
                            "width": "auto",
                            "items": [
                                {
                                    "type": "TextBlock",
                                    "text": "👤",
                                    "size": "ExtraLarge"
                                }
                            ]
                        },
                        {
                            "type": "Column",
                            "width": "stretch",
                            "items": [
                                {
                                    "type": "TextBlock",
                                    "text": f"Welcome, **{employee_name}**!",
                                    "weight": "Bolder",
                                    "size": "Medium",
                                    "wrap": True
                                },
                                {
                                    "type": "TextBlock",
                                    "text": email,
                                    "size": "Small",
                                    "isSubtle": True,
                                    "spacing": "None",
                                    "wrap": True
                                }
                            ]
                        }
                    ]
                },
                {
                    "type": "TextBlock",
                    "text": "🤖 **HR Assistant is ready!**",
                    "weight": "Bolder",
                    "spacing": "Medium"
                },
                {
                    "type": "TextBlock",
                    "text": "You can now ask me about:",
                    "wrap": True,
                    "spacing": "Small"
                },
                {
                    "type": "FactSet",
                    "facts": [
                        {"title": "💼", "value": "Leave balance"},
                        {"title": "📝", "value": "Apply for leave"},
                        {"title": "📊", "value": "Leave history"},
                        {"title": "📅", "value": "Company holidays"},
                        {"title": "❓", "value": "Leave policies"}
                    ]
                },
                {
                    "type": "TextBlock",
                    "text": "Just type your question or request!",
                    "wrap": True,
                    "size": "Small",
                    "isSubtle": True,
                    "horizontalAlignment": "Center",
                    "spacing": "Medium"
                }
            ]
        }
        
        return Attachment(
            content_type="application/vnd.microsoft.card.adaptive",
            content=card
        )
    
    @staticmethod
    def create_error_card(error_message: str, show_retry: bool = True) -> Attachment:
        """
        Create error card
        """
        logger.info(f"Creating error card: {error_message}")
        
        actions = []
        if show_retry:
            actions.append({
                "type": "Action.Submit",
                "title": "🔄 Try Again",
                "data": {
                    "action": "retry_login"
                }
            })
        
        card = {
            "type": "AdaptiveCard",
            "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
            "version": "1.4",
            "body": [
                {
                    "type": "Container",
                    "style": "attention",
                    "items": [
                        {
                            "type": "TextBlock",
                            "text": "❌ Authentication Error",
                            "weight": "Bolder",
                            "size": "Large",
                            "color": "Attention",
                            "horizontalAlignment": "Center"
                        }
                    ]
                },
                {
                    "type": "TextBlock",
                    "text": error_message,
                    "wrap": True,
                    "spacing": "Medium",
                    "horizontalAlignment": "Center"
                },
                {
                    "type": "Container",
                    "spacing": "Medium",
                    "items": [
                        {
                            "type": "TextBlock",
                            "text": "**Possible reasons:**",
                            "weight": "Bolder",
                            "size": "Small"
                        },
                        {
                            "type": "TextBlock",
                            "text": "• Email not found in employee database\n• Invalid Microsoft token\n• Backend API connection issue\n• SSO connection not configured",
                            "wrap": True,
                            "size": "Small",
                            "spacing": "Small"
                        }
                    ]
                }
            ],
            "actions": actions
        }
        
        return Attachment(
            content_type="application/vnd.microsoft.card.adaptive",
            content=card
        )
    
    @staticmethod
    def create_logout_card() -> Attachment:
        """
        Create logout confirmation card
        """
        logger.info("Creating logout card")
        
        card = {
            "type": "AdaptiveCard",
            "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
            "version": "1.4",
            "body": [
                {
                    "type": "Container",
                    "style": "emphasis",
                    "items": [
                        {
                            "type": "TextBlock",
                            "text": "👋 Signed Out",
                            "weight": "Bolder",
                            "size": "Large",
                            "horizontalAlignment": "Center"
                        }
                    ]
                },
                {
                    "type": "TextBlock",
                    "text": "You have been successfully signed out. Sign in again to continue using the bot.",
                    "wrap": True,
                    "spacing": "Medium",
                    "horizontalAlignment": "Center"
                }
            ],
            "actions": [
                {
                    "type": "Action.Submit",
                    "title": "🔐 Sign in Again",
                    "style": "positive",
                    "data": {
                        "action": "sso_login"
                    }
                }
            ]
        }
        
        return Attachment(
            content_type="application/vnd.microsoft.card.adaptive",
            content=card
        )
