"""
Emissions computation service.

Responsibilities:
- Multiply energy (kWh) by carbon intensity (gCO2/kWh)
- Produce total and component-level emissions
- Orchestrate energy, carbon intensity, and confidence services
- Store computed emissions in database
"""
from sqlalchemy.orm import Session
from typing import Dict
from uuid import UUID
from datetime import datetime
import logging

from backend.models.sql_models import Run, Emission, Project
from backend.models.timeseries_models import RawMetric
from backend.services.energy_service import EnergyService
from backend.services.carbon_intensity_service import carbon_intensity_service
from backend.services.confidence_service import confidence_service

logger = logging.getLogger(__name__)


class EmissionsService:
    """Service for computing carbon emissions."""
    
    def __init__(self):
        self.energy_service = EnergyService()
    
    async def compute_emissions_for_run(
        self,
        db: Session,
        run_id: UUID
    ) -> Emission:
        """
        Compute complete emissions for a run.
        
        Steps:
        1. Get run details and project zone
        2. Compute energy breakdown
        3. Fetch carbon intensity
        4. Calculate emissions
        5. Compute confidence scores
        6. Store results
        
        Args:
            db: Database session
            run_id: Run identifier
            
        Returns:
            Emission object with all computed values
        """
        logger.info(f"Computing emissions for run {run_id}")
        
        # Get run and project
        run = db.query(Run).filter(Run.id == run_id).first()
        if not run:
            raise ValueError(f"Run {run_id} not found")
        
        project = db.query(Project).filter(Project.id == run.project_id).first()
        zone = project.zone if project else "DE"
        
        # Step 1: Compute energy
        energy_data = self.energy_service.compute_run_energy(db, run_id)
        
        if energy_data['sample_count'] == 0:
            logger.warning(f"No metrics found for run {run_id}")
            return self._create_zero_emission(db, run_id, zone)
        
        # Step 2: Get carbon intensity
        # Use run start time for carbon intensity lookup
        timestamp = run.started_at or datetime.now()
        carbon_data = await carbon_intensity_service.get_carbon_intensity(
            db, zone, timestamp
        )
        
        carbon_intensity = carbon_data['carbon_intensity_g_per_kwh']
        
        # Step 3: Calculate emissions
        # Emissions (gCO2) = Energy (kWh) × Carbon Intensity (gCO2/kWh)
        emissions_cpu_g = energy_data['energy_cpu_kwh'] * carbon_intensity
        emissions_gpu_g = energy_data['energy_gpu_kwh'] * carbon_intensity
        emissions_ram_g = energy_data['energy_ram_kwh'] * carbon_intensity
        emissions_total_g = emissions_cpu_g + emissions_gpu_g + emissions_ram_g
        
        # Step 4: Compute confidence
        confidence_scores = self._compute_confidence_for_run(db, run_id)
        
        # Step 5: Create or update emission record
        emission = db.query(Emission).filter(Emission.run_id == run_id).first()
        
        if not emission:
            emission = Emission(run_id=run_id)
            db.add(emission)
        
        # Update values
        emission.energy_cpu_kwh = energy_data['energy_cpu_kwh']
        emission.energy_gpu_kwh = energy_data['energy_gpu_kwh']
        emission.energy_ram_kwh = energy_data['energy_ram_kwh']
        emission.energy_total_kwh = energy_data['energy_total_kwh']
        
        emission.emissions_cpu_g = round(emissions_cpu_g, 2)
        emission.emissions_gpu_g = round(emissions_gpu_g, 2)
        emission.emissions_ram_g = round(emissions_ram_g, 2)
        emission.emissions_total_g = round(emissions_total_g, 2)
        
        emission.carbon_intensity_g_per_kwh = carbon_intensity
        emission.carbon_source = carbon_data['source']
        emission.zone = zone
        
        emission.confidence_score = confidence_scores['confidence_score']
        emission.confidence_cpu = confidence_scores['confidence_cpu']
        emission.confidence_gpu = confidence_scores['confidence_gpu']
        emission.confidence_ram = confidence_scores['confidence_ram']
        
        emission.model_version = "v1.0"
        emission.computation_method = "energy_integration"
        emission.computed_at = datetime.now()
        
        db.commit()
        db.refresh(emission)
        
        logger.info(
            f"Computed emissions for run {run_id}: "
            f"{emission.emissions_total_g:.2f}g CO2 "
            f"(confidence: {emission.confidence_score:.2f})"
        )
        
        return emission
    
    def _compute_confidence_for_run(
        self,
        db: Session,
        run_id: UUID
    ) -> Dict[str, float]:
        """
        Compute confidence scores based on measurement methods used.
        
        Analyzes the methods used in raw metrics to determine confidence.
        """
        # Get a sample of metrics to determine methods
        sample = db.query(RawMetric).filter(
            RawMetric.run_id == run_id
        ).first()
        
        if not sample:
            # Default low confidence
            return {
                'confidence_cpu': 0.40,
                'confidence_gpu': 0.40,
                'confidence_ram': 0.60,
                'confidence_score': 0.45
            }
        
        cpu_method = sample.cpu_method or 'heuristic'
        gpu_method = sample.gpu_method if sample.gpu_power_w else None
        
        # Check for calibration (would need hardware_signature lookup)
        has_calibration = False  # TODO: Implement calibration lookup
        
        return confidence_service.compute_confidence(
            cpu_method=cpu_method,
            gpu_method=gpu_method,
            has_calibration=has_calibration
        )
    
    def _create_zero_emission(
        self,
        db: Session,
        run_id: UUID,
        zone: str
    ) -> Emission:
        """Create a zero-emission record for runs with no metrics."""
        emission = Emission(
            run_id=run_id,
            energy_cpu_kwh=0.0,
            energy_gpu_kwh=0.0,
            energy_ram_kwh=0.0,
            energy_total_kwh=0.0,
            emissions_cpu_g=0.0,
            emissions_gpu_g=0.0,
            emissions_ram_g=0.0,
            emissions_total_g=0.0,
            carbon_intensity_g_per_kwh=0.0,
            carbon_source='none',
            zone=zone,
            confidence_score=0.0,
            confidence_cpu=0.0,
            confidence_gpu=0.0,
            confidence_ram=0.0,
            model_version='v1.0',
            computation_method='zero_metrics'
        )
        db.add(emission)
        db.commit()
        db.refresh(emission)
        return emission
    
    def compute_relatable_metrics(self, emissions_g: float) -> Dict[str, float]:
        """
        Convert emissions to relatable equivalents.
        
        Makes carbon data meaningful to non-technical audiences.
        
        Args:
            emissions_g: Total emissions in grams CO2
            
        Returns:
            Dictionary with relatable metrics:
            - trees_planted: Equivalent trees needed
            - km_driven: Equivalent car kilometers
            - homes_monthly: Equivalent homes' monthly energy
        """
        emissions_kg = emissions_g / 1000.0
        
        # Conversion factors (approximate 2025 values)
        # 1 tree absorbs ~21 kg CO2/year
        trees_per_year = emissions_kg / 21.0
        trees_planted = int(trees_per_year * 365)  # Daily equivalent
        
        # Average car emits ~120g CO2/km
        km_driven = emissions_kg / 0.120
        
        # Average home uses ~900 kWh/month with ~400g CO2/kWh
        # = 360 kg CO2/month
        homes_monthly = emissions_kg / 360.0
        
        return {
            'trees_planted': trees_planted,
            'km_driven': round(km_driven, 1),
            'homes_monthly': round(homes_monthly, 3)
        }


# Global instance
emissions_service = EmissionsService()
