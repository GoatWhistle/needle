from fastapi import APIRouter

from app.controller.analysis.router import router as analysis_router
from app.controller.assortment.router import router as assortment_router
from app.controller.browse_catalog import router as browse_router
from app.controller.family_variants import router as variants_router
from app.controller.health.router import router as health_router
from app.controller.search.evaluation import router as evaluation_router
from app.controller.search.router import router as search_router
from app.controller.speech.router import router as speech_router

api_router_v1 = APIRouter(prefix="/api/v1")
api_router_v1.include_router(health_router)
api_router_v1.include_router(variants_router)
api_router_v1.include_router(browse_router)

api_router_v1.include_router(search_router)
api_router_v1.include_router(evaluation_router)
api_router_v1.include_router(analysis_router)
api_router_v1.include_router(assortment_router)
api_router_v1.include_router(speech_router)
