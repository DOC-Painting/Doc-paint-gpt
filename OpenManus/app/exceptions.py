class TokenLimitExceeded(Exception):
    """Raised when token limits are exceeded."""
    pass


class ToolError(Exception):
    """Raised when a tool execution fails."""
    pass


class HumanInputRequired(Exception):
    """Raised when a tool requires human input to proceed."""
    def __init__(self, question: str):
        self.question = question
        super().__init__(f"Human input required: {question}")
