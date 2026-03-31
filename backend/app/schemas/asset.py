from pydantic import BaseModel, IPvAnyAddress
from typing import Optional, List, Dict, Any
from datetime import datetime
import uuid
from app.models.asset import OSType, AssetStatus


class AssetTagOut(BaseModel):
    key: str
    value: str
    model_config = {"from_attributes": True}


class AssetSoftwareOut(BaseModel):
    id: uuid.UUID
    name: str
    version: Optional[str]
    vendor: Optional[str]
    install_date: Optional[datetime]
    model_config = {"from_attributes": True}


class AssetBase(BaseModel):
    hostname: str
    ip_address: str
    mac_address: Optional[str] = None
    fqdn: Optional[str] = None
    os_type: OSType = OSType.UNKNOWN
    os_name: Optional[str] = None
    os_version: Optional[str] = None
    os_build: Optional[str] = None
    architecture: Optional[str] = None
    cpu: Optional[str] = None
    ram_gb: Optional[float] = None
    disk_gb: Optional[float] = None
    department: Optional[str] = None
    location: Optional[str] = None
    owner: Optional[str] = None
    environment: Optional[str] = None
    criticality: str = "medium"


class AssetCreate(AssetBase):
    tags: Optional[List[Dict[str, str]]] = []


class AssetUpdate(BaseModel):
    hostname: Optional[str] = None
    ip_address: Optional[str] = None
    os_name: Optional[str] = None
    os_version: Optional[str] = None
    department: Optional[str] = None
    location: Optional[str] = None
    owner: Optional[str] = None
    environment: Optional[str] = None
    criticality: Optional[str] = None
    status: Optional[AssetStatus] = None


class AssetOut(AssetBase):
    id: uuid.UUID
    agent_version: Optional[str]
    agent_installed: bool
    status: AssetStatus
    last_seen: Optional[datetime]
    last_scanned: Optional[datetime]
    compliance_score: float
    risk_score: float
    tags: List[AssetTagOut] = []
    created_at: datetime
    model_config = {"from_attributes": True}


class AssetDetailOut(AssetOut):
    software: List[AssetSoftwareOut] = []
    mac_address: Optional[str]
    fqdn: Optional[str]
    extra_data: Optional[Dict[str, Any]]


class AssetStatsOut(BaseModel):
    total: int
    online: int
    offline: int
    by_os: Dict[str, int]
    by_criticality: Dict[str, int]
    avg_compliance_score: float
    avg_risk_score: float
