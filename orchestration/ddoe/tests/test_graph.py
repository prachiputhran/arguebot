from orchestration.ddoe.graph import run_ddoe

def fake_parser(text):
    return {"original_text": text, "claims": [{"id": "claim-1", "text": "Chocolate is delicious", "claim_type": "value"}], "premises": [], "conclusion": "Chocolate is delicious", "assumptions": [], "evidence_required": []}

def test_graph_runs_parser_agents_and_judge():
    def devil_advocate(_state):
        return {"findings": ["Consider another perspective."], "confidence": 0.8}
    def judge(_state):
        return {"findings": ["Primarily subjective."], "confidence": 0.9}
    result = run_ddoe("Chocolate is delicious.", parser_fn=fake_parser, agent_registry={"devil_advocate": devil_advocate, "debate_judge": judge})
    assert result["argument_graph"]["claims"][0]["id"] == "claim-1"
    assert result["required_agents"] == ["argument_parser", "devil_advocate", "debate_judge"]
    assert result["agent_results"]["devil_advocate"][0]["claim_ids"] == ["claim-1"]
    assert result["agent_results"]["debate_judge"][0]["status"] == "completed"
    assert result["final_output"]["status"] == "completed"

def test_missing_handlers_are_reported_not_faked_as_success():
    result = run_ddoe("Chocolate is delicious.", parser_fn=fake_parser, agent_registry={})
    assert result["agent_results"]["devil_advocate"][0]["status"] == "not_configured"
    assert result["agent_results"]["debate_judge"][0]["status"] == "not_configured"
    assert result["final_output"]["status"] == "pending"

def test_handler_failure_is_captured():
    def broken(_state):
        raise RuntimeError("agent unavailable")
    result = run_ddoe("Chocolate is delicious.", parser_fn=fake_parser, agent_registry={"devil_advocate": broken})
    assert result["agent_results"]["devil_advocate"][0]["status"] == "failed"
    assert "RuntimeError" in result["agent_results"]["devil_advocate"][0]["issues"][0]
