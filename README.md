# CustomerSupportAssociate - AI-Powered Support Automation

<div align="center">

**Enterprise-grade autonomous customer support with strict guardrails and comprehensive safety mechanisms. Especially designed for retail businesseses that utilize Zendesk or SalesForce as their CRM. **

## 📋 Key Features

### Zendesk and Salesforce Integration
-  **Zendesk webhooks** with HMAC-SHA256 validation
-  **Salesforce webhooks** with certificate validation

### Multi-Tenant Support
- Client-specific webhook secrets
- Client-specific Pub/Sub topics
- Client-specific Salesforce certificates
- Isolated configurations per client in GCP secret manager

### RAG Pipeline
-  **Sentiment analysis** (positive, neutral, negative, angry)
-  **Escalation keyword detection** (lawyer, sue, urgent, etc.)
-  **Hybrid search** (vector + BM25) with relevance filtering
-  **85% confidence threshold** for auto-resolution
-  **Empathetic response drafting** (150-250 words)

### Action Integration Connectors
-  **Stripe** refunds with idempotency & guardrails
-  **PayPal** refunds with same guardrails
-  **Shopify** order lookup with Redis caching
-  **WooCommerce** order lookup
-  **AfterShip** multi-carrier tracking

### AI Safety Mechanisms
- **85% confidence threshold** for autonomous action
- **Escalation keywords** trigger immediate human review
- **Sentiment-aware** responses with extra empathy
- **Hybrid search** ensures relevant policy retrieval
- **All errors trigger escalation** (no silent failures)

</div>

---

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- Node.js 18+
- Docker & Docker Compose
- PostgreSQL 15+
- Redis 7+

### 1. Clone and Setup

```bash
# Clone repository
cd CustomerSupportAssociate

# Copy environment template
cp .env.example .env

# Edit .env with your API keys
nano .env
```

### 2. Start Services

```bash
# Start all services (PostgreSQL, Redis, Backend, Frontend)
docker-compose up -d

# View logs
docker-compose logs -f backend

# Access services
# Frontend: http://localhost:3000
# Backend API: http://localhost:8000
# API Docs: http://localhost:8000/docs
```

### 3. Initialize Database

```bash
# Run migrations
docker-compose exec backend alembic upgrade head

# Verify tables created
docker-compose exec db psql -U agent_user -d support_db -c "\dt"
```

## 🏗️ Architecture

```
Webhooks → Validation → Deduplication → Pub/Sub → AI Pipeline → Actions → CRM Write-Back
   ↓           ↓             ↓            ↓           ↓           ↓           ↓
Zendesk    HMAC-SHA256    Redis       GCP Topics  LangGraph   Stripe    Zendesk
Salesforce Certificate   24h TTL     Per-Client   Nodes      PayPal    Salesforce
IMAP                                              Sentiment   Shopify
                                                  Hybrid RAG  AfterShip
```

**See [SYSTEM_DOCUMENTATION.md](./SYSTEM_DOCUMENTATION.md) for complete architecture details.**

## 🔧 Configuration

### Required Environment Variables

```bash
# Core
DATABASE_URL=postgresql://agent_user:agent_password@db:5432/support_db
REDIS_URL=redis://redis:6379/0

# LLM (choose one or both)
OPENAI_API_KEY=sk-...
GEMINI_API_KEY=...
LLM_MODEL=gemini-2.5-flash

# Pinecone Vector DB
PINECONE_API_KEY=...
PINECONE_INDEX_NAME=support-agent

# Webhooks
ZENDESK_WEBHOOK_SECRETS=client1:secret1,client2:secret2
SALESFORCE_CERT_DIR=/app/certs/salesforce

# Payment Processors
STRIPE_API_KEY=sk_live_...
PAYPAL_CLIENT_ID=...
PAYPAL_CLIENT_SECRET=...

# Commerce Platforms
SHOPIFY_API_KEY=...
SHOPIFY_SHOP_DOMAIN=your-shop.myshopify.com
WOOCOMMERCE_URL=https://your-store.com
WOOCOMMERCE_CONSUMER_KEY=ck_...

# Tracking
AFTERSHIP_API_KEY=...
```

## 📚 Documentation

- **[API Docs](http://localhost:8000/docs)** - Interactive API documentation (when running)

---

## 🧪 Testing

```bash
# Run all tests
docker-compose exec backend pytest

# Run with coverage
docker-compose exec backend pytest --cov=backend --cov-report=html

# Run specific test file
docker-compose exec backend pytest backend/tests/test_stripe_integration.py

# View coverage report
open backend/htmlcov/index.html
```

### Test Modes

Enable mock modes for development:

```bash
USE_MOCK_STRIPE=True
USE_MOCK_PAYPAL=True
USE_MOCK_ORDERS=True
USE_MOCK_PUBSUB=True
```

---

## 🚢 Deployment

### Docker Production Build

```bash
# Build images
docker build -t support-backend:latest -f backend/Dockerfile.backend ./backend
docker build -t support-frontend:latest -f Dockerfile.frontend .

# Push to registry
docker tag support-backend:latest gcr.io/PROJECT/support-backend:latest
docker push gcr.io/PROJECT/support-backend:latest
```

### GCP Cloud Run

```bash
gcloud run deploy support-backend \
  --image gcr.io/PROJECT/support-backend:latest \
  --platform managed \
  --region us-central1 \
  --set-env-vars GCP_PROJECT_ID=PROJECT,SECRET_MANAGER_PREFIX=AGENT_PROD
```

---

## 🔒 Security

-  HMAC-SHA256 signature validation (Zendesk)
-  Certificate-based validation (Salesforce)
-  GCP Secret Manager for production secrets
-  Idempotency keys prevent duplicate refunds
-  Strict guardrails prevent abuse
-  Database audit logging
-  HTTPS only for all external APIs

---

## 📊 Monitoring

### Key Metrics
- Webhook response times (< 500ms SLA)
- Confidence score distribution
- Auto-resolution rate vs escalation rate
- Refund amounts (daily/monthly)
- API error rates

### Logging
- All webhook requests logged
- All refunds logged to database
- All escalations logged with full context
- All API errors logged with stack traces

---

## 🤝 Contributing

For contributions:

1. Create feature branch from `main`
2. Implement changes with tests
3. Update documentation
4. Submit PR for review

### AI Safety Mechanisms
- **85% confidence threshold** for autonomous action
- **Escalation keywords** trigger immediate human review
- **Sentiment-aware** responses with extra empathy
- **Hybrid search** ensures relevant policy retrieval
- **All errors trigger escalation** (no silent failures)

### Multi-Tenant Support
- Client-specific webhook secrets
- Client-specific Pub/Sub topics
- Client-specific Salesforce certificates
- Isolated configurations per client


