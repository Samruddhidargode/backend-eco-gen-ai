"""
Additional SQL models for model intelligence and advanced features.
"""
from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, Text, ARRAY, ForeignKey, DECIMAL, UniqueConstraint, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID, JSONB, INET
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from backend.database import Base


class User(Base):
    """User accounts."""
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(255))
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"))
    
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    email_verified_at = Column(DateTime(timezone=True))
    
    last_login_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    organization = relationship("Organization", back_populates="users")
    preferences = relationship("UserPreferences", back_populates="user", uselist=False)
    project_memberships = relationship("ProjectMember", foreign_keys="ProjectMember.user_id", back_populates="user")


class ModelBenchmark(Base):
    """AI model benchmarks and efficiency data."""
    __tablename__ = "model_benchmarks"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    model_name = Column(String(255), unique=True, nullable=False, index=True)
    provider = Column(String(100), nullable=False, index=True)
    model_family = Column(String(100))
    
    avg_power_watts = Column(DECIMAL(10, 2), nullable=False)
    efficiency_score = Column(DECIMAL(3, 2), nullable=False)  # 0-1
    cost_per_1k_tokens = Column(DECIMAL(10, 4))
    tokens_per_second = Column(DECIMAL(10, 2))
    memory_gb = Column(DECIMAL(10, 2))
    
    is_active = Column(Boolean, default=True)
    benchmark_metadata = Column("metadata", JSONB)
    
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        CheckConstraint('efficiency_score >= 0 AND efficiency_score <= 1', name='check_efficiency_score'),
    )


class ProjectLimit(Base):
    """Project usage limits and budgets."""
    __tablename__ = "project_limits"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    limit_type = Column(String(50), nullable=False)  # daily, weekly, monthly, total
    
    # Limits
    max_emissions_kg = Column(DECIMAL(10, 3))
    current_emissions_kg = Column(DECIMAL(10, 3), default=0)
    max_energy_kwh = Column(DECIMAL(10, 3))
    current_energy_kwh = Column(DECIMAL(10, 3), default=0)
    max_cost_usd = Column(DECIMAL(10, 2))
    current_cost_usd = Column(DECIMAL(10, 2), default=0)
    max_runs = Column(Integer)
    current_runs = Column(Integer, default=0)
    
    # Alert thresholds (percentage)
    alert_threshold_1 = Column(Integer, default=70)
    alert_threshold_2 = Column(Integer, default=90)
    alert_threshold_3 = Column(Integer, default=100)
    
    # Alert status
    last_alert_sent = Column(DateTime(timezone=True))
    alert_count = Column(Integer, default=0)
    is_limit_reached = Column(Boolean, default=False)
    
    # Period
    period_start = Column(DateTime(timezone=True), nullable=False)
    period_end = Column(DateTime(timezone=True), nullable=False)
    
    # Actions
    stop_runs_on_limit = Column(Boolean, default=False)
    send_email_alerts = Column(Boolean, default=True)
    send_webhook_alerts = Column(Boolean, default=False)
    webhook_url = Column(Text)
    
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    project = relationship("Project", back_populates="limits")
    
    __table_args__ = (
        UniqueConstraint('project_id', 'limit_type', 'period_start', name='uq_project_limit_period'),
    )


class Alert(Base):
    """System alerts and notifications."""
    __tablename__ = "alerts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"))
    run_id = Column(UUID(as_uuid=True), ForeignKey("runs.id", ondelete="CASCADE"))
    
    alert_type = Column(String(50), nullable=False)  # limit_warning, limit_reached, high_emissions, etc.
    severity = Column(String(20), nullable=False)  # info, warning, critical
    
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    
    current_value = Column(DECIMAL(10, 3))
    threshold_value = Column(DECIMAL(10, 3))
    percentage = Column(DECIMAL(5, 2))
    
    recommendations = Column(JSONB)
    
    is_read = Column(Boolean, default=False)
    is_acknowledged = Column(Boolean, default=False)
    acknowledged_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    acknowledged_at = Column(DateTime(timezone=True))
    
    email_sent = Column(Boolean, default=False)
    email_sent_at = Column(DateTime(timezone=True))
    webhook_sent = Column(Boolean, default=False)
    webhook_sent_at = Column(DateTime(timezone=True))
    
    alert_metadata = Column("metadata", JSONB)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, index=True)
    expires_at = Column(DateTime(timezone=True))
    
    # Relationships
    organization = relationship("Organization")
    project = relationship("Project")
    run = relationship("Run")


class Recommendation(Base):
    """Carbon reduction recommendations."""
    __tablename__ = "recommendations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id = Column(UUID(as_uuid=True), ForeignKey("runs.id", ondelete="CASCADE"), nullable=False)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    
    # Current run details
    current_model = Column(String(255))
    current_region = Column(String(10))
    current_emissions_g = Column(DECIMAL(10, 3))
    current_cost_usd = Column(DECIMAL(10, 4))
    
    # Recommendations
    model_recommendations = Column(JSONB, nullable=False)
    region_recommendations = Column(JSONB, nullable=False)
    combined_recommendations = Column(JSONB, nullable=False)
    
    # Savings
    best_emissions_saving_g = Column(DECIMAL(10, 3))
    best_emissions_saving_pct = Column(DECIMAL(5, 2))
    best_cost_saving_usd = Column(DECIMAL(10, 4))
    best_cost_saving_pct = Column(DECIMAL(5, 2))
    
    # Projections
    annual_emissions_kg = Column(DECIMAL(10, 2))
    annual_savings_kg = Column(DECIMAL(10, 2))
    annual_cost_usd = Column(DECIMAL(10, 2))
    annual_savings_usd = Column(DECIMAL(10, 2))
    trees_equivalent = Column(DECIMAL(10, 2))
    
    confidence_score = Column(DECIMAL(3, 2))
    
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, index=True)
    expires_at = Column(DateTime(timezone=True))
    
    # Relationships
    run = relationship("Run")
    project = relationship("Project")
    
    __table_args__ = (
        CheckConstraint('confidence_score >= 0 AND confidence_score <= 1', name='check_recommendation_confidence'),
    )


class UserPreferences(Base):
    """User settings and preferences."""
    __tablename__ = "user_preferences"
    
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    
    # Notifications
    email_daily_summary = Column(Boolean, default=True)
    email_weekly_report = Column(Boolean, default=True)
    email_limit_alerts = Column(Boolean, default=True)
    email_recommendations = Column(Boolean, default=False)
    
    # Dashboard
    default_time_range = Column(String(20), default='7d')
    default_chart_type = Column(String(20), default='line')
    show_recommendations = Column(Boolean, default=True)
    show_cost = Column(Boolean, default=True)
    
    # Thresholds
    high_emissions_threshold_g = Column(DECIMAL(10, 2), default=10.0)
    anomaly_detection_enabled = Column(Boolean, default=True)
    
    # Preferences
    preferred_models = Column(ARRAY(Text))
    preferred_regions = Column(ARRAY(Text))
    
    timezone = Column(String(50), default='UTC')
    locale = Column(String(10), default='en-US')
    
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="preferences")


class ProjectMember(Base):
    """Team collaboration - project members."""
    __tablename__ = "project_members"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    
    role = Column(String(50), nullable=False)  # owner, admin, developer, viewer
    
    # Permissions
    can_create_runs = Column(Boolean, default=True)
    can_view_api_keys = Column(Boolean, default=False)
    can_manage_limits = Column(Boolean, default=False)
    can_invite_members = Column(Boolean, default=False)
    
    invited_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    invited_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    joined_at = Column(DateTime(timezone=True))
    
    is_active = Column(Boolean, default=True)
    
    # Relationships
    project = relationship("Project")
    user = relationship("User", foreign_keys=[user_id], back_populates="project_memberships")
    inviter = relationship("User", foreign_keys=[invited_by])
    
    __table_args__ = (
        UniqueConstraint('project_id', 'user_id', name='uq_project_user'),
    )


class AuditLog(Base):
    """Audit trail for compliance and debugging."""
    __tablename__ = "audit_log"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"))
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"))
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    
    action = Column(String(100), nullable=False, index=True)
    resource_type = Column(String(50))
    resource_id = Column(UUID(as_uuid=True))
    
    old_value = Column(JSONB)
    new_value = Column(JSONB)
    ip_address = Column(INET)
    user_agent = Column(Text)
    
    status = Column(String(20), default='success')
    error_message = Column(Text)
    
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, index=True)
    
    # Relationships
    organization = relationship("Organization")
    project = relationship("Project")
    user = relationship("User")
