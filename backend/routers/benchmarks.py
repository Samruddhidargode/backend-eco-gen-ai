"""
Benchmarks API endpoints.

GET /v1/benchmarks - List all model benchmarks
GET /v1/benchmarks/{model_name} - Get specific model benchmark
GET /v1/benchmarks/compare - Compare multiple models
GET /v1/carbon-intensity - List carbon intensity by region
GET /v1/carbon-intensity/{zone} - Get specific zone intensity
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from typing import Optional, List
from pydantic import BaseModel
import logging

from backend.database import get_db
from backend.models.extended_models import ModelBenchmark
from backend.models.sql_models import CarbonIntensityStatic

router = APIRouter(prefix="/v1", tags=["benchmarks"])
logger = logging.getLogger(__name__)


# ============================================================================
# Response Models
# ============================================================================

class ModelBenchmarkResponse(BaseModel):
    model_name: str
    provider: str
    model_family: Optional[str] = None
    avg_power_watts: float
    efficiency_score: float
    cost_per_1k_tokens: Optional[float] = None
    tokens_per_second: Optional[float] = None
    memory_gb: Optional[float] = None
    is_active: bool = True
    metadata: Optional[dict] = None
    
    class Config:
        from_attributes = True


class CarbonIntensityResponse(BaseModel):
    zone: str
    country_name: Optional[str] = None
    avg_carbon_intensity_g_per_kwh: float
    renewable_percentage: Optional[float] = None
    data_source: Optional[str] = None
    
    class Config:
        from_attributes = True


class ModelComparisonResponse(BaseModel):
    models: List[ModelBenchmarkResponse]
    comparison: dict


# ============================================================================
# Model Benchmark Endpoints
# ============================================================================

@router.get("/benchmarks", response_model=List[ModelBenchmarkResponse])
async def list_benchmarks(
    provider: Optional[str] = Query(None, description="Filter by provider (openai, anthropic, google, etc.)"),
    model_family: Optional[str] = Query(None, description="Filter by model family"),
    min_efficiency: Optional[float] = Query(None, ge=0, le=1, description="Minimum efficiency score (0-1)"),
    sort_by: str = Query("efficiency_score", description="Sort by: efficiency_score, power_watts, cost, tokens_per_second"),
    limit: int = Query(50, le=100),
    db: Session = Depends(get_db)
):
    """
    List all AI model benchmarks with efficiency data.
    
    Returns power consumption, efficiency scores, cost per token, and performance metrics
    for various AI models. Use this data to choose more efficient models for your workloads.
    
    Query Parameters:
    - provider: Filter by model provider (openai, anthropic, google, meta, mistral, etc.)
    - model_family: Filter by model family (GPT-4, Claude 3, Llama 3.1, etc.)
    - min_efficiency: Only show models with efficiency score >= this value
    - sort_by: Sort results by efficiency_score, power_watts, cost, or tokens_per_second
    - limit: Maximum results to return (default 50, max 100)
    """
    query = db.query(ModelBenchmark).filter(ModelBenchmark.is_active == True)
    
    if provider:
        query = query.filter(ModelBenchmark.provider.ilike(f"%{provider}%"))
    
    if model_family:
        query = query.filter(ModelBenchmark.model_family.ilike(f"%{model_family}%"))
    
    if min_efficiency is not None:
        query = query.filter(ModelBenchmark.efficiency_score >= min_efficiency)
    
    # Sort
    if sort_by == "power_watts":
        query = query.order_by(ModelBenchmark.avg_power_watts)
    elif sort_by == "cost":
        query = query.order_by(ModelBenchmark.cost_per_1k_tokens)
    elif sort_by == "tokens_per_second":
        query = query.order_by(desc(ModelBenchmark.tokens_per_second))
    else:  # efficiency_score (default)
        query = query.order_by(desc(ModelBenchmark.efficiency_score))
    
    benchmarks = query.limit(limit).all()
    
    return [
        ModelBenchmarkResponse(
            model_name=b.model_name,
            provider=b.provider,
            model_family=b.model_family,
            avg_power_watts=float(b.avg_power_watts),
            efficiency_score=float(b.efficiency_score),
            cost_per_1k_tokens=float(b.cost_per_1k_tokens) if b.cost_per_1k_tokens else None,
            tokens_per_second=float(b.tokens_per_second) if b.tokens_per_second else None,
            memory_gb=float(b.memory_gb) if b.memory_gb else None,
            is_active=b.is_active,
            metadata=b.benchmark_metadata
        )
        for b in benchmarks
    ]


@router.get("/benchmarks/compare/models")
@router.get("/benchmarks/compare")
async def compare_models(
    models: str = Query(..., description="Comma-separated list of model names to compare"),
    db: Session = Depends(get_db)
):
    """
    Compare multiple AI models side-by-side.
    
    Query Parameters:
    - models: Comma-separated model names (e.g., "gpt-4,claude-3-opus,llama-3.1-70b")
    
    Returns detailed comparison including:
    - Individual model benchmarks
    - Relative efficiency comparisons
    - Cost comparisons
    - Recommendations
    """
    model_list = [m.strip() for m in models.split(",")]
    
    if len(model_list) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please provide at least 2 models to compare"
        )
    
    benchmarks = []
    for model_name in model_list:
        benchmark = db.query(ModelBenchmark).filter(
            ModelBenchmark.model_name.ilike(model_name)
        ).first()
        if benchmark:
            benchmarks.append(benchmark)
    
    if len(benchmarks) < 2:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Could not find enough models for comparison"
        )
    
    # Calculate comparison metrics
    avg_efficiency = sum(float(b.efficiency_score) for b in benchmarks) / len(benchmarks)
    avg_power = sum(float(b.avg_power_watts) for b in benchmarks) / len(benchmarks)
    
    most_efficient = max(benchmarks, key=lambda b: float(b.efficiency_score))
    least_power = min(benchmarks, key=lambda b: float(b.avg_power_watts))
    cheapest = min(
        [b for b in benchmarks if b.cost_per_1k_tokens],
        key=lambda b: float(b.cost_per_1k_tokens),
        default=None
    )
    
    model_responses = [
        ModelBenchmarkResponse(
            model_name=b.model_name,
            provider=b.provider,
            model_family=b.model_family,
            avg_power_watts=float(b.avg_power_watts),
            efficiency_score=float(b.efficiency_score),
            cost_per_1k_tokens=float(b.cost_per_1k_tokens) if b.cost_per_1k_tokens else None,
            tokens_per_second=float(b.tokens_per_second) if b.tokens_per_second else None,
            memory_gb=float(b.memory_gb) if b.memory_gb else None,
            is_active=b.is_active,
            metadata=b.benchmark_metadata
        )
        for b in benchmarks
    ]
    
    return {
        "models": model_responses,
        "comparison": {
            "average_efficiency": round(avg_efficiency, 3),
            "average_power_watts": round(avg_power, 2),
            "most_efficient": {
                "model": most_efficient.model_name,
                "efficiency_score": float(most_efficient.efficiency_score)
            },
            "lowest_power": {
                "model": least_power.model_name,
                "power_watts": float(least_power.avg_power_watts)
            },
            "cheapest": {
                "model": cheapest.model_name if cheapest else None,
                "cost_per_1k_tokens": float(cheapest.cost_per_1k_tokens) if cheapest else None
            } if cheapest else None,
            "recommendation": f"For best carbon efficiency, use {most_efficient.model_name} (efficiency: {float(most_efficient.efficiency_score):.2f})"
        }
    }


@router.get("/benchmarks/{model_name}", response_model=ModelBenchmarkResponse)
async def get_benchmark(
    model_name: str,
    db: Session = Depends(get_db)
):
    """
    Get detailed benchmark data for a specific model.
    
    Path Parameters:
    - model_name: The name of the model (e.g., gpt-4, claude-3-opus, llama-3.1-70b)
    """
    benchmark = db.query(ModelBenchmark).filter(
        ModelBenchmark.model_name.ilike(model_name)
    ).first()
    
    if not benchmark:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Model '{model_name}' not found in benchmarks"
        )
    
    return ModelBenchmarkResponse(
        model_name=benchmark.model_name,
        provider=benchmark.provider,
        model_family=benchmark.model_family,
        avg_power_watts=float(benchmark.avg_power_watts),
        efficiency_score=float(benchmark.efficiency_score),
        cost_per_1k_tokens=float(benchmark.cost_per_1k_tokens) if benchmark.cost_per_1k_tokens else None,
        tokens_per_second=float(benchmark.tokens_per_second) if benchmark.tokens_per_second else None,
        memory_gb=float(benchmark.memory_gb) if benchmark.memory_gb else None,
        is_active=benchmark.is_active,
        metadata=benchmark.benchmark_metadata
    )


# ============================================================================
# Carbon Intensity Endpoints
# ============================================================================

@router.get("/carbon-intensity", response_model=List[CarbonIntensityResponse])
async def list_carbon_intensity(
    sort_by: str = Query("intensity", description="Sort by: intensity (lowest first), renewable (highest first)"),
    limit: int = Query(50, le=200),
    db: Session = Depends(get_db)
):
    """
    List carbon intensity data for all regions/zones.
    
    Returns gCO2/kWh values for different grid regions, useful for
    choosing low-carbon regions for your AI workloads.
    
    Query Parameters:
    - sort_by: Sort by 'intensity' (lowest carbon first) or 'renewable' (highest renewable % first)
    - limit: Maximum results to return
    """
    query = db.query(CarbonIntensityStatic)
    
    if sort_by == "renewable":
        query = query.order_by(desc(CarbonIntensityStatic.renewable_percentage))
    else:  # intensity (default)
        query = query.order_by(CarbonIntensityStatic.avg_carbon_intensity_g_per_kwh)
    
    zones = query.limit(limit).all()
    
    return [
        CarbonIntensityResponse(
            zone=z.zone,
            country_name=z.country_name,
            avg_carbon_intensity_g_per_kwh=float(z.avg_carbon_intensity_g_per_kwh),
            renewable_percentage=float(z.renewable_percentage) if z.renewable_percentage else None,
            data_source=z.data_source
        )
        for z in zones
    ]


@router.get("/carbon-intensity/{zone}", response_model=CarbonIntensityResponse)
async def get_carbon_intensity(
    zone: str,
    db: Session = Depends(get_db)
):
    """
    Get carbon intensity for a specific zone/region.
    
    Path Parameters:
    - zone: Region code (e.g., us-east-1, eu-west-1, DE, FR, etc.)
    """
    intensity = db.query(CarbonIntensityStatic).filter(
        CarbonIntensityStatic.zone.ilike(zone)
    ).first()
    
    if not intensity:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Zone '{zone}' not found"
        )
    
    return CarbonIntensityResponse(
        zone=intensity.zone,
        country_name=intensity.country_name,
        avg_carbon_intensity_g_per_kwh=float(intensity.avg_carbon_intensity_g_per_kwh),
        renewable_percentage=float(intensity.renewable_percentage) if intensity.renewable_percentage else None,
        data_source=intensity.data_source
    )


@router.get("/carbon-intensity/compare/regions")
async def compare_regions(
    zones: str = Query(..., description="Comma-separated list of zone codes to compare"),
    db: Session = Depends(get_db)
):
    """
    Compare carbon intensity across multiple regions.
    
    Query Parameters:
    - zones: Comma-separated zone codes (e.g., "us-east-1,eu-west-1,eu-north-1")
    
    Returns comparison showing potential carbon savings by switching regions.
    """
    zone_list = [z.strip() for z in zones.split(",")]
    
    if len(zone_list) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please provide at least 2 zones to compare"
        )
    
    intensities = []
    for zone in zone_list:
        intensity = db.query(CarbonIntensityStatic).filter(
            CarbonIntensityStatic.zone.ilike(zone)
        ).first()
        if intensity:
            intensities.append(intensity)
    
    if len(intensities) < 2:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Could not find enough zones for comparison"
        )
    
    cleanest = min(intensities, key=lambda z: z.avg_carbon_intensity_g_per_kwh)
    dirtiest = max(intensities, key=lambda z: z.avg_carbon_intensity_g_per_kwh)
    
    potential_savings_pct = (
        (dirtiest.avg_carbon_intensity_g_per_kwh - cleanest.avg_carbon_intensity_g_per_kwh) 
        / dirtiest.avg_carbon_intensity_g_per_kwh * 100
    )
    
    return {
        "zones": [
            CarbonIntensityResponse(
                zone=z.zone,
                country_name=z.country_name,
                avg_carbon_intensity_g_per_kwh=float(z.avg_carbon_intensity_g_per_kwh),
                renewable_percentage=float(z.renewable_percentage) if z.renewable_percentage else None,
                data_source=z.data_source
            )
            for z in intensities
        ],
        "comparison": {
            "cleanest_zone": {
                "zone": cleanest.zone,
                "country": cleanest.country_name,
                "intensity": cleanest.avg_carbon_intensity_g_per_kwh
            },
            "highest_carbon_zone": {
                "zone": dirtiest.zone,
                "country": dirtiest.country_name,
                "intensity": dirtiest.avg_carbon_intensity_g_per_kwh
            },
            "potential_savings_pct": round(potential_savings_pct, 1),
            "recommendation": f"Switch from {dirtiest.zone} to {cleanest.zone} for {round(potential_savings_pct)}% carbon reduction"
        }
    }
