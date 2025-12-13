class ElarinError(Exception):
    """Base exception class for Elarin."""

    pass


class SandboxError(ElarinError):
    """Error class for sandbox-related errors."""

    pass


class FileOutsideSandboxError(SandboxError):
    """Error class for sandbox-related errors."""

    pass


class FileNotFoundError(ElarinError):
    pass
