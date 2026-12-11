class AIServiceError(Exception):

    """Base exception for AI service failures."""

    pass


class AIConfigurationError(AIServiceError):

    """AI provider configuration is missing or invalid."""

    pass


class AITimeoutError(AIServiceError):

    """AI provider request exceeded the timeout."""

    pass


class AIRateLimitError(AIServiceError):

    """AI provider usage limit has been reached."""

    pass


class AIProviderError(AIServiceError):

    """AI provider could not process the request."""

    pass


class AIInvalidResponseError(AIServiceError):

    """AI provider returned an invalid response."""

    pass


class AIEmptyResponseError(AIInvalidResponseError):

    """AI provider returned an empty response."""

    pass