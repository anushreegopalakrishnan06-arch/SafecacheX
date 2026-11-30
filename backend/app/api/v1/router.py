from fastapi import APIRouter
from app.api.v1.endpoints import health, auth, query, cache, trust, router as model_endpoints, knowledge

api_router = APIRouter()

api_router.include_router(health.router, tags=["Health"])
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(cache.router, prefix="/cache", tags=["Semantic Cache Engine"])
api_router.include_router(trust.router, prefix="/trust", tags=["Trust & Verification"])
api_router.include_router(model_endpoints.router, prefix="/router", tags=["Adaptive Model Router"])
api_router.include_router(knowledge.router, prefix="/knowledge", tags=["RAG & Knowledge Base"])
api_router.include_router(query.router, tags=["Query Pipeline"])
