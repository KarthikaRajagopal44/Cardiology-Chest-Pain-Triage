from app.agents.sdk_workflow import build_preop_orchestrator


def test_build_preop_orchestrator_contains_specialist_tools():
    agent = build_preop_orchestrator()
    tool_names = {tool.name for tool in agent.tools}

    assert agent.name == "Cardiology Chest Pain Triage Orchestrator"
    assert {"review_1", "review_2", "review_3", "review_4"}.issubset(tool_names)


def test_compatible_base_url_uses_configured_chat_model(monkeypatch):
    monkeypatch.setenv("OPENAI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai/")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("OPENAI_MODEL", "gemini-2.5-flash")

    agent = build_preop_orchestrator()

    assert agent.model.model == "gemini-2.5-flash"
