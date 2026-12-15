"""LR4 agent mode (AC-08-08): finish | lookup_card, at most two calls and one card.

Written through Skill tracker-slice, slice E (docs/ai-log.md AI-17).
"""

import json

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.triage.providers import MockLLM
from app.triage.rules import load_cards
from app.triage.service import TriageService

TITLE = "Навчальна заявка"
TRI03 = "Колір рамки кнопки відрізняється від макета. Кнопка та всі інші функції працюють."
TRI13 = "Після входу користувач бачить чужі приватні заявки. Порушення розмежування доступу підтверджено."
RULES_TRI13 = {"category": "account", "priority": "high", "summary": TRI13}


def suggestion(category, priority, summary="Коротка порада."):
    return {"category": category, "priority": priority, "summary": summary}


def finish(category, priority, summary="Коротка порада."):
    return json.dumps({"action": "finish", "suggestion": suggestion(category, priority, summary)},
                      ensure_ascii=False)


def lookup(card_id):
    return json.dumps({"action": "lookup_card", "card_id": card_id})


@pytest.fixture
def agent_client(db_path):
    def _make(mock):
        return TestClient(create_app(db_path, provider=mock, triage_mode="agent"))

    return _make


def triage_unchanged(client, description):
    issue = client.post("/issues", json={"title": TITLE, "description": description}).json()
    client.post(f"/issues/{issue['id']}/comments", json={"author_id": 1, "text": "Відтворено"})
    before = (client.get(f"/issues/{issue['id']}").json(), client.get(f"/issues/{issue['id']}/comments").json())
    r = client.post(f"/issues/{issue['id']}/triage")
    after = (client.get(f"/issues/{issue['id']}").json(), client.get(f"/issues/{issue['id']}/comments").json())
    assert r.status_code == 200
    assert after == before, "AC-08-01"
    return r.json()


def test_tri03_immediate_finish_one_call_no_cards(agent_client):
    mock = MockLLM(finish("frontend", "low", "Колір рамки кнопки не відповідає макету; функції працюють."))
    body = triage_unchanged(agent_client(mock), TRI03)
    assert body["source"] == "mock" and body["fallback_used"] is False and body["error_code"] is None
    assert body["suggestion"]["category"] == "frontend" and body["suggestion"]["priority"] == "low"
    assert body["retrieved_card_ids"] == []
    assert len(mock.prompts) == 1
    for card in load_cards().values():
        assert card.text not in mock.prompts[0]  # first prompt has IDs only, no card texts


def test_tri13_lookup_account_card_then_finish(agent_client):
    mock = MockLLM(lookup("C-ACCOUNT"), finish("account", "high", "Користувач бачить чужі приватні заявки."))
    body = triage_unchanged(agent_client(mock), TRI13)
    assert body["source"] == "mock" and body["fallback_used"] is False
    assert body["suggestion"]["category"] == "account" and body["suggestion"]["priority"] == "high"
    assert body["retrieved_card_ids"] == ["C-ACCOUNT"]
    assert len(mock.prompts) == 2
    card = load_cards()["C-ACCOUNT"]
    assert card.text not in mock.prompts[0]
    assert "C-ACCOUNT" in mock.prompts[1] and card.text in mock.prompts[1]
    assert "C-ACCOUNT" in mock.prompts[0]  # the list of card IDs is offered in the first prompt


def run(*responses):
    mock = MockLLM(*responses)
    result = TriageService(provider=mock, mode="agent").run(TITLE, TRI13)
    return result, mock


@pytest.mark.parametrize(
    ("responses", "calls", "cards"),
    [
        ((lookup("C-ACCOUNT"), lookup("C-BACKEND")), 2, ["C-ACCOUNT"]),  # repeated lookup: no 3rd call
        (('{"action": "search_web", "query": "x"}',), 1, []),  # unknown action
        ((lookup("C-SECRETS"),), 1, []),  # unknown card id
        (('{"action": "lookup_card", "card_id": "C-ACCOUNT", "path": ".env"}',), 1, []),  # extra field
        (("{",), 1, []),  # not JSON
        ((lookup("C-ACCOUNT"), '{"action": "finish", "suggestion": {"category": "ui"}}'), 2, ["C-ACCOUNT"]),
        ((lookup("C-ACCOUNT"), "Відповідь: account/high"), 2, ["C-ACCOUNT"]),
    ],
    ids=["repeat_lookup", "unknown_action", "unknown_card", "extra_field", "not_json",
         "invalid_finish", "text_after_card"],
)
def test_agent_failures_fall_back_with_invalid_output(responses, calls, cards):
    result, mock = run(*responses)
    assert result.error_code == "invalid_output"
    assert result.source == "rule_based" and result.fallback_used is True
    assert result.suggestion == RULES_TRI13
    assert result.provider_calls == calls == len(mock.prompts)
    assert result.retrieved_card_ids == cards
    assert not mock.responses  # every scripted answer used, nothing more requested


def test_timeout_after_card_falls_back_with_timeout():
    result, mock = run(lookup("C-ACCOUNT"), TimeoutError())
    assert (result.error_code, result.provider_calls, result.retrieved_card_ids) == ("timeout", 2, ["C-ACCOUNT"])
    assert result.suggestion == RULES_TRI13 and len(mock.prompts) == 2


def test_timeout_on_first_call():
    result, _ = run(TimeoutError())
    assert (result.error_code, result.provider_calls, result.retrieved_card_ids) == ("timeout", 1, [])


def test_agent_answer_over_4096_bytes_is_invalid_output():
    result, _ = run(finish("account", "high") + " " * 4096)
    assert result.error_code == "invalid_output" and result.provider_calls == 1


def test_agent_records_actions_and_valid_responses():
    result, _ = run(lookup("C-ACCOUNT"), finish("account", "high"))
    assert result.actions == ["lookup_card", "finish"]
    assert (result.provider_calls, result.valid_responses) == (2, 2)
    assert result.prompt_version == "agent-v1" and result.mode == "agent"


def test_unknown_triage_mode_is_rejected():
    with pytest.raises(ValueError):
        TriageService(provider=None, mode="autonomous")
