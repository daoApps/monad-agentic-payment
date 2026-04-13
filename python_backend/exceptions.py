class AgentWalletError(Exception):
    """Base exception for Agent Wallet."""
    pass

class PolicyLimitExceededError(AgentWalletError):
    """Raised when a payment exceeds single or daily limits."""
    pass

class AgentNotActiveError(AgentWalletError):
    """Raised when the agent is not active or authorized for the Safe."""
    pass

class TransactionFailedError(AgentWalletError):
    """Raised when the transaction fails to broadcast or revert on chain."""
    pass
