from orchestration.ddoe.graph import run_ddoe


def fake_parser(_text):
    return {
        "original_text": _text,
        "claims": [{"id": "claim-1", "text": "Chocolate is delicious", "claim_type": "value"}],
        "premises": [],
        "conclusion": "Chocolate is delicious",
        "assumptions": [],
        "evidence_required": [],
    }


def test_graph_returns_person3_contract_and_claim_traceability():
    def devil_advocate(_state):
        return {
            "findings": ["Consider an alternative perspective."],
            "confidence": 0.8,
            "evidence": [],
            "issues": [],
        }

    def judge(_state):
        return {
            "findings": ["The argument is primarily subjective."],
            "confidence": 0.9,
            "evidence": [],
            "issues": [],
        }

    result = run_ddoe(
        "Chocolate is delicious.",
        parser_fn=fake_parser,
        agent_registry={"devil_advocate": devil_advocate, "debate_judge": judge},
    )
    assert result["argument_graph"]["claims"][0]["id"] == "claim-1"
    assert result["required_agents"] == ["argument_parser", "devil_advocate", "debate_judge"]
    assert result["agent_results"]["devil_advocate"][0]["claim_ids"] == ["claim-1"]
    assert result["agent_results"]["debate_judge"][0]["status"] == "completed"
    assert result["final_output"]["status"] == "completed"


def test_unregistered_selected_agent_is_explicitly_not_configured():
    result = run_ddoe("Chocolate is delicious.", parser_fn=fake_parser)
    assert result["agent_results"]["devil_advocate"][0]["status"] == "not_configured"
    assert result["agent_results"]["debate_judge"][0]["status"] == "not_configured"
    assert result["final_output"]["status"] == "pending"
