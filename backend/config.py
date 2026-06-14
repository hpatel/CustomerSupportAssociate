import os
import json
from typing import Optional, Dict, List
from pydantic_settings import BaseSettings
from google.cloud import secretmanager


class Settings(BaseSettings):
    """Centralized configuration for the Customer Support Automation Agent."""

    # Environment
    ENV: str = "dev"
    APP_URL: str = "http://localhost:8000"
    GCP_PROJECT_ID: Optional[str] = None
    SECRET_MANAGER_PREFIX: Optional[str] = None
    GCP_PUBSUB_PROJECT_ID: Optional[str] = None
    GCP_PUBSUB_TOPIC_PREFIX: str = "ticket-events"

    # Database
    DATABASE_URL: str = "postgresql://agent_user:agent_password@db:5432/support_db"

    # LLM / AI Configuration
    PINECONE_API_KEY: str = ""
    PINECONE_ENVIRONMENT: str = ""
    PINECONE_INDEX_NAME: str = "support-agent"
    OPENAI_API_KEY: str = ""
    GEMINI_API_KEY: str = ""
    LLM_MODEL: str = "gemini-2.5-flash"

    # Redis / Message Queue
    REDIS_URL: str = "redis://redis:6379/0"
    REDIS_DEDUP_TTL_SECONDS: int = 86400  # 24 hours
    REDIS_ORDER_CACHE_TTL_SECONDS: int = 300  # 5 minutes

    # IMAP / Gmail Intake
    IMAP_SERVER: str = ""
    IMAP_PORT: int = 993
    IMAP_USER: str = ""
    IMAP_PASSWORD: str = ""

    # Zendesk Intake
    ZENDESK_DOMAIN: str = ""
    ZENDESK_EMAIL: str = ""
    ZENDESK_API_TOKEN: str = ""
    ENABLE_ZENDESK_POLLING: bool = False
    ZENDESK_WEBHOOK_SECRETS: str = ""

    # Salesforce Webhook
    SALESFORCE_CERT_DIR: str = "/app/certs/salesforce"

    # AI Auto-Resolution Engine
    MIN_CONFIDENCE_THRESHOLD: float = 0.85
    VECTOR_RELEVANCE_THRESHOLD: float = 0.65
    MAX_REFUND_AMOUNT_SINGLE: float = 100.00
    MAX_REFUND_AMOUNT_30_DAYS: float = 500.00
    REFUND_WINDOW_DAYS: int = 30
    ESCALATION_KEYWORDS: str = (
        "urgent,lawyer,sue,legal,complaint,chargeback,cease,desist,attorney"
    )
    REPLY_MIN_WORDS: int = 150
    REPLY_MAX_WORDS: int = 250
    WEBHOOK_RESPONSE_SLA_MS: int = 500

    # Payment & Commerce Connectors
    STRIPE_API_KEY: str = ""
    STRIPE_WEBHOOK_SECRET: str = ""
    PAYPAL_CLIENT_ID: str = ""
    PAYPAL_CLIENT_SECRET: str = ""
    PAYPAL_MODE: str = "sandbox"
    SHOPIFY_API_KEY: str = ""
    SHOPIFY_API_SECRET: str = ""
    SHOPIFY_SHOP_DOMAIN: str = ""
    WOOCOMMERCE_URL: str = ""
    WOOCOMMERCE_CONSUMER_KEY: str = ""
    WOOCOMMERCE_CONSUMER_SECRET: str = ""
    AFTERSHIP_API_KEY: str = ""

    # Salesforce CRM
    SALESFORCE_USERNAME: str = ""
    SALESFORCE_PASSWORD: str = ""
    SALESFORCE_SECURITY_TOKEN: str = ""
    SALESFORCE_DOMAIN: str = "login"

    # Mock Flags
    USE_MOCK_ORDERS: bool = True
    USE_MOCK_PAYMENTS: bool = True
    USE_MOCK_STRIPE: bool = True
    USE_MOCK_PAYPAL: bool = True
    USE_MOCK_SALESFORCE: bool = True
    USE_MOCK_PUBSUB: bool = True

    class Config:
        env_file = ".env"

    def get_zendesk_webhook_secrets(self) -> Dict[str, str]:
        """Parse ZENDESK_WEBHOOK_SECRETS into client_id -> secret mapping."""
        secrets_map: Dict[str, str] = {}
        if not self.ZENDESK_WEBHOOK_SECRETS:
            return secrets_map
        for entry in self.ZENDESK_WEBHOOK_SECRETS.split(","):
            entry = entry.strip()
            if ":" in entry:
                client_id, secret = entry.split(":", 1)
                secrets_map[client_id.strip()] = secret.strip()
        return secrets_map

    def get_escalation_keywords(self) -> List[str]:
        """Parse ESCALATION_KEYWORDS into a lowercase list."""
        if not self.ESCALATION_KEYWORDS:
            return []
        return [
            kw.strip().lower()
            for kw in self.ESCALATION_KEYWORDS.split(",")
            if kw.strip()
        ]


def fetch_secret(
    project_id: str, secret_id: str, version_id: str = "latest"
) -> str:
    """Fetch a single secret value from Google Secret Manager."""
    client = secretmanager.SecretManagerServiceClient()
    name = f"projects/{project_id}/secrets/{secret_id}/versions/{version_id}"
    response = client.access_secret_version(request={"name": name})
    return response.payload.data.decode("UTF-8")


def get_settings() -> Settings:
    """Load settings with optional GCP Secret Manager overrides."""
    settings = Settings()

    # If running in GCP with Secret Manager, fetch overrides dynamically
    if settings.GCP_PROJECT_ID and settings.SECRET_MANAGER_PREFIX:
        secret_keys = {
            "DATABASE_URL",
            "PINECONE_API_KEY",
            "OPENAI_API_KEY",
            "GEMINI_API_KEY",
            "STRIPE_API_KEY",
            "STRIPE_WEBHOOK_SECRET",
            "PAYPAL_CLIENT_ID",
            "PAYPAL_CLIENT_SECRET",
            "SHOPIFY_API_KEY",
            "SHOPIFY_API_SECRET",
            "WOOCOMMERCE_CONSUMER_KEY",
            "WOOCOMMERCE_CONSUMER_SECRET",
            "AFTERSHIP_API_KEY",
            "SALESFORCE_USERNAME",
            "SALESFORCE_PASSWORD",
            "SALESFORCE_SECURITY_TOKEN",
            "ZENDESK_WEBHOOK_SECRETS",
        }
        try:
            for key in secret_keys:
                try:
                    value = fetch_secret(
                        settings.GCP_PROJECT_ID,
                        f"{settings.SECRET_MANAGER_PREFIX}_{key}",
                    )
                    setattr(settings, key, value)
                except Exception:
                    # Secret doesn't exist, skip
                    pass
            print("INFO: Successfully loaded secrets from GCP Secret Manager.")
        except Exception as e:
            print(
                f"WARNING: Failed to load secrets from GCP, "
                f"using local env values: {e}"
            )

    return settings


settings = get_settings()
