import json
import pytest

from pathlib import Path
import tests.resources


@pytest.mark.llm
def test_simple():
    from elarin.di import get_container

    container = get_container()
    llm_service = container.llm_svc()
    text = llm_service.generate_text("Hello, world!")
    assert len(text) > 10


@pytest.mark.llm
def test_simple_2():
    from elarin.di import get_container

    container = get_container()
    llm_service = container.llm_svc()
    text = llm_service.question_answer("who are you")
    assert len(text) > 10


@pytest.mark.llm
def test_simple_3():
    from elarin.di import get_container

    container = get_container()
    llm_service = container.llm_svc()
    text = llm_service.question_answer("who are you")
    assert len(text) > 10


@pytest.mark.llm
def test_simple_4(tmpdir: Path):
    from elarin.di import get_container

    tmpdir = Path(tmpdir)
    src = Path(tests.resources.__file__).parent / "exam1.py"
    test_case = tmpdir.joinpath("input.json")
    with test_case.open("w") as f:
        json.dump(
            {
                "data_in": [
                    "abcabcbb",
                    "abcabcbb" * 100,
                ]
            },
            f,
        )
    container = get_container()
    optimizer_service = container.optimizer_svc()
    code = optimizer_service.optimize_code(src, test_case)
    assert len(code) > 10


if __name__ == "__main__":
    import tempfile

    with tempfile.TemporaryDirectory() as d:
        test_simple_4(d)
