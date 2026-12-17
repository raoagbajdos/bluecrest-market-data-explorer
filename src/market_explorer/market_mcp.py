"""Read-only tools bound to one trusted startup snapshot; stdout is MCP only."""

from datetime import date
from typing import Literal

from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel, ConfigDict, Field

from market_explorer import analytics, market_service
from market_explorer.data import load_dataset

Metric = Literal["price_change", "max_drawdown", "volatility"]


class Calculation(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    symbol: str = Field(min_length=1, max_length=24, pattern=r"^[A-Z0-9_-]+$")
    start: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    end: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    metrics: list[Metric] = Field(min_length=1, max_length=3)


class Comparison(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    symbols: list[str] = Field(min_length=1, max_length=8)
    start: str
    end: str
    metrics: list[Metric] = Field(min_length=1, max_length=3)


def validate_request(name, arguments):
    if name == "describe_dataset":
        if arguments:
            raise ValueError("describe_dataset accepts no arguments")
        return {}
    schemas: dict[str, type[Calculation | Comparison]] = {
        "calculate_metrics": Calculation,
        "compare_symbols": Comparison,
    }
    schema = schemas.get(name)
    if schema is None:
        raise ValueError("Unsupported tool")
    request = schema.model_validate(arguments)
    symbols = [request.symbol] if isinstance(request, Calculation) else request.symbols
    for symbol in symbols:
        Calculation(symbol=symbol, start=request.start, end=request.end, metrics=request.metrics)
    if date.fromisoformat(request.start) > date.fromisoformat(request.end):
        raise ValueError("start must be before end")
    return request.model_dump()


def dispatch(snapshot, name, arguments):
    args = validate_request(name, arguments)
    if name == "describe_dataset":
        return analytics.describe(snapshot)
    if name == "calculate_metrics":
        return market_service.calculate(snapshot, **args)
    return market_service.compare(snapshot, **args)


def main():
    snapshot = load_dataset()
    server = FastMCP("BlueCrest synthetic market data")

    @server.tool()
    def describe_dataset() -> dict:
        """Describe the approved synthetic snapshot."""
        return dispatch(snapshot, "describe_dataset", {})

    @server.tool()
    def calculate_metrics(request: Calculation) -> dict:
        """Calculate approved metrics within a selected observation window."""
        return dispatch(snapshot, "calculate_metrics", request.model_dump())

    @server.tool()
    def compare_symbols(request: Comparison) -> dict:
        """Compare at most eight symbols using the same selected window."""
        return dispatch(snapshot, "compare_symbols", request.model_dump())

    # SDK v1 generated wrapper models otherwise ignore unknown top-level fields.
    # Pinned SDK integration tests cover this version-specific boundary.
    for name in ("describe_dataset", "calculate_metrics", "compare_symbols"):
        tool = server._tool_manager.get_tool(name)
        assert tool is not None
        tool.fn_metadata.arg_model.model_config["extra"] = "forbid"
        tool.fn_metadata.arg_model.model_rebuild(force=True)
    server.run(transport="stdio")


if __name__ == "__main__":
    main()
