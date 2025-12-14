from abc import ABC, abstractmethod
from contextlib import AbstractContextManager
from pathlib import Path
from elarin.domain.model.sandbox import TrackedRunOutput


class ISandbox(ABC):
    """Interface for a sandbox environment.

    A sandbox is a working environment isolated from the host system.
    A sandbox has one python interpreter and its own set of dependencies.
    """

    @abstractmethod
    def run_code(self, code: str) -> TrackedRunOutput:
        """Run the given code in the sandbox and return the output."""

    @property
    @abstractmethod
    def workdir(self) -> Path:
        """Return the working directory path inside the sandbox."""

    @abstractmethod
    def add_file(self, filepath: Path, to: str = "./") -> Path:
        """Add a file to the sandbox and return the path inside the sandbox.

        to: str
            Destination path inside the sandbox.
            If exists as a directory or ends with '/',
            add file to the directory inside the sandbox.

            If exists as a file, raise SandboxFileExistsError.

            Otherwise, add file with the given name inside the sandbox.

        Raises FileOutsideSandboxError if the destination path is outside the sandbox.
        Raises SandboxFileExistsError if the destination file already exists inside the sandbox.
        """

    @abstractmethod
    def run_program(self, filepath: Path) -> TrackedRunOutput:
        """Run a program file inside the sandbox and return the output.

        Will run like `python <filepath>`.

        Raises FileOutsideSandboxError if the file does not exist inside the sandbox.
        """


class ISandboxService(ABC):
    @abstractmethod
    def create_sandbox(self) -> AbstractContextManager[ISandbox]:
        """Create and return new sandbox."""
