from fastapi import APIRouter, Depends
from app.services.gateway.auth_service import require_admin_access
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
_admin_deps = [Depends(require_admin_access)]

api_router.include_router(health.router, tags=["Health"])
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(cache.router, prefix="/cache", tags=["Semantic Cache Engine"], dependencies=_admin_deps)
api_router.include_router(trust.router, prefix="/trust", tags=["Trust & Verification"], dependencies=_admin_deps)
api_router.include_router(model_endpoints.router, prefix="/router", tags=["Adaptive Model Router"], dependencies=_admin_deps)
api_router.include_router(knowledge.router, prefix="/knowledge", tags=["RAG & Knowledge Base"])
api_router.include_router(security.router, prefix="/security", tags=["Security Center"], dependencies=_admin_deps)
api_router.include_router(freshness.router, prefix="/freshness", tags=["Knowledge Freshness"], dependencies=_admin_deps)
api_router.include_router(async_verify.router, prefix="/async-verify", tags=["Async Verification"], dependencies=_admin_deps)
api_router.include_router(cost.router, prefix="/cost", tags=["Cost & Eviction Management"], dependencies=_admin_deps)
api_router.include_router(analytics.router, prefix="/analytics", tags=["Monitoring & Analytics"], dependencies=_admin_deps)
api_router.include_router(benchmark.router, prefix="/benchmark", tags=["3-Way Benchmark Runner"], dependencies=_admin_deps)
api_router.include_router(settings.router, prefix="/settings", tags=["System Settings & Configuration"], dependencies=_admin_deps)
api_router.include_router(tenants.router, prefix="/tenants", tags=["Tenant Workspaces"], dependencies=_admin_deps)
api_router.include_router(connect.admin_router, tags=["Chatbot Integration Admin"], dependencies=_admin_deps)
api_router.include_router(connect.router, tags=["Chatbot Integration"])
api_router.include_router(query.router, tags=["Query Pipeline"])
