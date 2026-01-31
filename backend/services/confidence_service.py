"""
Confidence scoring service.

Responsibilities:
- Assign confidence scores based on measurement methods
- Combine CPU/GPU/RAM confidence into overall score
- Provide transparency about measurement quality

Confidence levels:
- 0.90-1.00: Direct hardware measurement (RAPL, NVML)
- 0.70-0.89: Calibrated estimation
- 0.50-0.69: TDP-based estimation
- 0.30-0.49: Heuristic estimation
- 0.00-0.29: Very uncertain
"""
from typing import Dict, Tuple


class ConfidenceService:
    """Service for computing confidence scores."""
    
    # Method confidence mappings
    METHOD_CONFIDENCE = {
        # CPU methods
        'rapl': 0.90,           # Intel/AMD RAPL counters
        'tdp': 0.65,            # TDP-based estimation
        'calibrated': 0.85,     # Calibrated model
        'heuristic': 0.45,      # Utilization-based guess
        
        # GPU methods
        'nvml': 0.92,           # NVIDIA Management Library
        'amd_smi': 0.90,        # AMD System Management Interface
        'gpu_calibrated': 0.85,
        'gpu_heuristic': 0.50,
        
        # RAM (always estimated)
        'ram_estimated': 0.60,  # GB-based power estimation
    }
    
    @staticmethod
    def compute_confidence(
        cpu_method: str,
        gpu_method: str = None,
        has_calibration: bool = False
    ) -> Dict[str, float]:
        """
        Compute confidence scores for measurements.
        
        Args:
            cpu_method: CPU measurement method
            gpu_method: GPU measurement method (None if no GPU)
            has_calibration: Whether hardware calibration is available
            
        Returns:
            {
                'confidence_cpu': float,
                'confidence_gpu': float,
                'confidence_ram': float,
                'confidence_score': float  # Overall weighted average
            }
        """
        # Base confidence from methods
        conf_cpu = ConfidenceService.METHOD_CONFIDENCE.get(
            cpu_method, 0.40
        )
        
        conf_gpu = ConfidenceService.METHOD_CONFIDENCE.get(
            gpu_method, 0.50
        ) if gpu_method else 0.50
        
        conf_ram = ConfidenceService.METHOD_CONFIDENCE['ram_estimated']
        
        # Boost if calibrated
        if has_calibration:
            conf_cpu = min(conf_cpu + 0.10, 0.95)
            if gpu_method:
                conf_gpu = min(conf_gpu + 0.10, 0.95)
        
        # Weighted overall confidence
        # CPU and GPU have higher weights than RAM
        if gpu_method:
            overall = (
                conf_cpu * 0.40 +
                conf_gpu * 0.40 +
                conf_ram * 0.20
            )
        else:
            overall = (
                conf_cpu * 0.60 +
                conf_ram * 0.40
            )
        
        return {
            'confidence_cpu': round(conf_cpu, 2),
            'confidence_gpu': round(conf_gpu, 2),
            'confidence_ram': round(conf_ram, 2),
            'confidence_score': round(overall, 2)
        }
    
    @staticmethod
    def get_confidence_label(score: float) -> str:
        """
        Get human-readable confidence label.
        
        Args:
            score: Confidence score (0.0 to 1.0)
            
        Returns:
            Label: "High", "Medium", "Low", "Very Low"
        """
        if score >= 0.85:
            return "High"
        elif score >= 0.70:
            return "Medium"
        elif score >= 0.50:
            return "Low"
        else:
            return "Very Low"
    
    @staticmethod
    def get_confidence_color(score: float) -> str:
        """
        Get color code for confidence visualization.
        
        Returns:
            Tailwind color class
        """
        if score >= 0.85:
            return "green"  # High confidence
        elif score >= 0.70:
            return "blue"   # Medium
        elif score >= 0.50:
            return "yellow" # Low
        else:
            return "red"    # Very low


# Global instance
confidence_service = ConfidenceService()
