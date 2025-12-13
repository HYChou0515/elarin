import json
from textwrap import dedent

import pytest


@pytest.mark.llm
def test_simple():
    from elarin.di import get_container

    container = get_container()
    llm_service = container.llm_svc()
    text = llm_service.generate_text("Hello, world!")
    assert len(text) > 10


def test_simple2():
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
