def test_simple():
    from elarin.di import Container

    container = Container()
    llm_service = container.llm_svc()
    text = llm_service.generate_text("Hello, world!")
    assert len(text) > 10
