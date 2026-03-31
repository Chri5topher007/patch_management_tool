from fastapi import APIRouter
from app.api.v1 import auth, users, assets, patches, vulnerabilities, deployments, dashboard, reports, audit

router = APIRouter()

router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
router.include_router(users.router, prefix="/users", tags=["Users"])
router.include_router(assets.router, prefix="/assets", tags=["Assets"])
router.include_router(patches.router, prefix="/patches", tags=["Patches"])
router.include_router(vulnerabilities.router, prefix="/vulnerabilities", tags=["Vulnerabilities"])
router.include_router(deployments.router, prefix="/deployments", tags=["Deployments"])
router.include_router(dashboard.router, prefix="/dashboard", tags=["Dashboard"])
router.include_router(reports.router, prefix="/reports", tags=["Reports"])
router.include_router(audit.router, prefix="/audit", tags=["Audit"])
