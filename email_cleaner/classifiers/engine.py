"""
Email classification engine with three tiers:
1. Deterministic Rules (fast path)
2. Heuristic Scoring
3. LLM Classification (optional)
"""

from typing import Dict, List, Optional, Set
from dataclasses import dataclass
import json
from pathlib import Path

from ..models import Email, ClassificationResult, ActionType


class DeterministicRuleClassifier:
    """Tier 1: Fast, deterministic rule-based classification."""
    
    def __init__(self, config_path: Optional[str] = None):
        """Initialize classifier with rule configuration.
        
        Args:
            config_path: Path to JSON config file with rules
        """
        self.rules = self._load_default_rules()
        if config_path:
            self.rules = self._load_rules_from_file(config_path)
    
    def _load_default_rules(self) -> List[Dict]:
        """Load default deletion rules."""
        return [
            {
                "name": "Social Media Notifications",
                "conditions": {
                    "sender_domain": ["facebookmail.com", "instagram.com", "twitter.com"],
                    "age_days_min": 90,
                },
                "action": ActionType.DELETE.value,
                "confidence": 0.95,
            },
            {
                "name": "Marketing Emails",
                "conditions": {
                    "sender_pattern": ["noreply@*", "newsletter@*"],
                    "age_days_min": 30,
                },
                "action": ActionType.DELETE.value,
                "confidence": 0.85,
            },
            {
                "name": "Subscription Digests",
                "conditions": {
                    "subject_keywords": ["weekly digest", "daily digest", "monthly summary"],
                    "age_days_min": 7,
                },
                "action": ActionType.DELETE.value,
                "confidence": 0.90,
            },
            {
                "name": "Promotions",
                "conditions": {
                    "subject_keywords": ["promotion", "sale", "discount", "special offer"],
                    "age_days_min": 14,
                },
                "action": ActionType.DELETE.value,
                "confidence": 0.85,
            },
        ]
    
    def _load_rules_from_file(self, config_path: str) -> List[Dict]:
        """Load rules from JSON configuration file."""
        with open(config_path, 'r') as f:
            return json.load(f)
    
    def _matches_pattern(self, value: str, pattern: str) -> bool:
        """Check if value matches wildcard pattern."""
        if '*' not in pattern:
            return value == pattern
        
        parts = pattern.split('*')
        if parts[0] and not value.startswith(parts[0]):
            return False
        if parts[-1] and not value.endswith(parts[-1]):
            return False
        
        return True
    
    def _check_condition(self, email: Email, condition: Dict) -> bool:
        """Check if email matches a single condition."""
        if "sender_domain" in condition:
            if email.sender_domain.lower() not in [d.lower() for d in condition["sender_domain"]]:
                return False
        
        if "sender_pattern" in condition:
            if not any(self._matches_pattern(email.sender, p) for p in condition["sender_pattern"]):
                return False
        
        if "age_days_min" in condition:
            if email.age_days < condition["age_days_min"]:
                return False
        
        if "subject_keywords" in condition:
            if not any(kw.lower() in email.subject.lower() for kw in condition["subject_keywords"]):
                return False
        
        return True
    
    def classify(self, email: Email) -> Optional[ClassificationResult]:
        """Classify email using deterministic rules.
        
        Args:
            email: Email to classify
            
        Returns:
            ClassificationResult if a rule matches, None otherwise
        """
        for rule in self.rules:
            conditions = rule.get("conditions", {})
            
            # Check all conditions in AND logic
            if all(self._check_condition(email, conditions)):
                return ClassificationResult(
                    email_id=email.id,
                    category=rule["action"],
                    confidence=rule.get("confidence", 0.8),
                    reasoning=[rule["name"]],
                    scores={},
                )
        
        return None


class HeuristicScoreClassifier:
    """Tier 2: Heuristic scoring for borderline cases."""
    
    def __init__(self, threshold: float = 5.0):
        """Initialize heuristic classifier.
        
        Args:
            threshold: Score threshold for deletion (default 5.0)
        """
        self.threshold = threshold
        self.weights = self._get_default_weights()
    
    def _get_default_weights(self) -> Dict[str, float]:
        """Get default scoring weights."""
        return {
            "has_unsubscribe": 3.0,
            "from_subscription_sender": 4.0,
            "opened_recently": -5.0,  # negative = reduce score
            "has_attachments": -4.0,
            "from_human_sender": -6.0,
            "is_starred": -10.0,
            "has_replies": -5.0,
            "from_important_domain": -8.0,
        }
    
    def classify(self, email: Email) -> Optional[ClassificationResult]:
        """Classify email using heuristic scoring.
        
        Args:
            email: Email to classify
            
        Returns:
            ClassificationResult if score exceeds threshold, None otherwise
        """
        score = 0.0
        reasoning = []
        scores = {}
        
        # Calculate scores
        if email.has_unsubscribe:
            score += self.weights["has_unsubscribe"]
            reasoning.append("contains unsubscribe link")
            scores["unsubscribe"] = self.weights["has_unsubscribe"]
        
        # Check if from known subscription sender
        subscription_domains = [
            "zillow.com", "linkedin.com", "medium.com", "substack.com"
        ]
        if any(domain in email.sender_domain.lower() for domain in subscription_domains):
            score += self.weights["from_subscription_sender"]
            reasoning.append("known subscription sender")
            scores["subscription"] = self.weights["from_subscription_sender"]
        
        if email.opened:
            score += self.weights["opened_recently"]
            reasoning.append("recently opened")
            scores["opened"] = self.weights["opened_recently"]
        
        if email.has_attachments:
            score += self.weights["has_attachments"]
            reasoning.append("has attachments")
            scores["attachments"] = self.weights["has_attachments"]
        
        # Simple heuristic: check if sender looks like a human
        if '@' in email.sender and email.sender.count('.') > 1:
            score += self.weights["from_human_sender"]
            reasoning.append("appears from human sender")
            scores["human"] = self.weights["from_human_sender"]
        
        if email.is_starred:
            score += self.weights["is_starred"]
            reasoning.append("is starred")
            scores["starred"] = self.weights["is_starred"]
        
        if email.thread_count > 1:
            score += self.weights["has_replies"]
            reasoning.append("has replies in thread")
            scores["replies"] = self.weights["has_replies"]
        
        # Important domains
        important_domains = ["bank", "tax", "hr", "legal", "employer"]
        if any(domain in email.sender_domain.lower() for domain in important_domains):
            score += self.weights["from_important_domain"]
            reasoning.append("from important domain")
            scores["important"] = self.weights["from_important_domain"]
        
        # Determine action based on score
        if score >= self.threshold:
            confidence = min(1.0, (score / self.threshold) * 0.9)  # Cap at 0.9
            return ClassificationResult(
                email_id=email.id,
                category=ActionType.DELETE.value,
                confidence=confidence,
                reasoning=reasoning,
                scores=scores,
            )
        
        return None


class ProtectionListChecker:
    """Check emails against protection lists."""
    
    def __init__(self):
        """Initialize protection checker."""
        self.protected_domains = {
            "bank", "paypal", "amazon", "apple", "google", "microsoft",
            "irs", "tax", "legal", "hr", "hr-"
        }
        self.protected_keywords = {
            "receipt", "invoice", "bill", "tax", "refund", "confirmation",
            "security", "password", "verification", "important"
        }
    
    def should_protect(self, email: Email) -> bool:
        """Check if email should be protected from deletion.
        
        Args:
            email: Email to check
            
        Returns:
            bool: True if email should be protected
        """
        # Check labels
        if any(label.lower() in ["important", "starred"] for label in email.labels):
            return True
        
        # Check if starred
        if email.is_starred:
            return True
        
        # Check protected domains
        if any(domain in email.sender_domain.lower() for domain in self.protected_domains):
            return True
        
        # Check protected keywords in subject
        if any(kw.lower() in email.subject.lower() for kw in self.protected_keywords):
            return True
        
        # Check attachments (by config, but generally protect)
        if email.has_attachments:
            return True
        
        # Check if email has replies/is part of conversation
        if email.thread_count > 1:
            return True
        
        return False
