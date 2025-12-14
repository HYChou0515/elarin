from abc import ABC, abstractmethod
from pathlib import Path


class IOptimizerService(ABC):
    @abstractmethod
    def optimize_code(self, source_code: Path, test_case: Path) -> str:
        """Optimize the given source code and return the optimized code."""
