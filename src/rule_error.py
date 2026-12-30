"""Provisional rule IDs on domain failures. Existing ValueError callers still work."""


class RuleError(ValueError):
    def __init__(self, rule_id, message):
        super().__init__(message)
        self.rule_id = rule_id
