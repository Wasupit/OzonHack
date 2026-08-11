"""Thin FastAPI product layer for the digital twin demo."""

from web_api.app import app, create_app
from web_api.registry import RunStatus, WebRunRecord, WebRunRegistry
from web_api.service import WebDemoService

__all__ = ["RunStatus", "WebDemoService", "WebRunRecord", "WebRunRegistry", "app", "create_app"]
