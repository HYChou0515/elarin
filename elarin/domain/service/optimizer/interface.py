from abc import ABC, abstractmethod


class IOptimizerService(ABC):
    @abstractmethod
    def optimize_code(self, source_code: str) -> str:
        """Optimize the given source code and return the optimized code."""
