"""Minimal bounded-agent example; uses only a deterministic mock adapter."""
from optic_core.adapters import MockModelAdapter
from optic_core.agent import BoundedAgent
from optic_core.tools import ToolRegistry, ToolSpec


def main() -> None:
    tools = ToolRegistry()
    # Host-defined tool. It is read-only and still requires explicit approval by default.
    tools.register(ToolSpec(
        name="project_status",
        description="Return a static local project status summary.",
        handler=lambda arguments: "OPTIC status: experimental cognitive foundations.",
    ))
    adapter = MockModelAdapter(lambda request: '{"action":"finish","answer":"The mock planner completed this demonstration."}')
    result = BoundedAgent(adapter, tools).run("Summarize the project status.")
    print(result.status, result.answer)


if __name__ == "__main__":
    main()
