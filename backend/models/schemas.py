"""
Pydantic schemas for request/response validation.

These schemas define the data structures for API endpoints.
"""
from pydantic import BaseModel, Field, validator
from typing import Optional, Dict, Any, List
from datetime import datetime
from uuid import UUID


# ========================================
# TELEMETRY SCHEMAS (SDK -> Backend)
# ========================================

class CPUMetrics(BaseModel):
    """CPU telemetry data."""
    utilization: float = Field(..., ge=0.0, le=1.0, description="CPU utilization (0.0 to 1.0)")
    power_w: float = Field(..., ge=0.0, description="CPU power in watts")
    method: str = Field(..., description="Measurement method: rapl, tdp, heuristic")


class GPUMetrics(BaseModel):
    """GPU telemetry data."""
    power_w: float = Field(..., ge=0.0, description="GPU power in watts")
    utilization: float = Field(..., ge=0.0, le=1.0, description="GPU utilization (0.0 to 1.0)")
    method: str = Field(..., description="Measurement method: nvml, heuristic")
    memory_used_mb: Optional[float] = Field(None, ge=0.0, description="GPU memory used in MB")


class RAMMetrics(BaseModel):
    """RAM telemetry data."""
    power_w: float = Field(..., ge=0.0, description="RAM power in watts")
    memory_gb: float = Field(..., ge=0.0, description="RAM installed in GB")


class TelemetryEvent(BaseModel):
    """Single telemetry measurement event."""
    timestamp: datetime
    run_id: UUID
    host_id: Optional[UUID] = None
    
    cpu: Optional[CPUMetrics] = None
    gpu: Optional[GPUMetrics] = None
    ram: Optional[RAMMetrics] = None
    
    sdk_version: Optional[str] = "1.0.0"


class TelemetryBatch(BaseModel):
    """Batch of telemetry events from SDK."""
    events: List[TelemetryEvent] = Field(..., min_items=1, max_items=1000)


# ========================================
# RUN SCHEMAS
# ========================================

class RunCreate(BaseModel):
    """Create a new run."""
    name: Optional[str] = None
    host_id: Optional[UUID] = None
    run_metadata: Optional[Dict[str, Any]] = None
    
    # AI Model specific fields (for automatic emissions calculation)
    project_id: Optional[UUID] = None
    model_name: Optional[str] = None
    provider: Optional[str] = None
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    request_type: Optional[str] = "chat"  # chat, completion, embedding, image
    region: Optional[str] = None


class RunUpdate(BaseModel):
    """Update run status."""
    status: str = Field(..., pattern="^(running|completed|failed)$")
    ended_at: Optional[datetime] = None
    run_metadata: Optional[Dict[str, Any]] = None


class RunResponse(BaseModel):
    """Run response data."""
    id: UUID
    project_id: UUID
    name: Optional[str]
    status: str
    started_at: datetime
    ended_at: Optional[datetime]
    run_metadata: Optional[Dict[str, Any]]
    created_at: datetime
    
    class Config:
        from_attributes = True


# ========================================
# EMISSION SCHEMAS
# ========================================

class EmissionResponse(BaseModel):
    """Computed emissions for a run."""
    id: UUID
    run_id: UUID
    
    # Energy
    energy_cpu_kwh: float
    energy_gpu_kwh: float
    energy_ram_kwh: float
    energy_total_kwh: float
    
    # Emissions
    emissions_cpu_g: float
    emissions_gpu_g: float
    emissions_ram_g: float
    emissions_total_g: float
    
    # Carbon intensity
    carbon_intensity_g_per_kwh: Optional[float]
    carbon_source: Optional[str]
    zone: Optional[str]
    
    # Confidence
    confidence_score: Optional[float]
    confidence_cpu: Optional[float]
    confidence_gpu: Optional[float]
    confidence_ram: Optional[float]
    
    # Metadata
    model_version: Optional[str]
    computation_method: Optional[str]
    computed_at: datetime
    
    class Config:
        from_attributes = True


class RunWithEmissions(BaseModel):
    """Run data with computed emissions."""
    run: RunResponse
    emissions: Optional[EmissionResponse] = None


# ========================================
# PROJECT SCHEMAS
# ========================================

class ProjectCreate(BaseModel):
    """Create a new project."""
    organization_id: UUID
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    business_unit: Optional[str] = None
    zone: str = Field(default="DE", pattern="^[A-Z]{2}(-[A-Z]{2})?$")


class ProjectResponse(BaseModel):
    """Project response data."""
    id: UUID
    organization_id: UUID
    name: str
    description: Optional[str]
    business_unit: Optional[str]
    zone: str
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class ProjectSummary(BaseModel):
    """Project with aggregated emissions data."""
    project: ProjectResponse
    total_runs: int
    total_energy_kwh: float
    total_emissions_g: float
    avg_confidence: Optional[float]
    last_run_at: Optional[datetime]


# ========================================
# AUTHENTICATION SCHEMAS
# ========================================

class APIKeyCreate(BaseModel):
    """Create a new API key."""
    project_id: UUID
    name: str = Field(..., min_length=1, max_length=255)


class APIKeyResponse(BaseModel):
    """API key response (includes plaintext key only once)."""
    id: UUID
    project_id: UUID
    key: str  # Only returned on creation
    key_prefix: str
    name: str
    created_at: datetime
    
    class Config:
        from_attributes = True


# ========================================
# DASHBOARD SCHEMAS
# ========================================

class EmissionsTrend(BaseModel):
    """Time-series emissions data for charts."""
    timestamp: datetime
    emissions_g: float
    confidence: Optional[float]


class ComponentBreakdown(BaseModel):
    """Breakdown by CPU/GPU/RAM."""
    cpu_emissions_g: float
    gpu_emissions_g: float
    ram_emissions_g: float
    
    cpu_confidence: Optional[float]
    gpu_confidence: Optional[float]
    ram_confidence: Optional[float]


class DashboardSummary(BaseModel):
    """High-level dashboard metrics."""
    total_emissions_kg: float
    total_energy_kwh: float
    total_runs: int
    active_projects: int
    avg_confidence: Optional[float]
    
    # Relatable metrics
    equivalent_trees_planted: int
    equivalent_km_driven: float
    equivalent_homes_monthly: float
    
    # Trends
    emissions_trend: List[EmissionsTrend]
    component_breakdown: ComponentBreakdown


# ========================================
# ERROR SCHEMAS
# ========================================

class ErrorResponse(BaseModel):
    """Standard error response."""
    error: str
    detail: Optional[str] = None
    code: Optional[str] = None
