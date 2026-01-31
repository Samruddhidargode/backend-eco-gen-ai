"""
Recommendations Service.

Responsibilities:
- Analyze run emissions and generate recommendations
- Compare models for efficiency
- Compare regions for carbon intensity
- Calculate potential savings (emissions + cost)
- Generate annual projections
"""
import logging
from typing import Dict, List, Optional, Tuple
from decimal import Decimal
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import and_

from backend.models.sql_models import Run, Emission, Project
from backend.models.extended_models import ModelBenchmark, Recommendation
from backend.models.sql_models import CarbonIntensityStatic

logger = logging.getLogger(__name__)


class RecommendationsService:
    """Generate intelligent carbon reduction recommendations."""
    
    def __init__(self, db: Session):
        self.db = db
    
    async def generate_recommendations(self, run_id: str) -> Optional[Recommendation]:
        """
        Generate recommendations for a specific run.
        
        Args:
            run_id: UUID of the run
            
        Returns:
            Recommendation object with model/region suggestions
        """
        # Get run and emissions data
        run = self.db.query(Run).filter(Run.id == run_id).first()
        if not run:
            logger.error(f"Run {run_id} not found")
            return None
        
        emission = self.db.query(Emission).filter(Emission.run_id == run_id).first()
        if not emission:
            logger.warning(f"No emissions data for run {run_id}")
            return None
        
        # Extract current model and region from run metadata
        current_model = run.run_metadata.get('model', 'unknown') if run.run_metadata else 'unknown'
        current_region = run.run_metadata.get('region') or run.project.zone or 'DE'
        
        # Get current costs (estimate if not in metadata)
        current_cost = self._estimate_cost(
            emission.energy_total_kwh,
            current_model,
            current_region
        )
        
        # Generate model recommendations
        model_recs = await self._get_model_recommendations(
            current_model,
            emission.energy_total_kwh,
            current_region,
            current_cost
        )
        
        # Generate region recommendations
        region_recs = await self._get_region_recommendations(
            current_model,
            current_region,
            emission.energy_total_kwh,
            current_cost
        )
        
        # Generate combined recommendations (best combinations)
        combined_recs = await self._get_combined_recommendations(
            model_recs,
            region_recs,
            emission.emissions_total_g,
            current_cost
        )
        
        # Find best savings
        best_emissions_saving = self._find_best_saving(combined_recs, 'emissions_saving_g')
        best_cost_saving = self._find_best_saving(combined_recs, 'cost_saving_usd')
        
        # Calculate annual projections (assume similar usage pattern)
        annual_projections = self._calculate_annual_projections(
            run,
            emission.emissions_total_g,
            current_cost,
            best_emissions_saving
        )
        
        # Create recommendation record
        recommendation = Recommendation(
            run_id=run.id,
            project_id=run.project_id,
            current_model=current_model,
            current_region=current_region,
            current_emissions_g=float(emission.emissions_total_g),
            current_cost_usd=float(current_cost),
            model_recommendations=model_recs,
            region_recommendations=region_recs,
            combined_recommendations=combined_recs,
            best_emissions_saving_g=float(best_emissions_saving.get('saving_g', 0)),
            best_emissions_saving_pct=float(best_emissions_saving.get('saving_pct', 0)),
            best_cost_saving_usd=float(best_cost_saving.get('saving_usd', 0)),
            best_cost_saving_pct=float(best_cost_saving.get('saving_pct', 0)),
            **annual_projections,
            confidence_score=emission.confidence_score,
            expires_at=datetime.utcnow() + timedelta(days=7)
        )
        
        self.db.add(recommendation)
        self.db.commit()
        self.db.refresh(recommendation)
        
        logger.info(f"Generated recommendations for run {run_id}")
        return recommendation
    
    async def _get_model_recommendations(
        self,
        current_model: str,
        energy_kwh: Decimal,
        region: str,
        current_cost: Decimal
    ) -> List[Dict]:
        """Get alternative model recommendations."""
        recommendations = []
        
        # Get all active models
        models = self.db.query(ModelBenchmark).filter(
            ModelBenchmark.is_active == True,
            ModelBenchmark.model_name != current_model
        ).order_by(ModelBenchmark.efficiency_score.desc()).all()
        
        # Get carbon intensity for region
        carbon_intensity = await self._get_carbon_intensity(region)
        
        for model in models[:10]:  # Top 10 alternatives
            # Estimate energy with this model (based on efficiency difference)
            estimated_energy = self._estimate_energy_for_model(
                energy_kwh,
                current_model,
                model.model_name
            )
            
            # Calculate emissions
            estimated_emissions = float(estimated_energy) * carbon_intensity / 1000  # Convert to grams
            current_emissions = float(energy_kwh) * carbon_intensity / 1000
            
            # Calculate cost
            estimated_cost = self._estimate_cost(estimated_energy, model.model_name, region)
            
            # Calculate savings
            emissions_saving = current_emissions - estimated_emissions
            cost_saving = float(current_cost - estimated_cost)
            
            if emissions_saving > 0:  # Only recommend if it saves emissions
                recommendations.append({
                    'model': model.model_name,
                    'provider': model.provider,
                    'efficiency_score': float(model.efficiency_score),
                    'estimated_emissions_g': round(estimated_emissions, 2),
                    'emissions_saving_g': round(emissions_saving, 2),
                    'emissions_saving_pct': round((emissions_saving / current_emissions) * 100, 1),
                    'estimated_cost_usd': round(estimated_cost, 4),
                    'cost_saving_usd': round(cost_saving, 4),
                    'cost_saving_pct': round((cost_saving / float(current_cost)) * 100, 1) if current_cost > 0 else 0,
                    'power_watts': float(model.avg_power_watts),
                    'tokens_per_second': float(model.tokens_per_second) if model.tokens_per_second else None
                })
        
        return sorted(recommendations, key=lambda x: x['emissions_saving_pct'], reverse=True)
    
    async def _get_region_recommendations(
        self,
        model: str,
        current_region: str,
        energy_kwh: Decimal,
        current_cost: Decimal
    ) -> List[Dict]:
        """Get alternative region recommendations."""
        recommendations = []
        
        # Get all regions with carbon intensity
        regions = self.db.query(CarbonIntensityStatic).filter(
            CarbonIntensityStatic.zone != current_region
        ).order_by(CarbonIntensityStatic.carbon_intensity_g_per_kwh).all()
        
        current_carbon = await self._get_carbon_intensity(current_region)
        current_emissions = float(energy_kwh) * current_carbon / 1000
        
        for region in regions[:10]:  # Top 10 cleanest regions
            # Calculate emissions in this region
            estimated_emissions = float(energy_kwh) * region.carbon_intensity_g_per_kwh / 1000
            
            # Calculate savings
            emissions_saving = current_emissions - estimated_emissions
            
            if emissions_saving > 0:
                # Cost might vary by region (simplified - assume 10% variance)
                cost_factor = 1.0 + (region.carbon_intensity_g_per_kwh - current_carbon) / current_carbon * 0.1
                estimated_cost = float(current_cost) * cost_factor
                cost_saving = float(current_cost) - estimated_cost
                
                recommendations.append({
                    'region': region.zone,
                    'country': region.zone_name or region.zone,
                    'carbon_intensity': region.carbon_intensity_g_per_kwh,
                    'estimated_emissions_g': round(estimated_emissions, 2),
                    'emissions_saving_g': round(emissions_saving, 2),
                    'emissions_saving_pct': round((emissions_saving / current_emissions) * 100, 1),
                    'estimated_cost_usd': round(estimated_cost, 4),
                    'cost_saving_usd': round(cost_saving, 4),
                    'cost_saving_pct': round((cost_saving / float(current_cost)) * 100, 1) if current_cost > 0 else 0,
                    'carbon_source': region.source or 'static'
                })
        
        return sorted(recommendations, key=lambda x: x['emissions_saving_pct'], reverse=True)
    
    async def _get_combined_recommendations(
        self,
        model_recs: List[Dict],
        region_recs: List[Dict],
        current_emissions: Decimal,
        current_cost: Decimal
    ) -> List[Dict]:
        """Combine model and region recommendations for best options."""
        combined = []
        
        # Take top 3 models and top 3 regions
        top_models = model_recs[:3]
        top_regions = region_recs[:3]
        
        for model_rec in top_models:
            for region_rec in top_regions:
                # Combine savings (multiplicative effect)
                model_saving_pct = model_rec['emissions_saving_pct'] / 100
                region_saving_pct = region_rec['emissions_saving_pct'] / 100
                
                # Combined saving is not simply additive
                combined_saving_pct = (1 - (1 - model_saving_pct) * (1 - region_saving_pct)) * 100
                combined_emissions = float(current_emissions) * (1 - combined_saving_pct / 100)
                emissions_saving = float(current_emissions) - combined_emissions
                
                # Similar for cost
                combined_cost = model_rec['estimated_cost_usd'] * (region_rec['estimated_cost_usd'] / float(current_cost))
                cost_saving = float(current_cost) - combined_cost
                
                combined.append({
                    'model': model_rec['model'],
                    'provider': model_rec['provider'],
                    'region': region_rec['region'],
                    'country': region_rec['country'],
                    'estimated_emissions_g': round(combined_emissions, 2),
                    'emissions_saving_g': round(emissions_saving, 2),
                    'emissions_saving_pct': round(combined_saving_pct, 1),
                    'estimated_cost_usd': round(combined_cost, 4),
                    'cost_saving_usd': round(cost_saving, 4),
                    'cost_saving_pct': round((cost_saving / float(current_cost)) * 100, 1) if current_cost > 0 else 0,
                    'carbon_intensity': region_rec['carbon_intensity'],
                    'efficiency_score': model_rec['efficiency_score']
                })
        
        return sorted(combined, key=lambda x: x['emissions_saving_pct'], reverse=True)
    
    def _estimate_energy_for_model(
        self,
        current_energy: Decimal,
        current_model: str,
        target_model: str
    ) -> Decimal:
        """Estimate energy consumption if switching models."""
        # Get benchmarks for both models
        current_bench = self.db.query(ModelBenchmark).filter(
            ModelBenchmark.model_name == current_model
        ).first()
        
        target_bench = self.db.query(ModelBenchmark).filter(
            ModelBenchmark.model_name == target_model
        ).first()
        
        if not current_bench or not target_bench:
            # Fallback: assume similar energy
            return current_energy
        
        # Scale based on efficiency scores and power ratings
        efficiency_ratio = float(target_bench.efficiency_score) / float(current_bench.efficiency_score)
        power_ratio = float(target_bench.avg_power_watts) / float(current_bench.avg_power_watts)
        
        # Combined effect
        energy_ratio = power_ratio / efficiency_ratio
        
        return Decimal(float(current_energy) * energy_ratio)
    
    def _estimate_cost(self, energy_kwh: Decimal, model: str, region: str) -> Decimal:
        """Estimate USD cost for a run."""
        # Get model pricing
        model_bench = self.db.query(ModelBenchmark).filter(
            ModelBenchmark.model_name == model
        ).first()
        
        if model_bench and model_bench.cost_per_1k_tokens:
            # Rough estimate: 1 kWh ≈ 50k tokens (varies widely)
            tokens_estimate = float(energy_kwh) * 50000
            return Decimal(float(model_bench.cost_per_1k_tokens) * tokens_estimate / 1000)
        
        # Fallback: estimate from energy cost
        # Average electricity cost: $0.15/kWh
        energy_cost_per_kwh = 0.15
        return Decimal(float(energy_kwh) * energy_cost_per_kwh)
    
    async def _get_carbon_intensity(self, zone: str) -> float:
        """Get carbon intensity for a zone (g CO2/kWh)."""
        static_data = self.db.query(CarbonIntensityStatic).filter(
            CarbonIntensityStatic.zone == zone
        ).first()
        
        return static_data.carbon_intensity_g_per_kwh if static_data else 420.0  # Default to Germany
    
    def _find_best_saving(self, recommendations: List[Dict], key: str) -> Dict:
        """Find recommendation with best saving for a specific metric."""
        if not recommendations:
            return {'saving_g': 0, 'saving_pct': 0, 'saving_usd': 0}
        
        best = max(recommendations, key=lambda x: x.get(key, 0))
        return {
            'saving_g': best.get('emissions_saving_g', 0),
            'saving_pct': best.get('emissions_saving_pct', 0),
            'saving_usd': best.get('cost_saving_usd', 0),
            'model': best.get('model'),
            'region': best.get('region')
        }
    
    def _calculate_annual_projections(
        self,
        run: Run,
        emissions_g: Decimal,
        cost_usd: Decimal,
        best_saving: Dict
    ) -> Dict:
        """Calculate annual projections based on current usage."""
        # Estimate runs per year (based on recent activity)
        duration = run.ended_at - run.started_at if run.ended_at and run.started_at else timedelta(minutes=1)
        runs_per_day = (24 * 60) / (duration.total_seconds() / 60)  # Rough estimate
        runs_per_year = runs_per_day * 365
        
        # Cap at reasonable limits
        runs_per_year = min(runs_per_year, 100000)  # Max 100k runs/year
        
        annual_emissions = float(emissions_g) * runs_per_year / 1000  # Convert to kg
        annual_cost = float(cost_usd) * runs_per_year
        
        annual_savings = annual_emissions * (float(best_saving.get('saving_pct', 0)) / 100)
        annual_cost_savings = annual_cost * (float(best_saving.get('saving_pct', 0)) / 100)
        
        # Trees equivalent: 1 tree absorbs ~21kg CO2/year
        trees_equivalent = annual_savings / 21.0
        
        return {
            'annual_emissions_kg': round(annual_emissions, 2),
            'annual_savings_kg': round(annual_savings, 2),
            'annual_cost_usd': round(annual_cost, 2),
            'annual_savings_usd': round(annual_cost_savings, 2),
            'trees_equivalent': round(trees_equivalent, 2)
        }


# Singleton instance
recommendations_service = None

def get_recommendations_service(db: Session) -> RecommendationsService:
    """Get or create recommendations service instance."""
    return RecommendationsService(db)
