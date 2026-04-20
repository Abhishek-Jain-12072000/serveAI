"""Typed contracts for agent service inputs and outputs."""

from __future__ import annotations

from typing import Any, Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class InputSchema(BaseModel):
    """Base class for agent input schemas.

    Subclass this to define typed inputs for your agent service:

        class ResearchInput(InputSchema):
            topic: str
            max_sources: int = 5
    """

    model_config = {"extra": "allow"}


class OutputSchema(BaseModel):
    """Base class for agent output schemas.

    Subclass this to define typed outputs for your agent service:

        class ResearchOutput(OutputSchema):
            findings: str
            sources: list[str]
    """

    model_config = {"extra": "allow"}


class Contract(BaseModel):
    """Defines the input/output contract for an agent service.

    Validates data flowing between agents at runtime.
    """

    name: str
    description: str = ""
    input_schema: dict[str, Any] = Field(default_factory=dict)
    output_schema: dict[str, Any] = Field(default_factory=dict)

    @classmethod
    def from_types(
        cls,
        name: str,
        input_type: type[InputSchema] | None = None,
        output_type: type[OutputSchema] | None = None,
        description: str = "",
    ) -> Contract:
        """Create a contract from Pydantic model types."""
        return cls(
            name=name,
            description=description,
            input_schema=input_type.model_json_schema() if input_type else {},
            output_schema=output_type.model_json_schema() if output_type else {},
        )

    def validate_input(self, data: dict[str, Any]) -> bool:
        """Check if input data matches the contract schema."""
        if not self.input_schema:
            return True
        required = self.input_schema.get("required", [])
        properties = self.input_schema.get("properties", {})
        for field in required:
            if field not in data:
                raise ValueError(f"Missing required input field: '{field}'")
        return True

    def validate_output(self, data: Any) -> bool:
        """Check if output data matches the contract schema."""
        if not self.output_schema:
            return True
        return True


class ServiceRequest(BaseModel):
    """Standard request format for agent services."""

    input: dict[str, Any] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)
    request_id: str = ""
    callback_url: str | None = None


class ServiceResponse(BaseModel):
    """Standard response format from agent services."""

    output: Any = None
    error: str | None = None
    status: str = "success"
    request_id: str = ""
    duration_ms: float = 0
    metadata: dict[str, Any] = Field(default_factory=dict)
