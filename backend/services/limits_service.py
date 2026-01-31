"""
Limits Service.

Responsibilities:
- Track project usage against limits
- Check if limits are approached or exceeded
- Generate alerts when thresholds are reached
- Update current usage counters
- Block runs if limits exceeded (optional)
"""
import logging
from typing import Optional, List, Dict
from datetime import datetime, timedelta
from decimal import Decimal
from sqlalchemy.orm import Session
from sqlalchemy import and_

from backend.models.sql_models import Project, Run, Emission
from backend.models.extended_models import ProjectLimit, Alert

logger = logging.getLogger(__name__)


class LimitsService:
    """Manage project limits and usage tracking."""
    
    def __init__(self, db: Session):
        self.db = db
    
    def check_limits_before_run(self, project_id: str) -> Dict:
        """
        Check if project can start a new run (limits not exceeded).
        
        Args:
            project_id: UUID of the project
            
        Returns:
            Dict with can_run flag and reason
        """
        # Get active limits for this project
        limits = self.db.query(ProjectLimit).filter(
            and_(
                ProjectLimit.project_id == project_id,
                ProjectLimit.is_active == True,
                ProjectLimit.period_end >= datetime.utcnow()
            )
        ).all()
        
        for limit in limits:
            # Check if limit is reached and runs should be blocked
            if limit.is_limit_reached and limit.stop_runs_on_limit:
                return {
                    'can_run': False,
                    'reason': f'{limit.limit_type} limit reached',
                    'limit_type': limit.limit_type,
                    'message': f'Your {limit.limit_type} limit has been reached. Please increase limits or wait for the next period.'
                }
            
            # Check run count limit
            if limit.max_runs and limit.current_runs >= limit.max_runs:
                return {
                    'can_run': False,
                    'reason': 'run_count_limit_reached',
                    'limit_type': limit.limit_type,
                    'current': limit.current_runs,
                    'max': limit.max_runs,
                    'message': f'Run count limit reached ({limit.current_runs}/{limit.max_runs})'
                }
        
        return {'can_run': True}
    
    def update_usage_after_run(self, run_id: str):
        """
        Update project usage counters after a run completes.
        
        Args:
            run_id: UUID of the completed run
        """
        run = self.db.query(Run).filter(Run.id == run_id).first()
        if not run:
            logger.error(f"Run {run_id} not found")
            return
        
        emission = self.db.query(Emission).filter(Emission.run_id == run_id).first()
        if not emission:
            logger.warning(f"No emissions data for run {run_id}")
            return
        
        # Get active limits for this project
        limits = self.db.query(ProjectLimit).filter(
            and_(
                ProjectLimit.project_id == run.project_id,
                ProjectLimit.is_active == True,
                ProjectLimit.period_end >= datetime.utcnow()
            )
        ).all()
        
        for limit in limits:
            # Update counters
            if limit.max_emissions_kg:
                limit.current_emissions_kg = (limit.current_emissions_kg or 0) + (emission.emissions_total_g / 1000)
            
            if limit.max_energy_kwh:
                limit.current_energy_kwh = (limit.current_energy_kwh or 0) + emission.energy_total_kwh
            
            if limit.max_runs:
                limit.current_runs = (limit.current_runs or 0) + 1
            
            # Check if thresholds are crossed
            self._check_and_alert_thresholds(limit, run.project_id)
            
            self.db.commit()
        
        logger.info(f"Updated usage for project {run.project_id} after run {run_id}")
    
    def _check_and_alert_thresholds(self, limit: ProjectLimit, project_id: str):
        """Check if any alert thresholds are crossed and create alerts."""
        alerts_to_create = []
        
        # Check emissions threshold
        if limit.max_emissions_kg and limit.current_emissions_kg:
            percentage = (limit.current_emissions_kg / limit.max_emissions_kg) * 100
            alert_info = self._check_threshold(
                percentage,
                limit.alert_threshold_1,
                limit.alert_threshold_2,
                limit.alert_threshold_3,
                limit.last_alert_sent
            )
            
            if alert_info:
                alerts_to_create.append({
                    'type': 'emissions',
                    'current': float(limit.current_emissions_kg),
                    'max': float(limit.max_emissions_kg),
                    'percentage': percentage,
                    **alert_info
                })
        
        # Check energy threshold
        if limit.max_energy_kwh and limit.current_energy_kwh:
            percentage = (limit.current_energy_kwh / limit.max_energy_kwh) * 100
            alert_info = self._check_threshold(
                percentage,
                limit.alert_threshold_1,
                limit.alert_threshold_2,
                limit.alert_threshold_3,
                limit.last_alert_sent
            )
            
            if alert_info:
                alerts_to_create.append({
                    'type': 'energy',
                    'current': float(limit.current_energy_kwh),
                    'max': float(limit.max_energy_kwh),
                    'percentage': percentage,
                    **alert_info
                })
        
        # Check run count threshold
        if limit.max_runs and limit.current_runs:
            percentage = (limit.current_runs / limit.max_runs) * 100
            alert_info = self._check_threshold(
                percentage,
                limit.alert_threshold_1,
                limit.alert_threshold_2,
                limit.alert_threshold_3,
                limit.last_alert_sent
            )
            
            if alert_info:
                alerts_to_create.append({
                    'type': 'runs',
                    'current': limit.current_runs,
                    'max': limit.max_runs,
                    'percentage': percentage,
                    **alert_info
                })
        
        # Create alerts
        for alert_data in alerts_to_create:
            self._create_alert(
                project_id,
                limit.limit_type,
                alert_data
            )
            
            # Update last alert timestamp
            limit.last_alert_sent = datetime.utcnow()
            limit.alert_count = (limit.alert_count or 0) + 1
            
            # Mark limit as reached if at 100%
            if alert_data['percentage'] >= 100:
                limit.is_limit_reached = True
    
    def _check_threshold(
        self,
        current_pct: float,
        threshold_1: int,
        threshold_2: int,
        threshold_3: int,
        last_alert: Optional[datetime]
    ) -> Optional[Dict]:
        """
        Check if threshold is crossed and alert is needed.
        
        Returns:
            Dict with alert info if threshold crossed, None otherwise
        """
        # Don't spam alerts - wait at least 1 hour between alerts
        if last_alert and (datetime.utcnow() - last_alert) < timedelta(hours=1):
            return None
        
        if current_pct >= threshold_3:
            return {
                'severity': 'critical',
                'threshold': threshold_3,
                'message': 'CRITICAL: Limit reached (100%)'
            }
        elif current_pct >= threshold_2:
            return {
                'severity': 'warning',
                'threshold': threshold_2,
                'message': f'WARNING: Approaching limit ({threshold_2}%)'
            }
        elif current_pct >= threshold_1:
            return {
                'severity': 'info',
                'threshold': threshold_1,
                'message': f'INFO: {threshold_1}% of limit used'
            }
        
        return None
    
    def _create_alert(self, project_id: str, limit_type: str, alert_data: Dict):
        """Create an alert in the database."""
        project = self.db.query(Project).filter(Project.id == project_id).first()
        if not project:
            return
        
        metric_name = {
            'emissions': 'CO2 emissions',
            'energy': 'energy',
            'runs': 'run count'
        }.get(alert_data['type'], alert_data['type'])
        
        title = f"{alert_data['severity'].upper()}: {limit_type.capitalize()} {metric_name} limit"
        
        message = f"{alert_data['message']}\n\n"
        message += f"Current: {alert_data['current']:.2f}\n"
        message += f"Limit: {alert_data['max']:.2f}\n"
        message += f"Usage: {alert_data['percentage']:.1f}%"
        
        alert = Alert(
            organization_id=project.organization_id,
            project_id=project_id,
            alert_type='limit_warning' if alert_data['severity'] != 'critical' else 'limit_reached',
            severity=alert_data['severity'],
            title=title,
            message=message,
            current_value=Decimal(str(alert_data['current'])),
            threshold_value=Decimal(str(alert_data['max'])),
            percentage=Decimal(str(alert_data['percentage'])),
            metadata={
                'limit_type': limit_type,
                'metric_type': alert_data['type'],
                'threshold': alert_data['threshold']
            },
            expires_at=datetime.utcnow() + timedelta(days=7)
        )
        
        self.db.add(alert)
        self.db.commit()
        
        logger.info(f"Created alert for project {project_id}: {title}")
    
    def get_project_usage_summary(self, project_id: str) -> Dict:
        """
        Get current usage summary for a project.
        
        Args:
            project_id: UUID of the project
            
        Returns:
            Dict with usage stats and limits
        """
        limits = self.db.query(ProjectLimit).filter(
            and_(
                ProjectLimit.project_id == project_id,
                ProjectLimit.is_active == True,
                ProjectLimit.period_end >= datetime.utcnow()
            )
        ).all()
        
        summary = {
            'project_id': project_id,
            'limits': []
        }
        
        for limit in limits:
            limit_data = {
                'limit_type': limit.limit_type,
                'period_start': limit.period_start.isoformat(),
                'period_end': limit.period_end.isoformat(),
                'is_limit_reached': limit.is_limit_reached
            }
            
            if limit.max_emissions_kg:
                limit_data['emissions'] = {
                    'current_kg': float(limit.current_emissions_kg or 0),
                    'max_kg': float(limit.max_emissions_kg),
                    'percentage': round((float(limit.current_emissions_kg or 0) / float(limit.max_emissions_kg)) * 100, 1),
                    'remaining_kg': float(limit.max_emissions_kg) - float(limit.current_emissions_kg or 0)
                }
            
            if limit.max_energy_kwh:
                limit_data['energy'] = {
                    'current_kwh': float(limit.current_energy_kwh or 0),
                    'max_kwh': float(limit.max_energy_kwh),
                    'percentage': round((float(limit.current_energy_kwh or 0) / float(limit.max_energy_kwh)) * 100, 1),
                    'remaining_kwh': float(limit.max_energy_kwh) - float(limit.current_energy_kwh or 0)
                }
            
            if limit.max_runs:
                limit_data['runs'] = {
                    'current': limit.current_runs or 0,
                    'max': limit.max_runs,
                    'percentage': round(((limit.current_runs or 0) / limit.max_runs) * 100, 1),
                    'remaining': limit.max_runs - (limit.current_runs or 0)
                }
            
            summary['limits'].append(limit_data)
        
        return summary


def get_limits_service(db: Session) -> LimitsService:
    """Get limits service instance."""
    return LimitsService(db)
