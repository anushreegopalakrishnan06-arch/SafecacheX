from fastapi import APIRouter
from app.api.v1.endpoints import (
    health,
    auth,
    query,
    cache,
    trust,
    router as model_endpoints,
    knowledge,
    security,
    freshness,
    async_verify,
    cost,
    analytics,
    benchmark,
    settings,
    tenants,
    connect,
)

api_router = APIRouter()

api_router.include_router(health.router, tags=["Health"])
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(cache.router, prefix="/cache", tags=["Semantic Cache Engine"])
api_router.include_router(trust.router, prefix="/trust", tags=["Trust & Verification"])
api_router.include_router(model_endpoints.router, prefix="/router", tags=["Adaptive Model Router"])
api_router.include_router(knowledge.router, prefix="/knowledge", tags=["RAG & Knowledge Base"])
api_router.include_router(security.router, prefix="/security", tags=["Security Center"])
api_router.include_router(freshness.router, prefix="/freshness", tags=["Knowledge Freshness"])
api_router.include_router(async_verify.router, prefix="/async-verify", tags=["Async Verification"])
api_router.include_router(cost.router, prefix="/cost", tags=["Cost & Eviction Management"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["Monitoring & Analytics"])
api_router.include_router(benchmark.router, prefix="/benchmark", tags=["3-Way Benchmark Runner"])
api_router.include_router(settings.router, prefix="/settings", tags=["System Settings & Configuration"])
api_router.include_router(tenants.router, prefix="/tenants", tags=["Tenant Workspaces"])
api_router.include_router(connect.router, tags=["Chatbot Integration"])
api_router.include_router(query.router, tags=["Query Pipeline"])
