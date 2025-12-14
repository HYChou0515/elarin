import json
from pathlib import Path
from textwrap import dedent
import tests.resources
import pytest


def test_simple2():
    """測試建立sandbox並執行簡單的python程式碼"""
    from elarin.di import get_container

    container = get_container()
    container.config.sandbox.python.from_value("==3.12.*")
    container.config.sandbox.dependencies.from_value(["numpy>=2,<3"])
    sandbox_svc = container.sandbox_svc()
    with sandbox_svc.create_sandbox() as sandbox:
        result = sandbox.run_code(
            dedent("""
            import sys
            import numpy as np
            import json
            print(json.dumps({
                "python_version": ".".join(map(str, sys.version_info[:2])),
                "numpy_version": np.__version__,
            }))
        """)
        )
        assert result.status_code == 0
        out = json.loads(result.stdout)
        assert out["python_version"] == "3.12"
        assert out["numpy_version"].startswith("2.")


def test_simple4():
    """測試執行指定的python module檔案"""
    from elarin.di import get_container

    src = Path(tests.resources.__file__).parent / "exam1.py"

    container = get_container()
    sandbox_svc = container.sandbox_svc()
    with sandbox_svc.create_sandbox() as sandbox:
        dst = sandbox.add_file(src)
        result = sandbox.run_program(dst)
        assert result.status_code == 0
        out = json.loads(result.stdout)
        assert out == 3


def test_add_file():
    from elarin.di import get_container
    from elarin.port.out.exception import (
        SandboxFileExistsError,
        FileOutsideSandboxError,
    )

    src = Path(tests.resources.__file__).parent / "exam1.py"

    container = get_container()
    sandbox_svc = container.sandbox_svc()
    with sandbox_svc.create_sandbox() as sandbox:
        dst = sandbox.add_file(src)
        assert dst.name == "exam1.py"
        with pytest.raises(SandboxFileExistsError):
            sandbox.add_file(src, ".")
        with pytest.raises(SandboxFileExistsError):
            sandbox.add_file(src, "./")
        with pytest.raises(SandboxFileExistsError):
            sandbox.add_file(src, "./exam1.py")
        dst = sandbox.add_file(src, "./exam2.py")
        assert dst.name == "exam2.py"
        with pytest.raises(FileOutsideSandboxError):
            sandbox.add_file(src, "../../")
        dst = sandbox.add_file(src, "subdir/")
        assert dst.name == "exam1.py"
        assert dst.parent.name == "subdir"
