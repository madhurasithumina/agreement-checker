"""
Data Models and Schemas
Defines Pydantic models for request/response validation and database entities
"""

from datetime import datetime
from typing import List, Dict, Optional, Any
from enum import Enum
from pydantic import BaseModel, Field, validator


class ComplianceLevel(str, Enum):
    """Compliance classification levels"""
    GREEN = "COMPLIANT"
    YELLOW = "AMBIGUOUS"
    RED = "NON_COMPLIANT"


class NLILabel(str, Enum):
    """Natural Language Inference labels"""
    ENTAILMENT = "ENTAILMENT"
    CONTRADICTION = "CONTRADICTION"
    NEUTRAL = "NEUTRAL"


class LegalDomain(str, Enum):
    """Legal domains for contract classification"""
    EMPLOYMENT = "Employment"
    RENTAL = "Rental"
    CONSUMER = "Consumer"
    LABOR_RIGHTS = "Labor Rights"
    GENERAL = "General"


class StatutoryRule(BaseModel):
    """Statutory rule from Sri Lankan legislation"""
    id: Optional[int] = None
    premise: str = Field(..., description="Statutory provision text")
    statute_name: str = Field(..., description="Name of the Act/Ordinance")
    domain: LegalDomain = Field(default=LegalDomain.GENERAL)
    category: Optional[str] = None
    created_at: Optional[datetime] = None
    
    class Config:
        use_enum_values = True


class ContractClause(BaseModel):
    """Extracted clause from contract document"""
    id: Optional[int] = None
    text: str = Field(..., min_length=20, description="Clause text")
    clause_number: Optional[str] = None
    page_number: Optional[int] = None
    position_index: int = Field(default=0, description="Position in document")
    
    class Config:
        json_schema_extra = {
            "example": {
                "text": "The Employee shall be entitled to 14 days of paid annual leave",
                "clause_number": "5.2",
                "page_number": 2
            }
        }


class ComplianceAnalysis(BaseModel):
    """Result of compliance check for a single clause"""
    clause_id: int
    clause_text: str
    matched_statute: Optional[str] = None
    statutory_reference: Optional[str] = None
    nli_label: NLILabel
    confidence_score: float = Field(..., ge=0.0, le=1.0)
    compliance_level: ComplianceLevel
    explanation: str
    recommendation: Optional[str] = None
    
    class Config:
        use_enum_values = True


class DocumentUploadRequest(BaseModel):
    """Request model for document upload"""
    document_type: str = Field(..., description="Type of document (employment, rental, consumer)")
    language: str = Field(default="en", description="Document language")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)


class DocumentUploadResponse(BaseModel):
    """Response after document upload"""
    document_id: str
    filename: str
    file_size: int
    upload_timestamp: datetime
    status: str = "uploaded"


class ComplianceReportRequest(BaseModel):
    """Request to generate compliance report"""
    document_id: str
    include_details: bool = Field(default=True)
    export_format: str = Field(default="html", pattern="^(html|pdf|json)$")


class ComplianceReportSummary(BaseModel):
    """Summary statistics for compliance report"""
    total_clauses: int
    compliant_count: int
    ambiguous_count: int
    non_compliant_count: int
    compliance_rate: float = Field(..., ge=0.0, le=100.0)
    risk_score: float = Field(..., ge=0.0, le=100.0)


class ComplianceReport(BaseModel):
    """Complete compliance audit report"""
    report_id: str
    document_id: str
    document_name: str
    generation_timestamp: datetime
    summary: ComplianceReportSummary
    clause_analyses: List[ComplianceAnalysis]
    red_flags: List[ComplianceAnalysis]
    recommendations: List[str]
    statutory_violations: Dict[str, List[str]]
    
    class Config:
        json_schema_extra = {
            "example": {
                "report_id": "RPT-20260103-001",
                "document_id": "DOC-123",
                "document_name": "employment_contract.pdf",
                "summary": {
                    "total_clauses": 25,
                    "compliant_count": 18,
                    "ambiguous_count": 4,
                    "non_compliant_count": 3,
                    "compliance_rate": 72.0,
                    "risk_score": 35.0
                }
            }
        }


class HealthCheckResponse(BaseModel):
    """API health check response"""
    status: str
    version: str
    timestamp: datetime
    services: Dict[str, str]
