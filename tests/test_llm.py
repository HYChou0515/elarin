import pytest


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
