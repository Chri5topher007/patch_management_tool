from pydantic import BaseModel
from typing import List, Dict, Optional
from datetime import datetime


class ComplianceTrendPoint(BaseModel):
    date: str
    score: float


class RecentActivity(BaseModel):
    action: str
    resource_type: str
    resource_name: Optional[str]
    user: Optional[str]
    timestamp: datetime


class DashboardSummary(BaseModel):
    # Assets
    total_assets: int
    online_assets: int
    offline_assets: int

    # Patches
    total_patches: int
    critical_missing: int
    patches_deployed_today: int
    patches_deployed_week: int

    # Vulnerabilities
    total_vulnerabilities: int
    critical_vulns: int
    high_vulns: int
    open_vulns: int

    # Deployments
    active_deployments: int
    pending_approvals: int
    deployments_this_month: int
    deployment_success_rate: float

    # Compliance
    avg_compliance_score: float
    assets_below_threshold: int
    compliance_trend: List[ComplianceTrendPoint]

    # Recent Activity
    recent_activity: List[RecentActivity]

    # Top risks
    top_vulnerable_assets: List[Dict]
    top_missing_patches: List[Dict]
