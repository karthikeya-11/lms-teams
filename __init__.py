"""
__init__.py - Teams Bot SSO Package
"""

__version__ = "1.0.0"
__author__ = "tech.at.core"
__description__ = "Teams Bot with Microsoft SSO authentication and LangGraph agent integration"

# Package exports
from .bot import LeaveBotSSO
from .auth import AuthManager, OAuthHelper
from .config import BotConfig
from .cards import AdaptiveCardFactory

__all__ = [
    'LeaveBotSSO',
    'AuthManager',
    'OAuthHelper',
    'BotConfig',
    'AdaptiveCardFactory'
]
