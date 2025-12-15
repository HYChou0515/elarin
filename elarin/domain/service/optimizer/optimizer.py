from collections.abc import Callable
import functools
import inspect
import json
from pathlib import Path
from deepdiff import DeepDiff
import dspy
from msgspec import to_builtins
from elarin.domain.model.sandbox import TrackedRunOutput
from elarin.domain.service.llm.interface import ILLMService
from elarin.domain.service.optimizer.interface import IOptimizerService
from elarin.domain.service.sandbox.interface import ISandbox, ISandboxService
import re
import ast
from func_timeout import func_set_timeout

import subprocess
import tempfile

from typing import ClassVar, List, Dict
import logging

logger = logging.getLogger(__name__)

def as_tool(name: str |Callable| None = None):
    def decorator(func):
        if name is func:
            tool_name = func.__name__
        else:
            tool_name = name or func.__name__
        @functools.wraps(func)
        def wrapped(self, *args, **kwargs):
            logger.info(f"using tool: {tool_name}")
            return func(self, *args, **kwargs)
        wrapped.__tool_name__ = tool_name
        return wrapped
    if callable(name):
        return decorator(name)
    return decorator

class ToolSet:
    """
    A sandboxed file manipulation toolset for AI agents.

    All file operations are restricted to the given workdir.
    Paths escaping the workspace will be rejected.
    """

    _FUNCSET: ClassVar[set[str]|None] = None

    @property
    def func_dict(self) -> dict[str, callable]:
        if self._FUNCSET is None:
            self._FUNCSET = set()

            for attr_name in dir(self):
                attr = getattr(self, attr_name)
                tool_name = getattr(attr, "__tool_name__", None)
                if tool_name:
                    self._FUNCSET.add(tool_name)

        return {name: getattr(self, name) for name in self._FUNCSET}

    def __init__(
        self, sandbox: ISandbox, main_path: Path, code_gold: TrackedRunOutput, data_gold
    ):
        """
        Initialize the toolset with a workspace directory.

        Args:
            workdir: Root directory that all file operations are confined to.
        """
        self.workdir = sandbox.workdir.resolve()
        self.sandbox = sandbox
        self.main_path = main_path.resolve()
        self.code_gold = code_gold
        self.data_gold = data_gold

    def _resolve_path(self, path: str) -> Path:
        p = (self.workdir / path).resolve()
        if not str(p).startswith(str(self.workdir)):
            raise ValueError("Path escapes workspace")
        return p

    def _relative_path(self, path: Path) -> str:
        return str(path.relative_to(self.workdir))

    @as_tool
    def read_file(self, path: str) -> str:
        """
        Read a UTF-8 text file from the workspace.

        Use this tool before attempting to modify a file.
        This tool MUST be called prior to apply_patch or write_file
        unless the file does not yet exist.

        Args:
            path: Relative path to the file.

        Returns:
            Full text content of the file.

        Raises:
            FileNotFoundError: If the file does not exist.
            ValueError: If the path is not a file or escapes the workspace.
        """
        p = self._resolve_path(path)
        if not p.exists():
            raise FileNotFoundError(path)
        if not p.is_file():
            raise ValueError("Not a file")

        return p.read_text(encoding="utf-8")

    @as_tool
    def write_file(self, path: str, content: str) -> None:
        """
        Write full content to a file (overwrite or create).

        Prefer using apply_patch for modifying existing files.
        Use write_file only when creating a new file or performing
        a full rewrite.

        Args:
            path: Relative path to the file.
            content: Complete file content to write.

        Returns:
            None
        """
        p = self._resolve_path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")

    @as_tool
    def apply_patch(self, path: str, diff: str) -> None:
        """
        Apply a unified diff patch to an existing file.

        This is the preferred way to modify files.
        The diff MUST be a valid unified diff that applies cleanly.

        Args:
            path: Relative path to the target file.
            diff: Unified diff string.

        Returns:
            None

        Raises:
            subprocess.CalledProcessError: If the patch fails to apply.
        """
        p = self._resolve_path(path)

        with tempfile.NamedTemporaryFile("w+", delete=False) as f:
            f.write(diff)
            f.flush()
            patch_file = f.name

        try:
            subprocess.run(
                ["patch", str(p), patch_file],
                check=True,
                capture_output=True,
                text=True,
            )
        except subprocess.CalledProcessError as e:
            raise RuntimeError(f"Failed to apply patch: {e.stderr}") from e
        finally:
            Path(patch_file).unlink(missing_ok=True)

    @as_tool
    def list_files(self, path: str = ".", depth: int = 2) -> List[str]:
        """
        List files and directories under a given path with limited depth.

        Use this tool to explore the project structure before reading files.
        Depth limits prevent excessive output.

        Args:
            path: Relative base directory to list from.
            depth: Maximum recursion depth.

        Returns:
            A list of relative file and directory paths.
        """
        base = self._resolve_path(path)
        results: List[str] = []

        def _walk(p: Path, d: int):
            if d < 0:
                return
            for child in p.iterdir():
                results.append(self._relative_path(child))
                if child.is_dir():
                    _walk(child, d - 1)

        _walk(base, depth)
        return results

    @as_tool
    def search(self, pattern: str, path: str = ".") -> List[Dict[str, object]]:
        """
        Search for a regex pattern in text files under a directory.

        This tool can be used instead of reading many files manually.

        Args:
            pattern: Regular expression to search for.
            path: Relative directory path to search within.

        Returns:
            A list of matches, each containing:
            - file: Relative file path
            - line: Line number (1-based)
            - text: Line content
        """
        base = self._resolve_path(path)
        regex = re.compile(pattern)
        matches: List[Dict[str, object]] = []

        for p in base.rglob("*"):
            if not p.is_file():
                continue
            try:
                for i, line in enumerate(p.read_text(encoding="utf-8").splitlines()):
                    if regex.search(line):
                        matches.append(
                            {
                                "file": self._relative_path(p),
                                "line": i + 1,
                                "text": line.strip(),
                            }
                        )
            except Exception:
                pass

        return matches

    @as_tool
    def extract_python_symbols(self, path: str) -> List[Dict[str, object]]:
        """
        Extract top-level Python symbols from a source file.

        This tool helps understand code structure without reading
        the entire file.

        Args:
            path: Relative path to a Python (.py) file.

        Returns:
            A list of symbols, each containing:
            - type: FunctionDef | AsyncFunctionDef | ClassDef
            - name: Symbol name
            - lineno: Line number where the symbol is defined
        """
        p = self._resolve_path(path)
        tree = ast.parse(p.read_text(encoding="utf-8"))

        symbols: List[Dict[str, object]] = []

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                symbols.append(
                    {
                        "type": type(node).__name__,
                        "name": node.name,
                        "lineno": node.lineno,
                    }
                )

        return symbols

    @as_tool
    def test_run(self) -> Dict:
        """
        Run the main program in the sandbox and return the output.
        Returns:
            The tracked run output
            - diff: Path to the diff file if output differs from gold, else None.
            - stdout: Standard output of the program.
            - stderr: Standard error of the program.
            - status_code: Exit status code of the program.
            - cpu_time: CPU time used (core * sec).
            - max_cpu: Maximum CPU usage (in cores).
            - wall_time: Wall clock time taken (sec).
            - memory_time: Memory time used (MB * sec).
            - max_memory: Maximum memory used (MB).
        """

        outpath = self.main_path.parent / "output.json"
        diffpath = self.main_path.parent / "diff.json"
        outpath.unlink(missing_ok=True)
        run_output = self.sandbox.run_program(self.main_path)
        with outpath.open("r") as f:
            data = json.load(f)
        diff = DeepDiff(data, self.data_gold)
        output = to_builtins(run_output)
        if diff:
            with diffpath.open("w") as f:
                json.dump(diff, f, indent=2)
            output["diff"] = diffpath
        else:
            output["diff"] = None
        return output

    @as_tool
    def finish(self, answer: str) -> str:
        """
        Finish the optimization process with a final answer.

        This tool indicates that no further actions are needed.

        Args:
            answer: Final answer or summary.

        Returns:
            The provided answer string.
        """
        return answer


def wrap_function_with_timeout(fn):
    @func_set_timeout(1000)
    def wrapper(*args, **kwargs):
        try:
            return {"return_value": fn(*args, **kwargs), "errors": None}
        except Exception as e:
            return {"return_value": None, "errors": str(e)}

    return wrapper


def fn_metadata(func):
    signature = inspect.signature(func)
    docstring = inspect.getdoc(func) or "No docstring."
    return dict(
        function_name=func.__name__, arguments=str(signature), docstring=docstring
    )


class Agent(dspy.Module):
    def __init__(self, max_steps=100):
        self.max_steps = max_steps
        instructions = "optimize the function to make it run as fast as possible. use apply_patch to modify the code."
        signature = dspy.Signature(
            "question, trajectory, functions -> next_selected_fn, args: dict[str, Any]",
            instructions,
        )
        self.react = dspy.ChainOfThought(signature)

    def forward(self, question, references, functions):
        tools = {fn_name: fn_metadata(fn) for fn_name, fn in functions.items()}
        trajectory = []

        try:
            for _ in range(self.max_steps):
                pred = self.react(
                    question=question,
                    references=references,
                    trajectory=trajectory,
                    functions=tools,
                )
                selected_fn = pred.next_selected_fn.strip('"').strip("'")
                fn_output = wrap_function_with_timeout(functions[selected_fn])(
                    **pred.args
                )
                trajectory.append(
                    dict(
                        reasoning=pred.reasoning,
                        selected_fn=selected_fn,
                        args=pred.args,
                        **fn_output,
                    )
                )

                if selected_fn == "finish":
                    break
        except Exception:
            logger.exception("Agent execution failed.")
            raise

        return dspy.Prediction(
            answer=fn_output.get("return_value", ""), trajectory=trajectory
        )


class OptimizerService(IOptimizerService):
    def __init__(self, llm_service: ILLMService, sandbox_service: ISandboxService):
        self.llm_service = llm_service
        self.sandbox_service = sandbox_service
        self.agent = Agent()

        self.get_evaluate = functools.partial(dspy.Evaluate,
            num_threads=24,
            display_progress=True,
            max_errors=999,
            display_table=True,
            failure_score=-999,
        )

    def optimize_code(self, source_code: Path, test_case: Path) -> str:
        """Optimize the given source code and return the optimized code."""
        with (
            self.sandbox_service.create_sandbox() as sandbox,
            self.llm_service.load_llm(),
        ):
            main_path = sandbox.add_file(source_code)
            sandbox.add_file(test_case)
            output_path = main_path.parent.joinpath("output.json")
            code_gold = sandbox.run_program(main_path)
            with output_path.open("r") as f:
                data_gold = json.load(f)
            examples = []
            toolset = ToolSet(sandbox, main_path, code_gold, data_gold)
            example = dspy.Example(
                question="optimize the function to make it run as fast as possible.",
                answer="I have optimized the code.",
                references=[main_path],
                functions=toolset.func_dict,
            )
            examples.append(example.with_inputs("question", "references", "functions"))

            def metric(example, pred, trace=None):
                output_path.unlink(missing_ok=True)
                code = sandbox.run_program(main_path)
                if code.status_code != 0:
                    return -999
                with output_path.open("r") as f:
                    data = json.load(f)
                if data["data_out"] != data_gold["data_out"]:
                    return -999
                return code_gold.wall_time - code.wall_time
            
            evaluate = self.get_evaluate(
                devset=examples,
                metric=metric,
            )
            eval_result = evaluate(self.agent)
            if eval_result.results[0][2] > 0:
                logger.info("Optimization succeeded.")
                optimized_code = main_path.read_text()
                return optimized_code
            else:
                logger.warning("Optimization did not improve performance.")

        return source_code.read_text()

    def gen_experiment_code(self, prompt: str) -> str:
        """Generate experiment code based on the given prompt."""
        response = self.llm_service.generate_text(prompt)
        return response
