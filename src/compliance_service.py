"""
Compliance Orchestration Service
Coordinates document processing, NLI analysis, and report generation
"""

import uuid
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional
import json

from src.models import (
    ContractClause, ComplianceAnalysis, ComplianceReport,
    ComplianceReportSummary, ComplianceLevel, LegalDomain
)
from src.document_processor import get_document_processor
from src.nli_engine import get_nli_engine
from src.database import get_statutory_db
from src.logger import get_logger

logger = get_logger()


class ComplianceService:
    """Orchestrates the compliance checking workflow"""
    
    def __init__(self):
        """Initialize compliance service with dependencies"""
        self.document_processor = get_document_processor()
        self.nli_engine = get_nli_engine()
        self.statutory_db = get_statutory_db()
        
        logger.info("Compliance service initialized")
    
    async def process_document(
        self,
        file_content: bytes,
        filename: str,
        document_type: str = "general"
    ) -> ComplianceReport:
        """
        Main workflow: Process document and generate compliance report
        
        Args:
            file_content: Binary content of uploaded file
            filename: Original filename
            document_type: Type of document (employment, rental, consumer)
            
        Returns:
            Complete ComplianceReport
        """
        logger.info(f"Starting compliance analysis for: {filename}")
        
        try:
            # Step 1: Extract file type and validate
            file_ext = filename.split('.')[-1].lower()
            is_valid, error_msg = self.document_processor.validate_file(filename, len(file_content))
            
            if not is_valid:
                raise ValueError(error_msg)
            
            # Step 2: Extract text and clauses from document
            full_text, clauses = self.document_processor.process_document(
                file_content, filename, file_ext
            )
            
            if not clauses:
                logger.warning(f"No clauses extracted from {filename}")
                return self._create_empty_report(filename)
            
            # Step 3: Determine legal domain
            domain = self._infer_domain(full_text, document_type)
            logger.info(f"Inferred legal domain: {domain}")
            
            # Step 4: Retrieve relevant statutory rules
            statutory_rules = self.statutory_db.get_all_rules(domain=domain)
            
            if not statutory_rules:
                logger.warning(f"No statutory rules found for domain: {domain}")
                statutory_rules = self.statutory_db.get_all_rules()  # Fallback to all rules
            
            logger.info(f"Retrieved {len(statutory_rules)} statutory rules")
            
            # Step 5: Analyze each clause against statutory rules
            analyses = []
            for clause in clauses:
                analysis = self.nli_engine.analyze_clause(clause, statutory_rules)
                analyses.append(analysis)
            
            # Step 6: Generate compliance report
            report = self._generate_report(filename, analyses)
            
            logger.info(f"Compliance analysis complete for {filename}. Risk score: {report.summary.risk_score:.1f}")
            
            return report
            
        except Exception as e:
            logger.error(f"Error processing document {filename}: {e}")
            raise
    
    def _infer_domain(self, text: str, document_type: str) -> Optional[LegalDomain]:
        """Infer legal domain from document content and type"""
        text_lower = text.lower()
        
        # Priority to explicit document type
        type_mapping = {
            "employment": LegalDomain.EMPLOYMENT,
            "rental": LegalDomain.RENTAL,
            "lease": LegalDomain.RENTAL,
            "consumer": LegalDomain.CONSUMER
        }
        
        if document_type.lower() in type_mapping:
            return type_mapping[document_type.lower()]
        
        # Keyword-based inference
        domain_keywords = {
            LegalDomain.EMPLOYMENT: ['employee', 'employer', 'employment', 'salary', 'wage', 'termination', 'leave'],
            LegalDomain.RENTAL: ['landlord', 'tenant', 'rent', 'lease', 'premises', 'property'],
            LegalDomain.CONSUMER: ['buyer', 'seller', 'goods', 'services', 'consumer', 'warranty'],
            LegalDomain.LABOR_RIGHTS: ['maternity', 'child labor', 'working hours', 'overtime']
        }
        
        domain_scores = {}
        for domain, keywords in domain_keywords.items():
            score = sum(1 for keyword in keywords if keyword in text_lower)
            domain_scores[domain] = score
        
        # Return domain with highest score
        if domain_scores:
            best_domain = max(domain_scores, key=domain_scores.get)
            if domain_scores[best_domain] > 0:
                return best_domain
        
        return None  # No specific domain
    
    def _generate_report(
        self,
        document_name: str,
        analyses: List[ComplianceAnalysis]
    ) -> ComplianceReport:
        """Generate comprehensive compliance report"""
        
        # Calculate summary statistics
        total = len(analyses)
        compliant = sum(1 for a in analyses if a.compliance_level == ComplianceLevel.GREEN)
        ambiguous = sum(1 for a in analyses if a.compliance_level == ComplianceLevel.YELLOW)
        non_compliant = sum(1 for a in analyses if a.compliance_level == ComplianceLevel.RED)
        
        compliance_rate = (compliant / total * 100) if total > 0 else 0
        
        # Calculate risk score (0-100, higher = more risky)
        risk_score = ((non_compliant * 100) + (ambiguous * 30)) / total if total > 0 else 0
        risk_score = min(100, risk_score)  # Cap at 100
        
        summary = ComplianceReportSummary(
            total_clauses=total,
            compliant_count=compliant,
            ambiguous_count=ambiguous,
            non_compliant_count=non_compliant,
            compliance_rate=round(compliance_rate, 2),
            risk_score=round(risk_score, 2)
        )
        
        # Extract red flags (non-compliant clauses)
        red_flags = [a for a in analyses if a.compliance_level == ComplianceLevel.RED]
        
        # Group violations by statute
        statutory_violations = {}
        for analysis in red_flags:
            if analysis.matched_statute:
                if analysis.matched_statute not in statutory_violations:
                    statutory_violations[analysis.matched_statute] = []
                statutory_violations[analysis.matched_statute].append(analysis.clause_text[:100] + "...")
        
        # Generate recommendations
        recommendations = self._generate_recommendations(summary, red_flags)
        
        # Create report
        report = ComplianceReport(
            report_id=f"RPT-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}",
            document_id=uuid.uuid4().hex[:12].upper(),
            document_name=document_name,
            generation_timestamp=datetime.now(),
            summary=summary,
            clause_analyses=analyses,
            red_flags=red_flags,
            recommendations=recommendations,
            statutory_violations=statutory_violations
        )
        
        return report
    
    def _generate_recommendations(
        self,
        summary: ComplianceReportSummary,
        red_flags: List[ComplianceAnalysis]
    ) -> List[str]:
        """Generate actionable recommendations based on analysis"""
        recommendations = []
        
        # Overall assessment
        if summary.risk_score >= 70:
            recommendations.append(
                "⚠️ HIGH RISK: This document contains multiple non-compliant clauses. "
                "Immediate legal review is strongly recommended before execution."
            )
        elif summary.risk_score >= 40:
            recommendations.append(
                "⚠️ MODERATE RISK: Several clauses require clarification or revision. "
                "Consult with a legal professional to ensure compliance."
            )
        elif summary.risk_score >= 20:
            recommendations.append(
                "⚠️ LOW RISK: Some clauses may need minor adjustments. "
                "Review ambiguous clauses with legal counsel."
            )
        else:
            recommendations.append(
                "✓ LOW RISK: Document appears largely compliant with Sri Lankan law. "
                "Consider final review for best practices."
            )
        
        # Specific red flag recommendations
        if red_flags:
            recommendations.append(
                f"Remove or revise {len(red_flags)} non-compliant clause(s) identified in this report."
            )
            
            # Group by statute
            statutes = set(rf.matched_statute for rf in red_flags if rf.matched_statute)
            if statutes:
                recommendations.append(
                    f"Key statutes violated: {', '.join(statutes)}. "
                    "Ensure all clauses align with these legal requirements."
                )
        
        # Document-specific advice
        if summary.compliance_rate < 60:
            recommendations.append(
                "Consider using a legally-vetted template or engaging a lawyer to draft compliant terms."
            )
        
        recommendations.append(
            "This is an automated preliminary analysis. Final legal advice should come from a qualified attorney."
        )
        
        return recommendations
    
    def _create_empty_report(self, document_name: str) -> ComplianceReport:
        """Create empty report when no clauses are found"""
        summary = ComplianceReportSummary(
            total_clauses=0,
            compliant_count=0,
            ambiguous_count=0,
            non_compliant_count=0,
            compliance_rate=0.0,
            risk_score=0.0
        )
        
        return ComplianceReport(
            report_id=f"RPT-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}",
            document_id=uuid.uuid4().hex[:12].upper(),
            document_name=document_name,
            generation_timestamp=datetime.now(),
            summary=summary,
            clause_analyses=[],
            red_flags=[],
            recommendations=["Unable to extract clauses from document. Please ensure document is readable."],
            statutory_violations={}
        )


# Singleton instance
_compliance_service: Optional[ComplianceService] = None


def get_compliance_service() -> ComplianceService:
    """Get or create compliance service instance"""
    global _compliance_service
    if _compliance_service is None:
        _compliance_service = ComplianceService()
    return _compliance_service
