"""
Utility Functions
Helper functions for the compliance checker system
"""

import re
import hashlib
from datetime import datetime
from typing import List, Dict, Any, Optional


def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename for safe storage
    
    Args:
        filename: Original filename
        
    Returns:
        Sanitized filename
    """
    # Remove or replace unsafe characters
    filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
    
    # Limit length
    name, ext = filename.rsplit('.', 1) if '.' in filename else (filename, '')
    if len(name) > 100:
        name = name[:100]
    
    return f"{name}.{ext}" if ext else name


def generate_document_id() -> str:
    """Generate unique document ID"""
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    random_suffix = hashlib.md5(str(datetime.now().timestamp()).encode()).hexdigest()[:6].upper()
    return f"DOC-{timestamp}-{random_suffix}"


def calculate_similarity(text1: str, text2: str) -> float:
    """
    Calculate simple word-based similarity between two texts
    
    Args:
        text1: First text
        text2: Second text
        
    Returns:
        Similarity score (0.0 to 1.0)
    """
    words1 = set(text1.lower().split())
    words2 = set(text2.lower().split())
    
    if not words1 or not words2:
        return 0.0
    
    intersection = len(words1.intersection(words2))
    union = len(words1.union(words2))
    
    return intersection / union if union > 0 else 0.0


def extract_legal_terms(text: str) -> List[str]:
    """
    Extract common legal terms from text
    
    Args:
        text: Input text
        
    Returns:
        List of identified legal terms
    """
    legal_keywords = [
        'agreement', 'contract', 'party', 'parties', 'clause', 'section',
        'employment', 'employer', 'employee', 'termination', 'notice',
        'landlord', 'tenant', 'rent', 'lease', 'premises',
        'consumer', 'buyer', 'seller', 'goods', 'services',
        'liability', 'indemnity', 'warranty', 'obligation', 'breach',
        'compensation', 'damages', 'penalty', 'dispute', 'arbitration'
    ]
    
    text_lower = text.lower()
    found_terms = []
    
    for term in legal_keywords:
        if term in text_lower:
            found_terms.append(term)
    
    return found_terms


def format_confidence_score(score: float) -> str:
    """
    Format confidence score as percentage string
    
    Args:
        score: Confidence score (0.0 to 1.0)
        
    Returns:
        Formatted string (e.g., "87.5%")
    """
    return f"{score * 100:.1f}%"


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """
    Truncate text to maximum length
    
    Args:
        text: Input text
        max_length: Maximum length
        suffix: Suffix to add when truncating
        
    Returns:
        Truncated text
    """
    if len(text) <= max_length:
        return text
    
    return text[:max_length - len(suffix)] + suffix


def parse_clause_reference(text: str) -> Optional[str]:
    """
    Parse clause reference from text (e.g., "Clause 5.2", "Section 3")
    
    Args:
        text: Input text
        
    Returns:
        Extracted reference or None
    """
    patterns = [
        r'clause\s+(\d+\.?\d*)',
        r'section\s+(\d+\.?\d*)',
        r'article\s+(\d+\.?\d*)',
        r'^(\d+\.?\d*)\s'
    ]
    
    text_lower = text.lower()
    
    for pattern in patterns:
        match = re.search(pattern, text_lower)
        if match:
            return match.group(1)
    
    return None


def validate_sri_lankan_statute(statute_name: str) -> bool:
    """
    Validate if statute name is a recognized Sri Lankan law
    
    Args:
        statute_name: Name of statute
        
    Returns:
        True if recognized
    """
    recognized_statutes = [
        "shop and office employees act",
        "industrial disputes act",
        "maternity benefits ordinance",
        "rent act",
        "gratuity act",
        "employees' provident fund act",
        "employees' trust fund act",
        "national minimum wage",
        "consumer affairs authority act",
        "labour laws"
    ]
    
    statute_lower = statute_name.lower()
    
    for recognized in recognized_statutes:
        if recognized in statute_lower:
            return True
    
    return False


def get_risk_level_description(risk_score: float) -> Dict[str, str]:
    """
    Get risk level description based on risk score
    
    Args:
        risk_score: Risk score (0-100)
        
    Returns:
        Dictionary with level, color, and description
    """
    if risk_score < 30:
        return {
            "level": "LOW",
            "color": "green",
            "description": "Document appears largely compliant with minimal legal risks."
        }
    elif risk_score < 70:
        return {
            "level": "MODERATE",
            "color": "orange",
            "description": "Document contains some issues requiring legal review."
        }
    else:
        return {
            "level": "HIGH",
            "color": "red",
            "description": "Document contains significant legal violations. Immediate review required."
        }


def batch_items(items: List[Any], batch_size: int = 10) -> List[List[Any]]:
    """
    Split list into batches
    
    Args:
        items: List of items
        batch_size: Size of each batch
        
    Returns:
        List of batches
    """
    batches = []
    for i in range(0, len(items), batch_size):
        batches.append(items[i:i + batch_size])
    return batches
