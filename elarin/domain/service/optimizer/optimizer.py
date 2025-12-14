from pathlib import Path
from elarin.domain.service.llm.interface import ILLMService
from elarin.domain.service.optimizer.interface import IOptimizerService
from elarin.domain.service.sandbox.interface import ISandboxService


class OptimizerService(IOptimizerService):
    def __init__(self, llm_service: ILLMService, sandbox_service: ISandboxService):
        self.llm_service = llm_service
        self.sandbox_service = sandbox_service

    def optimize_code(self, source_code: Path) -> str:
        """Optimize the given source code and return the optimized code."""
        with self.sandbox_service.create_sandbox() as sandbox:
            sandbox_path = sandbox.add_file(source_code, to="./")
            code = sandbox.run_program(sandbox_path)
            if code.return_code != 0:
                raise RuntimeError(f"Code optimization failed: {code.stderr}")
        return source_code.read_text()
