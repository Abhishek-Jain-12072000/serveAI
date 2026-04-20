"""Tests for contracts."""

import pytest

from serveai.contracts import (
    Contract,
    InputSchema,
    OutputSchema,
    ServiceRequest,
    ServiceResponse,
)


class TestInput(InputSchema):
    topic: str
    max_results: int = 5


class TestOutput(OutputSchema):
    findings: str
    sources: list[str]


def test_contract_from_types():
    contract = Contract.from_types(
        name="research",
        input_type=TestInput,
        output_type=TestOutput,
        description="Research contract",
    )
    assert contract.name == "research"
    assert "properties" in contract.input_schema
    assert "topic" in contract.input_schema["properties"]


def test_contract_validate_input_success():
    contract = Contract.from_types("test", input_type=TestInput)
    assert contract.validate_input({"topic": "AI"}) is True


def test_contract_validate_input_missing_required():
    contract = Contract.from_types("test", input_type=TestInput)
    with pytest.raises(ValueError, match="Missing required input field"):
        contract.validate_input({})


def test_contract_validate_empty_schema():
    contract = Contract(name="empty")
    assert contract.validate_input({"anything": "goes"}) is True


def test_service_request():
    req = ServiceRequest(input={"topic": "AI"}, request_id="123")
    assert req.input["topic"] == "AI"
    assert req.request_id == "123"


def test_service_response():
    resp = ServiceResponse(output="result", status="success", duration_ms=42.5)
    assert resp.output == "result"
    assert resp.duration_ms == 42.5
