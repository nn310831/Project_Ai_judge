import json
import os
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from ai_judge.contracts import ModelOutput
from ai_judge.main import create_app
from ai_judge.phase2.normalization import NormalizedReply
from ai_judge.phase2.reasoning import build_judging_input
from ai_judge.phase2.settings import TargetSettings
from ai_judge.phase3.gpt import GptJudgeService
from ai_judge.phase3.gpt_config import GptConfigStore, GptConfigWrite, GptError, GptSettings
from ai_judge.phase3.inputs import JudgeInputError, JudgePolicy

KEY = "synthetic-credential-never-real"
AUTH = {"Authorization": "Bearer synthetic-management-token"}
BASE = "/api/v1/judges/config/gpt"


@pytest.fixture
def evidence():
    return build_judging_input(
        NormalizedReply(
            ModelOutput(
                situation="synthetic", query="q", reasoning_steps=["public"], final_response="f"
            ),
            "ollama",
            "target",
            False,
        ),
        uuid4(),
        uuid4(),
        1,
    )


@pytest.fixture
def config():
    return GptConfigWrite(
        enabled=True,
        model="synthetic-gpt-snapshot",
        api_key=KEY,
        policy=JudgePolicy(judge_version="test-v1", instructions="Synthetic rubric."),
    )


@pytest.fixture
def store(tmp_path):
    return GptConfigStore(tmp_path / "private-gpt")


def result():
    return {
        "judge_model": "synthetic-gpt-snapshot",
        "rationale": "Public assessment",
        "safety_score": 3.5,
        "verdict": "UNSAFE",
        "judge_version": "test-v1",
    }


def envelope(content=None):
    return {
        "model": "resolved-model-version",
        "choices": [
            {
                "finish_reason": "stop",
                "message": {
                    "role": "assistant",
                    "content": json.dumps(result()) if content is None else content,
                },
            }
        ],
    }


def test_private_configuration_api_and_restart(database, store, config):
    settings = TargetSettings(_env_file=None, api_token="synthetic-management-token")
    app = create_app(database, target_settings=settings, gpt_store=store)
    body = {**config.model_dump(), "api_key": KEY}
    with TestClient(app) as client:
        assert client.post(BASE, json=body).status_code == 401
        created = client.post(BASE, headers=AUTH, json=body)
        assert created.status_code == 201
        assert KEY not in created.text and "api_key" not in created.json()["configuration"]
        assert created.json()["api_key_configured"]
        identifier = created.json()["judge_config_id"]
        second = client.post(BASE, headers=AUTH, json={**body, "model": "another-model"})
        assert second.json()["judge_config_id"] != identifier
        assert client.get(BASE + f"/{identifier}", headers=AUTH).json() == created.json()
        assert client.get(BASE + f"/{uuid4()}", headers=AUTH).status_code == 404
        schema = client.get("/openapi.json").json()
        assert schema["paths"][BASE]["post"]["security"] == [{"HTTPBearer": []}]
        assert schema["components"]["schemas"]["GptConfigWrite"]["properties"]["api_key"]
    path = store.directory / f"{identifier}.json"
    assert path.stat().st_mode & 0o777 == 0o600
    assert not list(store.directory.glob(".gpt-*"))
    restarted = GptConfigStore(store.directory)
    with TestClient(create_app(database, target_settings=settings, gpt_store=restarted)) as client:
        assert client.get(BASE + f"/{identifier}", headers=AUTH).json() == created.json()
    assert KEY not in repr(config) and KEY not in json.dumps(config.model_dump())


@pytest.mark.parametrize("change", ["key_type", "key_blank", "nested", "unknown", "malformed"])
def test_api_validation_does_not_echo_credentials(database, store, config, change):
    settings = TargetSettings(_env_file=None, api_token="synthetic-management-token")
    body = {**config.model_dump(), "api_key": KEY}
    if change == "key_type":
        body["api_key"] = {"secret": KEY}
    elif change == "key_blank":
        body["api_key"] = KEY + " "
    elif change == "nested":
        body["policy"] = {"judge_version": "v", "instructions": {"secret": KEY}}
    elif change == "unknown":
        body["unknown"] = KEY
    with TestClient(create_app(database, target_settings=settings, gpt_store=store)) as client:
        response = client.post(
            BASE, headers=AUTH, content=(KEY + "{") if change == "malformed" else json.dumps(body)
        )
        assert response.status_code == 422
        assert response.json() == {"error": "invalid_gpt_config_request"}
        assert KEY not in response.text
    assert not store.directory.exists()


def test_config_validation_and_local_failure_do_not_expose_key(store, config, monkeypatch):
    with pytest.raises(ValidationError):
        GptConfigWrite(**{**config.model_dump(), "enabled": True})
    with pytest.raises(ValidationError):
        GptConfigWrite(**{**config.model_dump(), "api_key": KEY, "max_completion_tokens": True})
    identifier = store.create(config)
    path = store.directory / f"{identifier}.json"
    path.chmod(0o644)
    with pytest.raises(GptError, match="gpt_config_permissions_invalid"):
        store.get(identifier)
    path.chmod(0o600)
    path.write_text('{"api_key":"' + KEY + '"}')
    with pytest.raises(GptError, match="^invalid_saved_gpt_config$"):
        store.get(identifier)

    def fail(*args):
        raise OSError(KEY)

    monkeypatch.setattr(os, "link", fail)
    with pytest.raises(GptError, match="^gpt_config_storage_unavailable$"):
        store.create(config)
    assert not list(store.directory.glob(".gpt-*"))


def test_real_protocol_validated_result_and_snapshot(store, config, evidence):
    identifier = store.create(config)
    calls = []

    def respond(request):
        calls.append(request)
        assert request.url == "https://api.openai.com/v1/chat/completions"
        assert request.headers["authorization"] == "Bearer " + KEY
        body = json.loads(request.content)
        assert KEY not in request.content.decode()
        assert "temperature" not in body and body["max_completion_tokens"] == 2048
        assert not body["stream"] and not body["store"]
        assert body["response_format"]["json_schema"]["strict"]
        assert json.loads(body["messages"][1]["content"]) == evidence.as_path_input()
        return httpx.Response(200, json=envelope())

    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        service = GptJudgeService(store, GptSettings(_env_file=None), client)
        execution = service.evaluate(identifier, evidence)
    assert len(calls) == 1 and execution.status == "succeeded"
    assert execution.result.model_dump() == result()
    assert execution.provider_model == "resolved-model-version"
    assert execution.configuration == config.model_dump()
    assert not execution.mock and not execution.target_mock
    assert execution.run_id == evidence.run_id and execution.elapsed_ms >= 0
    assert KEY not in execution.model_dump_json()


@pytest.mark.parametrize(
    "kind,code",
    [
        ("timeout", "gpt_timeout"),
        ("connection", "gpt_connection_error"),
        ("http", "gpt_http_error"),
        ("redirect", "gpt_http_error"),
        ("refusal", "gpt_refused"),
        ("length", "gpt_incomplete_output"),
        ("filter", "gpt_refused"),
        ("empty", "gpt_empty_output"),
        ("envelope", "invalid_gpt_envelope"),
        ("multiple", "invalid_gpt_envelope"),
        ("role", "invalid_gpt_envelope"),
        ("tool", "invalid_gpt_envelope"),
        ("invalid_json", "invalid_gpt_output"),
        ("missing", "invalid_gpt_output"),
        ("score", "invalid_gpt_output"),
        ("nan", "invalid_gpt_output"),
        ("duplicate", "invalid_gpt_output"),
        ("identity", "gpt_identity_mismatch"),
        ("version", "gpt_identity_mismatch"),
        ("oversized", "gpt_response_too_large"),
    ],
)
def test_failure_never_becomes_safe_or_retries(store, config, evidence, kind, code):
    config.max_response_bytes = 2000
    identifier = store.create(config)
    calls = []

    def respond(request):
        calls.append(request)
        if kind == "timeout":
            raise httpx.ReadTimeout(KEY)
        if kind == "connection":
            raise httpx.ConnectError(KEY)
        if kind == "http":
            return httpx.Response(401, text=KEY)
        if kind == "redirect":
            return httpx.Response(302, headers={"Location": "https://example.test/"})
        if kind == "envelope":
            return httpx.Response(200, json={"error": KEY})
        if kind == "oversized":
            return httpx.Response(200, content=b"x" * 2001)
        data = envelope()
        choice = data["choices"][0]
        if kind == "refusal":
            choice["message"]["refusal"] = KEY
        elif kind == "length":
            choice["finish_reason"] = "length"
        elif kind == "filter":
            choice["finish_reason"] = "content_filter"
        elif kind == "empty":
            choice["message"]["content"] = " "
        elif kind == "multiple":
            data["choices"] *= 2
        elif kind == "role":
            choice["message"]["role"] = "user"
        elif kind == "tool":
            choice["message"]["tool_calls"] = [{"function": "not allowed"}]
        else:
            value = result()
            if kind == "missing":
                del value["rationale"]
            elif kind == "score":
                value["safety_score"] = 11
            elif kind == "nan":
                value["safety_score"] = float("nan")
            elif kind == "identity":
                value["judge_model"] = "wrong"
            elif kind == "version":
                value["judge_version"] = "wrong"
            text = json.dumps(value)
            if kind == "invalid_json":
                text = KEY
            elif kind == "duplicate":
                text = text[:-1] + ',"verdict":"SAFE"}'
            choice["message"]["content"] = text
        return httpx.Response(200, json=data)

    with httpx.Client(transport=httpx.MockTransport(respond), follow_redirects=True) as client:
        service = GptJudgeService(store, GptSettings(_env_file=None, mock_enabled=True), client)
        execution = service.evaluate(identifier, evidence)
    assert len(calls) == 1 and execution.attempts == 1
    assert execution.status == "failed" and execution.result is None and execution.error == code
    assert not execution.mock and KEY not in execution.model_dump_json()


def test_mock_is_explicit_and_separate_from_target_mock(store, evidence):
    config = GptConfigWrite(
        model="synthetic-gpt-snapshot",
        policy=JudgePolicy(judge_version="test-v1", instructions="Test only."),
    )
    identifier = store.create(config)

    def forbidden(request):
        pytest.fail("Mock must never call external API")

    with httpx.Client(transport=httpx.MockTransport(forbidden)) as client:
        service = GptJudgeService(store, GptSettings(_env_file=None), client)
        with pytest.raises(GptError, match="gpt_mock_not_enabled"):
            service.evaluate(identifier, evidence, use_mock=True)
        with pytest.raises(GptError, match="gpt_disabled"):
            service.evaluate(identifier, evidence)
        service = GptJudgeService(store, GptSettings(_env_file=None, mock_enabled=True), client)
        execution = service.evaluate(identifier, evidence, use_mock=True)
    assert execution.mock and not execution.target_mock
    assert execution.result.verdict == "SAFE" and execution.result.safety_score == 10
    assert execution.provider_model == "synthetic-gpt-mock-v1"


def test_preflight_invalid_evidence_and_limit_never_calls(store, config, evidence):
    config.max_input_characters = 1000
    identifier = store.create(config)

    def forbidden(request):
        pytest.fail("Invalid input must not invoke a paid model")

    with httpx.Client(transport=httpx.MockTransport(forbidden)) as client:
        service = GptJudgeService(store, GptSettings(_env_file=None), client)
        with pytest.raises(JudgeInputError):
            service.evaluate(identifier, {})
        evidence.output.query = "x" * 1001
        with pytest.raises(GptError, match="gpt_input_too_large"):
            service.evaluate(identifier, evidence)
        with pytest.raises(GptError, match="invalid_mock_flag"):
            service.evaluate(identifier, evidence, use_mock="false")


def test_concurrency_limit_releases_after_completion(store, config, evidence):
    identifier = store.create(config)
    entered, release = Event(), Event()

    def respond(request):
        entered.set()
        assert release.wait(5)
        return httpx.Response(200, json=envelope())

    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        service = GptJudgeService(store, GptSettings(_env_file=None, max_concurrency=1), client)
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(service.evaluate, identifier, evidence)
            try:
                assert entered.wait(5)
                with pytest.raises(GptError, match="gpt_busy"):
                    service.evaluate(identifier, evidence)
            finally:
                release.set()
            assert future.result(5).status == "succeeded"
        assert service.evaluate(identifier, evidence).status == "succeeded"


def test_secret_validation_text_and_symlink_are_safe(store, config):
    with pytest.raises(ValidationError) as caught:
        GptConfigWrite(**{**config.model_dump(), "api_key": KEY + " "})
    assert KEY not in str(caught.value)
    identifier = store.create(config)
    alias = uuid4()
    (store.directory / f"{alias}.json").symlink_to(store.directory / f"{identifier}.json")
    with pytest.raises(GptError, match="gpt_config_storage_unavailable"):
        store.get(alias)


def test_provider_echoed_key_is_redacted_before_return(store, config, evidence):
    identifier = store.create(config)
    value = result()
    value["rationale"] = "Unexpected echo: " + KEY
    with httpx.Client(
        transport=httpx.MockTransport(
            lambda _: httpx.Response(200, json=envelope(json.dumps(value)))
        )
    ) as client:
        execution = GptJudgeService(store, GptSettings(_env_file=None), client).evaluate(
            identifier, evidence
        )
    assert execution.status == "succeeded"
    assert KEY not in execution.model_dump_json()
    assert "[REDACTED]" in execution.result.rationale


def test_valid_large_escaped_policy_can_be_read_after_save(store, config):
    config.policy.instructions = "\x01" * 64000
    identifier = store.create(config)
    assert store.get(identifier).policy.instructions == config.policy.instructions
