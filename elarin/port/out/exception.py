class ElarinError(Exception):
    """Base exception class for Elarin."""

    pass


class SandboxError(ElarinError):
    """Error class for sandbox-related errors."""

    pass


class FileOutsideSandboxError(SandboxError):
    """Error class for sandbox-related errors."""


class SandboxFileNotFoundError(SandboxError):
    pass


class SandboxFileExistsError(SandboxError):
    pass


class ElarinBugError(ElarinError):
    """Error class for internal bugs in Elarin."""

    pass
