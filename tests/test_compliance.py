"""
Unit Tests for Compliance Checking System
"""

import pytest
from pathlib import Path

from src.models import ContractClause, StatutoryRule, LegalDomain, NLILabel, ComplianceLevel
from src.nli_engine import get_nli_engine
from src.database import StatutoryRuleDatabase


class TestStatutoryDatabase:
    """Test statutory rule database"""
    
    def test_database_initialization(self, tmp_path):
        """Test database creation"""
        db_path = tmp_path / "test.db"
        db = StatutoryRuleDatabase(db_path)
        
        assert db_path.exists()
        assert db.get_rule_count() == 0
    
    def test_add_rule(self, tmp_path):
        """Test adding statutory rule"""
        db_path = tmp_path / "test.db"
        db = StatutoryRuleDatabase(db_path)
        
        rule = StatutoryRule(
            premise="Employees must be paid minimum wage",
            statute_name="Minimum Wage Act",
            domain=LegalDomain.EMPLOYMENT
        )
        
        rule_id = db.add_rule(rule)
        assert rule_id > 0
        assert db.get_rule_count() == 1
    
    def test_get_rules_by_domain(self, tmp_path):
        """Test filtering rules by domain"""
        db_path = tmp_path / "test.db"
        db = StatutoryRuleDatabase(db_path)
        
        rule1 = StatutoryRule(
            premise="Employment rule",
            statute_name="Act 1",
            domain=LegalDomain.EMPLOYMENT
        )
        rule2 = StatutoryRule(
            premise="Rental rule",
            statute_name="Act 2",
            domain=LegalDomain.RENTAL
        )
        
        db.add_rule(rule1)
        db.add_rule(rule2)
        
        employment_rules = db.get_all_rules(domain=LegalDomain.EMPLOYMENT)
        assert len(employment_rules) == 1
        assert employment_rules[0].domain == LegalDomain.EMPLOYMENT


class TestNLIEngine:
    """Test NLI engine"""
    
    def test_nli_engine_initialization(self):
        """Test NLI engine loads"""
        engine = get_nli_engine()
        assert engine is not None
    
    def test_analyze_compliant_clause(self):
        """Test analyzing compliant clause"""
        engine = get_nli_engine()
        
        clause = ContractClause(
            text="The Employee shall be entitled to 14 days of paid annual leave per year",
            position_index=0
        )
        
        rule = StatutoryRule(
            premise="Employees are entitled to at least 14 days of paid annual leave",
            statute_name="Shop and Office Employees Act",
            domain=LegalDomain.EMPLOYMENT
        )
        
        analysis = engine.analyze_clause(clause, [rule])
        
        assert analysis is not None
        assert analysis.clause_text == clause.text
        assert analysis.matched_statute == rule.statute_name
    
    def test_analyze_non_compliant_clause(self):
        """Test analyzing non-compliant clause"""
        engine = get_nli_engine()
        
        clause = ContractClause(
            text="The Employee waives all rights to annual leave",
            position_index=0
        )
        
        rule = StatutoryRule(
            premise="Employees are entitled to at least 14 days of paid annual leave",
            statute_name="Shop and Office Employees Act",
            domain=LegalDomain.EMPLOYMENT
        )
        
        analysis = engine.analyze_clause(clause, [rule])
        
        assert analysis is not None
        # Should detect potential violation
        assert analysis.nli_label in [NLILabel.CONTRADICTION, NLILabel.NEUTRAL]


class TestComplianceModels:
    """Test data models"""
    
    def test_statutory_rule_creation(self):
        """Test creating statutory rule"""
        rule = StatutoryRule(
            premise="Test premise",
            statute_name="Test Act",
            domain=LegalDomain.GENERAL
        )
        
        assert rule.premise == "Test premise"
        assert rule.statute_name == "Test Act"
        assert rule.domain == LegalDomain.GENERAL
    
    def test_contract_clause_creation(self):
        """Test creating contract clause"""
        clause = ContractClause(
            text="This is a test clause with sufficient length",
            clause_number="1.1",
            position_index=0
        )
        
        assert clause.text is not None
        assert clause.clause_number == "1.1"
        assert clause.position_index == 0


@pytest.fixture
def sample_pdf_path():
    """Fixture for sample PDF"""
    # This would need an actual PDF file for real testing
    return None


def test_document_processor_validation():
    """Test document validation"""
    from src.document_processor import get_document_processor
    
    processor = get_document_processor()
    
    # Valid file
    is_valid, msg = processor.validate_file("test.pdf", 1024 * 1024)  # 1MB
    assert is_valid
    
    # Invalid format
    is_valid, msg = processor.validate_file("test.exe", 1024)
    assert not is_valid
    
    # Too large
    is_valid, msg = processor.validate_file("test.pdf", 100 * 1024 * 1024)  # 100MB
    assert not is_valid
