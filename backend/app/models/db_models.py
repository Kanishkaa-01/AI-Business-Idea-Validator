from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Float, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy import JSON
from sqlalchemy.orm import relationship
from app.db.session import Base

class BusinessIdea(Base):
    """Stores submitted business idea inputs."""
    __tablename__ = "business_ideas"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    title = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=False)
    industry = Column(String(100), nullable=False, index=True)
    target_audience = Column(String(255), nullable=False)
    target_market = Column(String(255), nullable=False)
    business_type = Column(String(100), nullable=False)
    estimated_budget = Column(Float, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    # 1-to-many relationship with generated analyses
    analyses = relationship(
        "BusinessAnalysis",
        back_populates="business_idea",
        cascade="all, delete-orphan",
        order_by="desc(BusinessAnalysis.created_at)"
    )

    def __repr__(self) -> str:
        return f"<BusinessIdea(id={self.id}, title='{self.title[:30]}', industry='{self.industry}')>"


class BusinessAnalysis(Base):
    """Stores AI-generated evaluation results associated with a business idea."""
    __tablename__ = "business_analyses"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    business_idea_id = Column(
        Integer,
        ForeignKey("business_ideas.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # Core high-level queryable fields
    verdict = Column(String(50), nullable=True, index=True)
    overall_score = Column(Float, nullable=True, index=True)

    # Complete structured evaluation payload using PostgreSQL JSONB (falls back to JSON)
    analysis_data = Column(JSONB().with_variant(JSON, "sqlite"), nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    # Relationship back to the parent business idea
    business_idea = relationship("BusinessIdea", back_populates="analyses")

    def __repr__(self) -> str:
        return f"<BusinessAnalysis(id={self.id}, idea_id={self.business_idea_id}, verdict='{self.verdict}', score={self.overall_score})>"
