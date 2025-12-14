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
def test_simple_4():
    from elarin.di import get_container

    src = Path(tests.resources.__file__).parent / "exam1.py"

    container = get_container()
    optimizer_service = container.optimizer_svc()
    code = optimizer_service.optimize_code(src)
    assert len(code) > 10
