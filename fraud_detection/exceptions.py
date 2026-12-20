"""Exception types."""
class FraudError(Exception): pass
class ValidationError(FraudError):
    def __init__(self, errors):
        self.errors = list(errors)
        super().__init__("; ".join(self.errors))
class NotFoundError(FraudError): pass
class InvalidTransitionError(FraudError): pass
class ConfigError(FraudError): pass
