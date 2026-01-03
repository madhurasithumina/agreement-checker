"""
Statutory Rule Database Module
Manages loading, storage, and retrieval of Sri Lankan statutory provisions
"""

import sqlite3
import pandas as pd
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime

from src.models import StatutoryRule, LegalDomain
from src.config import config, yaml_config
from src.logger import get_logger

logger = get_logger()


class StatutoryRuleDatabase:
    """Database manager for statutory rules and provisions"""
    
    def __init__(self, db_path: Optional[Path] = None):
        """Initialize database connection"""
        self.db_path = db_path or config.data_dir / "statutory_rules.db"
        self.conn: Optional[sqlite3.Connection] = None
        self._initialize_database()
    
    def _initialize_database(self):
        """Create database schema if not exists"""
        try:
            self.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS statutory_rules (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    premise TEXT NOT NULL,
                    statute_name TEXT,
                    domain TEXT,
                    category TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            self.conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_domain ON statutory_rules(domain)
            """)
            
            self.conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_statute ON statutory_rules(statute_name)
            """)
            
            self.conn.commit()
            logger.info(f"Statutory rules database initialized at {self.db_path}")
        except Exception as e:
            logger.error(f"Failed to initialize database: {e}")
            raise
    
    def load_from_csv(self, csv_path: Optional[Path] = None) -> int:
        """
        Load statutory rules from CSV dataset
        
        Args:
            csv_path: Path to merged_dataset.csv
            
        Returns:
            Number of rules loaded
        """
        try:
            csv_file = csv_path or config.data_dir / "merged_dataset.csv"
            
            if not csv_file.exists():
                # Try parent directory
                csv_file = config.data_dir.parent / "merged_dataset.csv"
            
            if not csv_file.exists():
                logger.warning(f"Dataset file not found at {csv_file}")
                return 0
            
            logger.info(f"Loading statutory rules from {csv_file}")
            df = pd.read_csv(csv_file)
            
            # Extract unique premises (statutory provisions)
            premises = df[df['Label'] == 'ENTAILMENT']['Premise'].unique()
            
            # Infer domain based on content keywords
            domain_keywords = {
                LegalDomain.EMPLOYMENT: ['employee', 'employer', 'employment', 'worker', 'wage', 'salary'],
                LegalDomain.RENTAL: ['landlord', 'tenant', 'rent', 'lease', 'premises'],
                LegalDomain.CONSUMER: ['consumer', 'buyer', 'seller', 'goods', 'services'],
                LegalDomain.LABOR_RIGHTS: ['maternity', 'leave', 'holiday', 'child', 'woman worker']
            }
            
            rules_loaded = 0
            for premise in premises:
                # Infer domain
                premise_lower = premise.lower()
                domain = LegalDomain.GENERAL
                
                for domain_type, keywords in domain_keywords.items():
                    if any(keyword in premise_lower for keyword in keywords):
                        domain = domain_type
                        break
                
                # Extract statute name (simplified heuristic)
                statute_name = self._extract_statute_name(premise)
                
                rule = StatutoryRule(
                    premise=premise,
                    statute_name=statute_name,
                    domain=domain
                )
                
                self.add_rule(rule)
                rules_loaded += 1
            
            logger.info(f"Successfully loaded {rules_loaded} statutory rules")
            return rules_loaded
            
        except Exception as e:
            logger.error(f"Error loading rules from CSV: {e}")
            raise
    
    def _extract_statute_name(self, premise: str) -> str:
        """Extract statute name from premise text using heuristics"""
        statute_keywords = {
            "Shop and Office Employees Act": ["shop", "office", "employee", "working hours"],
            "Industrial Disputes Act": ["industrial dispute", "commissioner", "labour tribunal"],
            "Maternity Benefits Ordinance": ["maternity", "confinement", "woman worker"],
            "Rent Act": ["rent", "landlord", "tenant", "receivable rent"],
            "Gratuity Act": ["gratuity", "service", "termination"],
            "EPF Act": ["provident fund", "EPF", "employee contribution"],
            "ETF Act": ["trust fund", "ETF"],
            "Labour Laws": ["labour", "employment", "worker rights"]
        }
        
        premise_lower = premise.lower()
        for statute, keywords in statute_keywords.items():
            if any(keyword.lower() in premise_lower for keyword in keywords):
                return statute
        
        return "General Civil Law"
    
    def add_rule(self, rule: StatutoryRule) -> int:
        """Add a statutory rule to database"""
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                INSERT INTO statutory_rules (premise, statute_name, domain, category)
                VALUES (?, ?, ?, ?)
            """, (rule.premise, rule.statute_name, rule.domain.value, rule.category))
            
            self.conn.commit()
            return cursor.lastrowid
        except Exception as e:
            logger.error(f"Error adding rule: {e}")
            raise
    
    def get_all_rules(self, domain: Optional[LegalDomain] = None) -> List[StatutoryRule]:
        """Retrieve all statutory rules, optionally filtered by domain"""
        try:
            query = "SELECT * FROM statutory_rules"
            params = []
            
            if domain:
                query += " WHERE domain = ?"
                params.append(domain.value)
            
            cursor = self.conn.cursor()
            cursor.execute(query, params)
            
            rules = []
            for row in cursor.fetchall():
                rules.append(StatutoryRule(
                    id=row[0],
                    premise=row[1],
                    statute_name=row[2],
                    domain=LegalDomain(row[3]) if row[3] else LegalDomain.GENERAL,
                    category=row[4]
                ))
            
            return rules
        except Exception as e:
            logger.error(f"Error retrieving rules: {e}")
            return []
    
    def search_rules(self, keywords: List[str]) -> List[StatutoryRule]:
        """Search rules by keywords"""
        try:
            query = """
                SELECT * FROM statutory_rules 
                WHERE """ + " OR ".join(["premise LIKE ?" for _ in keywords])
            
            params = [f"%{keyword}%" for keyword in keywords]
            
            cursor = self.conn.cursor()
            cursor.execute(query, params)
            
            rules = []
            for row in cursor.fetchall():
                rules.append(StatutoryRule(
                    id=row[0],
                    premise=row[1],
                    statute_name=row[2],
                    domain=LegalDomain(row[3]) if row[3] else LegalDomain.GENERAL,
                    category=row[4]
                ))
            
            return rules
        except Exception as e:
            logger.error(f"Error searching rules: {e}")
            return []
    
    def get_rule_count(self) -> int:
        """Get total number of statutory rules"""
        try:
            cursor = self.conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM statutory_rules")
            return cursor.fetchone()[0]
        except Exception as e:
            logger.error(f"Error getting rule count: {e}")
            return 0
    
    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()
            logger.info("Database connection closed")


# Singleton instance
_db_instance: Optional[StatutoryRuleDatabase] = None


def get_statutory_db() -> StatutoryRuleDatabase:
    """Get or create statutory rule database instance"""
    global _db_instance
    if _db_instance is None:
        _db_instance = StatutoryRuleDatabase()
    return _db_instance
