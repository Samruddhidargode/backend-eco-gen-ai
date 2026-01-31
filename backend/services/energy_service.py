"""
Energy computation service.

Responsibilities:
- Integrate power over time to compute energy (kWh)
- Separate calculations for CPU, GPU, RAM
- Operate on stored raw telemetry events
- NO carbon logic here - only energy calculation
"""
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Dict, Tuple
from uuid import UUID
from datetime import datetime

from backend.models.timeseries_models import RawMetric


class EnergyService:
    """Service for computing energy consumption from power measurements."""
    
    @staticmethod
    def compute_run_energy(db: Session, run_id: UUID) -> Dict[str, float]:
        """
        Compute total energy for a run by integrating power over time.
        
        Energy (kWh) = Σ(Power (W) × Δt (hours))
        
        Args:
            db: Database session
            run_id: Run identifier
            
        Returns:
            Dictionary with energy breakdown:
            {
                'energy_cpu_kwh': float,
                'energy_gpu_kwh': float,
                'energy_ram_kwh': float,
                'energy_total_kwh': float,
                'sample_count': int,
                'duration_seconds': float
            }
        """
        # Get all metrics for this run, ordered by timestamp
        metrics = db.query(RawMetric).filter(
            RawMetric.run_id == run_id
        ).order_by(RawMetric.timestamp).all()
        
        if not metrics:
            return {
                'energy_cpu_kwh': 0.0,
                'energy_gpu_kwh': 0.0,
                'energy_ram_kwh': 0.0,
                'energy_total_kwh': 0.0,
                'sample_count': 0,
                'duration_seconds': 0.0
            }
        
        # Initialize accumulators
        energy_cpu_wh = 0.0
        energy_gpu_wh = 0.0
        energy_ram_wh = 0.0
        
        # Trapezoidal integration
        for i in range(len(metrics) - 1):
            current = metrics[i]
            next_metric = metrics[i + 1]
            
            # Time delta in hours
            delta_t = (next_metric.timestamp - current.timestamp).total_seconds() / 3600.0
            
            # Average power between samples (trapezoidal rule)
            avg_cpu_power = (
                (current.cpu_power_w or 0.0) + (next_metric.cpu_power_w or 0.0)
            ) / 2.0
            
            avg_gpu_power = (
                (current.gpu_power_w or 0.0) + (next_metric.gpu_power_w or 0.0)
            ) / 2.0
            
            avg_ram_power = (
                (current.ram_power_w or 0.0) + (next_metric.ram_power_w or 0.0)
            ) / 2.0
            
            # Integrate: E = P × Δt
            energy_cpu_wh += avg_cpu_power * delta_t
            energy_gpu_wh += avg_gpu_power * delta_t
            energy_ram_wh += avg_ram_power * delta_t
        
        # Convert Wh to kWh
        energy_cpu_kwh = energy_cpu_wh / 1000.0
        energy_gpu_kwh = energy_gpu_wh / 1000.0
        energy_ram_kwh = energy_ram_wh / 1000.0
        energy_total_kwh = energy_cpu_kwh + energy_gpu_kwh + energy_ram_kwh
        
        # Calculate duration
        duration_seconds = (metrics[-1].timestamp - metrics[0].timestamp).total_seconds()
        
        return {
            'energy_cpu_kwh': round(energy_cpu_kwh, 6),
            'energy_gpu_kwh': round(energy_gpu_kwh, 6),
            'energy_ram_kwh': round(energy_ram_kwh, 6),
            'energy_total_kwh': round(energy_total_kwh, 6),
            'sample_count': len(metrics),
            'duration_seconds': duration_seconds
        }
    
    @staticmethod
    def get_average_power(db: Session, run_id: UUID) -> Dict[str, float]:
        """
        Get average power consumption for a run.
        
        Useful for debugging and validation.
        """
        result = db.query(
            func.avg(RawMetric.cpu_power_w).label('avg_cpu_w'),
            func.avg(RawMetric.gpu_power_w).label('avg_gpu_w'),
            func.avg(RawMetric.ram_power_w).label('avg_ram_w'),
            func.count().label('sample_count')
        ).filter(
            RawMetric.run_id == run_id
        ).first()
        
        return {
            'avg_cpu_w': round(result.avg_cpu_w or 0.0, 2),
            'avg_gpu_w': round(result.avg_gpu_w or 0.0, 2),
            'avg_ram_w': round(result.avg_ram_w or 0.0, 2),
            'avg_total_w': round(
                (result.avg_cpu_w or 0.0) + 
                (result.avg_gpu_w or 0.0) + 
                (result.avg_ram_w or 0.0), 
                2
            ),
            'sample_count': result.sample_count
        }
