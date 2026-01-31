"""
Recommendations API endpoints.

GET /v1/recommendations/{run_id} - Get recommendations for a run
GET /v1/projects/{project_id}/recommendations/latest - Get latest recommendations
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from uuid import UUID
import logging

from backend.database import get_db
from backend.models.sql_models import Project, Run
from backend.models.extended_models import Recommendation
from backend.auth import verify_api_key
from backend.services.recommendations_service import get_recommendations_service

router = APIRouter(prefix="/v1", tags=["recommendations"])
logger = logging.getLogger(__name__)


@router.get("/recommendations")
async def get_project_recommendations(
    project_id: str = None,
    limit: int = 20,
    project: Project = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """
    Get recommendations for a project.
    
    Returns aggregated optimization suggestions based on past runs.
    
    Query Parameters:
    - project_id: Optional project ID (uses authenticated project if not specified)
    - limit: Maximum recommendations to return (default: 20)
    """
    target_project_id = project.id
    
    if project_id:
        try:
            target_project_id = UUID(project_id)
            if str(target_project_id) != str(project.id):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Not authorized to access this project"
                )
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid project_id format"
            )
    
    # Get recommendations for this project
    recommendations = db.query(Recommendation).filter(
        Recommendation.project_id == target_project_id
    ).order_by(Recommendation.created_at.desc()).limit(limit).all()
    
    if not recommendations:
        # Return general recommendations based on run data
        runs = db.query(Run).filter(Run.project_id == target_project_id).all()
        
        # Generate general recommendations
        general_recommendations = []
        
        if runs:
            # Analyze run metadata for patterns
            models_used = {}
            regions_used = {}
            
            for run in runs:
                if run.run_metadata:
                    model = run.run_metadata.get('model_name')
                    region = run.run_metadata.get('region')
                    if model:
                        models_used[model] = models_used.get(model, 0) + 1
                    if region:
                        regions_used[region] = regions_used.get(region, 0) + 1
            
            # Suggest efficient alternatives
            efficient_models = {
                'gpt-4': {'alternative': 'gpt-4-turbo', 'savings': '40%'},
                'gpt-4-turbo': {'alternative': 'gpt-3.5-turbo', 'savings': '60%'},
                'claude-3-opus': {'alternative': 'claude-3-sonnet', 'savings': '50%'},
                'claude-3-sonnet': {'alternative': 'claude-3-haiku', 'savings': '70%'},
            }
            
            for model, count in models_used.items():
                if model in efficient_models:
                    alt = efficient_models[model]
                    general_recommendations.append({
                        "type": "model_optimization",
                        "current": model,
                        "recommended": alt['alternative'],
                        "potential_savings": alt['savings'],
                        "occurrences": count,
                        "message": f"Switch from {model} to {alt['alternative']} for ~{alt['savings']} emissions reduction"
                    })
            
            # Region recommendations
            high_carbon_regions = {'us-east-1': 'us-west-2', 'eu-west-1': 'eu-north-1'}
            for region, count in regions_used.items():
                if region in high_carbon_regions:
                    general_recommendations.append({
                        "type": "region_optimization",
                        "current": region,
                        "recommended": high_carbon_regions[region],
                        "potential_savings": "20-30%",
                        "occurrences": count,
                        "message": f"Consider {high_carbon_regions[region]} for lower carbon intensity"
                    })
        
        return {
            "project_id": str(target_project_id),
            "total_recommendations": len(general_recommendations),
            "run_specific_recommendations": [],
            "general_recommendations": general_recommendations,
            "message": "General recommendations based on usage patterns. Complete more runs for detailed analysis."
        }
    
    # Format run-specific recommendations
    run_recommendations = []
    for rec in recommendations:
        run_recommendations.append({
            "id": str(rec.id),
            "run_id": str(rec.run_id),
            "current_model": rec.current_model,
            "current_region": rec.current_region,
            "current_emissions_g": float(rec.current_emissions_g),
            "best_savings": {
                "emissions_saving_pct": float(rec.best_emissions_saving_pct),
                "annual_savings_kg": float(rec.annual_savings_kg),
                "trees_equivalent": float(rec.trees_equivalent)
            },
            "top_recommendation": rec.combined_recommendations[0] if rec.combined_recommendations else None,
            "created_at": rec.created_at.isoformat()
        })
    
    # Calculate summary stats
    total_annual_savings_kg = sum(float(rec.annual_savings_kg or 0) for rec in recommendations)
    avg_saving_pct = sum(float(rec.best_emissions_saving_pct) for rec in recommendations) / len(recommendations)
    
    return {
        "project_id": str(target_project_id),
        "total_recommendations": len(recommendations),
        "summary": {
            "total_potential_annual_savings_kg": round(total_annual_savings_kg, 2),
            "avg_emissions_saving_pct": round(avg_saving_pct, 1)
        },
        "run_specific_recommendations": run_recommendations,
        "general_recommendations": []
    }


@router.get("/runs/{run_id}/recommendations")
async def get_run_recommendations(
    run_id: UUID,
    regenerate: bool = False,
    project: Project = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """
    Get carbon reduction recommendations for a completed run.
    
    Analyzes the run's emissions and suggests:
    - Alternative AI models with better efficiency
    - Alternative regions with lower carbon intensity
    - Combined optimizations for maximum savings
    - Annual projections and equivalents (trees, cost, etc.)
    
    Query Parameters:
    - regenerate: Force regenerate recommendations (default: false)
    
    Returns:
    ```json
    {
        "run_id": "uuid",
        "current_model": "gpt-4",
        "current_region": "DE",
        "current_emissions_g": 2.3,
        "current_cost_usd": 0.015,
        "model_recommendations": [
            {
                "model": "claude-3-haiku",
                "provider": "anthropic",
                "emissions_saving_g": 1.2,
                "emissions_saving_pct": 52.0,
                "cost_saving_usd": 0.008
            }
        ],
        "region_recommendations": [...],
        "combined_recommendations": [...],
        "best_option": {
            "model": "llama-3-8b",
            "region": "FR",
            "emissions_saving_pct": 85.0,
            "annual_savings_kg": 45.2,
            "trees_equivalent": 2.15
        }
    }
    ```
    """
    # Verify run belongs to this project
    run = db.query(Run).filter(
        Run.id == run_id,
        Run.project_id == project.id
    ).first()
    
    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Run not found or doesn't belong to this project"
        )
    
    # Check if recommendations already exist
    existing_rec = None
    if not regenerate:
        existing_rec = db.query(Recommendation).filter(
            Recommendation.run_id == run_id
        ).first()
    
    if existing_rec and not regenerate:
        recommendations = existing_rec
    else:
        # Generate new recommendations
        try:
            rec_service = get_recommendations_service(db)
            recommendations = await rec_service.generate_recommendations(str(run_id))
            
            if not recommendations:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to generate recommendations"
                )
        except Exception as e:
            logger.error(f"Error generating recommendations for run {run_id}: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to generate recommendations: {str(e)}"
            )
    
    # Format response
    response = {
        "id": str(recommendations.id),
        "run_id": str(recommendations.run_id),
        "project_id": str(recommendations.project_id),
        "current_model": recommendations.current_model,
        "current_region": recommendations.current_region,
        "current_emissions_g": float(recommendations.current_emissions_g),
        "current_cost_usd": float(recommendations.current_cost_usd),
        "model_recommendations": recommendations.model_recommendations[:5],  # Top 5
        "region_recommendations": recommendations.region_recommendations[:5],
        "combined_recommendations": recommendations.combined_recommendations[:5],
        "best_savings": {
            "emissions": {
                "saving_g": float(recommendations.best_emissions_saving_g),
                "saving_pct": float(recommendations.best_emissions_saving_pct)
            },
            "cost": {
                "saving_usd": float(recommendations.best_cost_saving_usd),
                "saving_pct": float(recommendations.best_cost_saving_pct)
            }
        },
        "annual_projections": {
            "emissions_kg": float(recommendations.annual_emissions_kg),
            "savings_kg": float(recommendations.annual_savings_kg),
            "cost_usd": float(recommendations.annual_cost_usd),
            "savings_usd": float(recommendations.annual_savings_usd),
            "trees_equivalent": float(recommendations.trees_equivalent)
        },
        "confidence_score": float(recommendations.confidence_score),
        "created_at": recommendations.created_at.isoformat(),
        "expires_at": recommendations.expires_at.isoformat() if recommendations.expires_at else None
    }
    
    return response


@router.get("/projects/{project_id}/recommendations/latest")
async def get_latest_project_recommendations(
    project_id: UUID,
    limit: int = 10,
    project: Project = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """
    Get latest recommendations for all runs in a project.
    
    Useful for dashboard overview showing optimization opportunities.
    
    Query Parameters:
    - limit: Maximum number of recommendations to return (default: 10)
    """
    if str(project_id) != str(project.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this project"
        )
    
    recommendations = db.query(Recommendation).filter(
        Recommendation.project_id == project_id
    ).order_by(Recommendation.created_at.desc()).limit(limit).all()
    
    return {
        "project_id": str(project_id),
        "count": len(recommendations),
        "recommendations": [
            {
                "id": str(rec.id),
                "run_id": str(rec.run_id),
                "current_model": rec.current_model,
                "current_region": rec.current_region,
                "current_emissions_g": float(rec.current_emissions_g),
                "best_emissions_saving_pct": float(rec.best_emissions_saving_pct),
                "annual_savings_kg": float(rec.annual_savings_kg),
                "trees_equivalent": float(rec.trees_equivalent),
                "top_recommendation": rec.combined_recommendations[0] if rec.combined_recommendations else None,
                "created_at": rec.created_at.isoformat()
            }
            for rec in recommendations
        ]
    }


@router.get("/recommendations/summary")
async def get_recommendations_summary(
    project: Project = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """
    Get aggregated recommendations summary for all project runs.
    
    Shows total potential savings across all recommendations.
    """
    recommendations = db.query(Recommendation).filter(
        Recommendation.project_id == project.id
    ).all()
    
    if not recommendations:
        return {
            "project_id": str(project.id),
            "total_recommendations": 0,
            "message": "No recommendations generated yet. Complete some runs to get optimization suggestions."
        }
    
    total_potential_savings_kg = sum(float(rec.annual_savings_kg or 0) for rec in recommendations)
    total_cost_savings = sum(float(rec.annual_savings_usd or 0) for rec in recommendations)
    total_trees = sum(float(rec.trees_equivalent or 0) for rec in recommendations)
    
    # Find most common recommendations
    model_counts = {}
    region_counts = {}
    
    for rec in recommendations:
        if rec.combined_recommendations:
            top_rec = rec.combined_recommendations[0]
            model = top_rec.get('model')
            region = top_rec.get('region')
            
            if model:
                model_counts[model] = model_counts.get(model, 0) + 1
            if region:
                region_counts[region] = region_counts.get(region, 0) + 1
    
    most_recommended_model = max(model_counts.items(), key=lambda x: x[1])[0] if model_counts else None
    most_recommended_region = max(region_counts.items(), key=lambda x: x[1])[0] if region_counts else None
    
    return {
        "project_id": str(project.id),
        "total_recommendations": len(recommendations),
        "potential_annual_savings": {
            "emissions_kg": round(total_potential_savings_kg, 2),
            "cost_usd": round(total_cost_savings, 2),
            "trees_equivalent": round(total_trees, 2)
        },
        "top_recommendations": {
            "model": most_recommended_model,
            "region": most_recommended_region
        },
        "avg_potential_saving_pct": round(
            sum(float(rec.best_emissions_saving_pct) for rec in recommendations) / len(recommendations),
            1
        )
    }
