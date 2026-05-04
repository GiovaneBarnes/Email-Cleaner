"""
Decision engine that determines whether to keep, archive, or delete emails.

Uses classification results and guardrails to make safe, explainable decisions.
"""

from typing import List, Optional
from ..models import Email, ActionType, ConfidenceLevel, DecisionResult, ClassificationResult
from ..classifiers.engine import (
    DeterministicRuleClassifier,
    HeuristicScoreClassifier,
    ProtectionListChecker,
)


class DecisionEngine:
    """Makes deletion decisions based on classification results and guardrails."""
    
    def __init__(
        self,
        rule_config_path: Optional[str] = None,
        heuristic_threshold: float = 5.0,
        enable_heuristics: bool = True,
    ):
        """Initialize decision engine.
        
        Args:
            rule_config_path: Path to custom rule configuration
            heuristic_threshold: Score threshold for heuristic classifier
            enable_heuristics: Whether to use heuristic scoring
        """
        self.deterministic = DeterministicRuleClassifier(rule_config_path)
        self.heuristic = HeuristicScoreClassifier(heuristic_threshold)
        self.protector = ProtectionListChecker()
        self.enable_heuristics = enable_heuristics
    
    def decide(self, email: Email) -> DecisionResult:
        """Make a decision about an email.
        
        Args:
            email: Email to make decision for
            
        Returns:
            DecisionResult with action and reasoning
        """
        reasons: List[str] = []
        
        # STEP 1: Check protection list (absolute guardrails)
        if self.protector.should_protect(email):
            return DecisionResult(
                email_id=email.id,
                action=ActionType.KEEP,
                confidence_level=ConfidenceLevel.CRITICAL,
                reasons=["Protected by guardrails"],
                can_restore=False,
            )
        
        # STEP 2: Try deterministic classification
        det_result = self.deterministic.classify(email)
        if det_result and det_result.category == ActionType.DELETE.value:
            return DecisionResult(
                email_id=email.id,
                action=ActionType.DELETE,
                confidence_level=self._score_to_confidence(det_result.confidence),
                reasons=det_result.reasoning,
                can_restore=True,
            )
        
        # STEP 3: Try heuristic classification
        if self.enable_heuristics:
            heur_result = self.heuristic.classify(email)
            if heur_result and heur_result.category == ActionType.DELETE.value:
                # Heuristic matches must have high confidence
                if heur_result.confidence >= 0.8:
                    return DecisionResult(
                        email_id=email.id,
                        action=ActionType.DELETE,
                        confidence_level=self._score_to_confidence(heur_result.confidence),
                        reasons=heur_result.reasoning,
                        can_restore=True,
                    )
        
        # STEP 4: Default to KEEP if no deletion criteria matched
        return DecisionResult(
            email_id=email.id,
            action=ActionType.KEEP,
            confidence_level=ConfidenceLevel.HIGH,
            reasons=["No deletion criteria met"],
            can_restore=False,
        )
    
    def _score_to_confidence(self, score: float) -> ConfidenceLevel:
        """Convert numeric confidence score to confidence level.
        
        Args:
            score: Numeric score 0.0-1.0
            
        Returns:
            ConfidenceLevel
        """
        if score >= 0.95:
            return ConfidenceLevel.CRITICAL
        elif score >= 0.85:
            return ConfidenceLevel.HIGH
        elif score >= 0.70:
            return ConfidenceLevel.MEDIUM
        else:
            return ConfidenceLevel.LOW
    
    def batch_decide(self, emails: List[Email]) -> List[DecisionResult]:
        """Make decisions for a batch of emails.
        
        Args:
            emails: List of emails to process
            
        Returns:
            List of DecisionResult objects
        """
        return [self.decide(email) for email in emails]
