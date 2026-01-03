"""
Natural Language Inference (NLI) Engine
Performs compliance checking by comparing contract clauses against statutory rules
"""

import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification
from typing import List, Tuple, Dict, Optional
import numpy as np

from src.models import (
    ContractClause, StatutoryRule, ComplianceAnalysis,
    NLILabel, ComplianceLevel
)
from src.config import config, yaml_config
from src.logger import get_logger

logger = get_logger()


class NLIEngine:
    """Natural Language Inference engine for compliance checking"""
    
    def __init__(self):
        """Initialize NLI model"""
        self.model_name = config.nli_model.model_name
        self.device = "cuda" if config.nli_model.use_gpu and torch.cuda.is_available() else "cpu"
        
        logger.info(f"Initializing NLI model: {self.model_name} on {self.device}")
        
        try:
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
            self.model = AutoModelForSequenceClassification.from_pretrained(self.model_name)
            self.model.to(self.device)
            self.model.eval()
            
            logger.info("NLI model loaded successfully")
        except Exception as e:
            logger.warning(f"Failed to load transformer model: {e}. Using fallback mode.")
            self.model = None
            self.tokenizer = None
        
        # Load thresholds from config
        self.thresholds = config.compliance
        
        # Label mapping
        self.label_map = {
            0: NLILabel.ENTAILMENT,
            1: NLILabel.NEUTRAL,
            2: NLILabel.CONTRADICTION
        }
    
    def analyze_clause(
        self,
        clause: ContractClause,
        statutory_rules: List[StatutoryRule]
    ) -> ComplianceAnalysis:
        """
        Analyze a single contract clause against statutory rules
        
        Args:
            clause: Contract clause to analyze
            statutory_rules: List of relevant statutory rules
            
        Returns:
            ComplianceAnalysis object
        """
        if not statutory_rules:
            return self._create_neutral_analysis(clause)
        
        # Find best matching statutory rule and perform NLI
        best_match = self._find_best_match(clause, statutory_rules)
        
        if not best_match:
            return self._create_neutral_analysis(clause)
        
        rule, nli_label, confidence = best_match
        
        # Determine compliance level
        compliance_level = self._determine_compliance_level(nli_label, confidence)
        
        # Generate explanation
        explanation = self._generate_explanation(
            clause.text, rule.premise, nli_label, confidence, compliance_level
        )
        
        # Generate recommendation
        recommendation = self._generate_recommendation(compliance_level, rule)
        
        return ComplianceAnalysis(
            clause_id=clause.position_index,
            clause_text=clause.text,
            matched_statute=rule.statute_name,
            statutory_reference=rule.premise,
            nli_label=nli_label,
            confidence_score=round(confidence, 3),
            compliance_level=compliance_level,
            explanation=explanation,
            recommendation=recommendation
        )
    
    def _find_best_match(
        self,
        clause: ContractClause,
        statutory_rules: List[StatutoryRule]
    ) -> Optional[Tuple[StatutoryRule, NLILabel, float]]:
        """
        Find the best matching statutory rule for a clause
        
        Returns:
            Tuple of (matched_rule, nli_label, confidence_score) or None
        """
        best_rule = None
        best_label = None
        best_confidence = 0.0
        
        for rule in statutory_rules:
            nli_label, confidence = self._perform_nli(rule.premise, clause.text)
            
            # Prioritize contradictions (violations) with high confidence
            if nli_label == NLILabel.CONTRADICTION and confidence > best_confidence:
                best_rule = rule
                best_label = nli_label
                best_confidence = confidence
            # Then entailments (compliance)
            elif best_label != NLILabel.CONTRADICTION and nli_label == NLILabel.ENTAILMENT and confidence > best_confidence:
                best_rule = rule
                best_label = nli_label
                best_confidence = confidence
            # Finally neutrals (ambiguous)
            elif best_label not in [NLILabel.CONTRADICTION, NLILabel.ENTAILMENT] and confidence > best_confidence:
                best_rule = rule
                best_label = nli_label
                best_confidence = confidence
        
        if best_rule:
            return (best_rule, best_label, best_confidence)
        
        return None
    
    def _perform_nli(self, premise: str, hypothesis: str) -> Tuple[NLILabel, float]:
        """
        Perform Natural Language Inference
        
        Args:
            premise: Statutory rule (premise)
            hypothesis: Contract clause (hypothesis)
            
        Returns:
            Tuple of (NLI label, confidence score)
        """
        if self.model is None or self.tokenizer is None:
            # Fallback: simple keyword matching
            return self._fallback_nli(premise, hypothesis)
        
        try:
            # Tokenize inputs
            inputs = self.tokenizer(
                premise,
                hypothesis,
                return_tensors="pt",
                truncation=True,
                max_length=config.nli_model.max_seq_length,
                padding=True
            )
            
            inputs = {k: v.to(self.device) for k, v in inputs.items()}
            
            # Get model predictions
            with torch.no_grad():
                outputs = self.model(**inputs)
                logits = outputs.logits
                probs = torch.softmax(logits, dim=-1)
            
            # Get predicted label and confidence
            predicted_idx = torch.argmax(probs, dim=-1).item()
            confidence = probs[0][predicted_idx].item()
            
            nli_label = self.label_map.get(predicted_idx, NLILabel.NEUTRAL)
            
            return nli_label, confidence
            
        except Exception as e:
            logger.error(f"NLI inference failed: {e}")
            return self._fallback_nli(premise, hypothesis)
    
    def _fallback_nli(self, premise: str, hypothesis: str) -> Tuple[NLILabel, float]:
        """Fallback NLI using simple keyword matching"""
        premise_lower = premise.lower()
        hypothesis_lower = hypothesis.lower()
        
        # Extract key terms
        premise_words = set(premise_lower.split())
        hypothesis_words = set(hypothesis_lower.split())
        
        # Calculate overlap
        overlap = len(premise_words.intersection(hypothesis_words))
        total = len(premise_words.union(hypothesis_words))
        similarity = overlap / total if total > 0 else 0
        
        # Check for negation patterns
        negation_patterns = ['not', 'no', 'never', 'without', 'except', 'exclude']
        has_negation_premise = any(neg in premise_lower for neg in negation_patterns)
        has_negation_hypothesis = any(neg in hypothesis_lower for neg in negation_patterns)
        
        # Determine label based on similarity and negation
        if similarity > 0.5 and (has_negation_premise != has_negation_hypothesis):
            return NLILabel.CONTRADICTION, 0.6
        elif similarity > 0.5:
            return NLILabel.ENTAILMENT, 0.6
        else:
            return NLILabel.NEUTRAL, 0.5
    
    def _determine_compliance_level(
        self,
        nli_label: NLILabel,
        confidence: float
    ) -> ComplianceLevel:
        """Determine compliance level based on NLI result and confidence"""
        
        if nli_label == NLILabel.CONTRADICTION and confidence >= self.thresholds.contradiction:
            return ComplianceLevel.RED
        elif nli_label == NLILabel.ENTAILMENT and confidence >= self.thresholds.entailment:
            return ComplianceLevel.GREEN
        else:
            return ComplianceLevel.YELLOW
    
    def _generate_explanation(
        self,
        clause_text: str,
        statute_text: str,
        nli_label: NLILabel,
        confidence: float,
        compliance_level: ComplianceLevel
    ) -> str:
        """Generate human-readable explanation"""
        
        explanations = {
            ComplianceLevel.GREEN: (
                f"This clause is compliant with Sri Lankan law. "
                f"It aligns with the statutory requirement: '{statute_text[:100]}...' "
                f"(Confidence: {confidence:.1%})"
            ),
            ComplianceLevel.YELLOW: (
                f"This clause requires legal review. It may be ambiguous or partially compliant. "
                f"Related statutory provision: '{statute_text[:100]}...' "
                f"(Confidence: {confidence:.1%})"
            ),
            ComplianceLevel.RED: (
                f"⚠️ This clause violates Sri Lankan law. "
                f"It contradicts the statutory requirement: '{statute_text[:100]}...' "
                f"This clause is likely unenforceable. (Confidence: {confidence:.1%})"
            )
        }
        
        return explanations.get(compliance_level, "Unable to determine compliance status.")
    
    def _generate_recommendation(
        self,
        compliance_level: ComplianceLevel,
        rule: StatutoryRule
    ) -> str:
        """Generate actionable recommendation"""
        
        recommendations = {
            ComplianceLevel.GREEN: "No action required. Clause is compliant.",
            ComplianceLevel.YELLOW: f"Seek legal advice to clarify this clause. Consider referencing {rule.statute_name} explicitly.",
            ComplianceLevel.RED: f"Remove or revise this clause immediately to comply with {rule.statute_name}. Consult a legal professional."
        }
        
        return recommendations.get(compliance_level, "Review with legal counsel.")
    
    def _create_neutral_analysis(self, clause: ContractClause) -> ComplianceAnalysis:
        """Create neutral analysis when no statutory match found"""
        return ComplianceAnalysis(
            clause_id=clause.position_index,
            clause_text=clause.text,
            matched_statute=None,
            statutory_reference=None,
            nli_label=NLILabel.NEUTRAL,
            confidence_score=0.5,
            compliance_level=ComplianceLevel.YELLOW,
            explanation="No relevant statutory provision found for this clause. Manual review recommended.",
            recommendation="Consult legal counsel to verify compliance."
        )


# Singleton instance
_nli_engine: Optional[NLIEngine] = None


def get_nli_engine() -> NLIEngine:
    """Get or create NLI engine instance"""
    global _nli_engine
    if _nli_engine is None:
        _nli_engine = NLIEngine()
    return _nli_engine
