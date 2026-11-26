"""Run single-turn golden cases and display their answers and traces."""

import json
from datetime import datetime
from pathlib import Path
from time import perf_counter

from agenticfactchecker.agents import agent_builder
from agenticfactchecker.prompts.decision_verdict import decision_verdict
from agenticfactchecker.utils.pipeline import chat_logic

DATA_FILE = Path(__file__).parent / "data" / "raw.jsonl"
RUNS_DIR = Path(__file__).parent / "runs"


def load_dataset() -> list[dict[str, object]]:
    with DATA_FILE.open(encoding="utf-8") as dataset:
        return [json.loads(line) for line in dataset]


def run_case(user_input: str) -> tuple[str, dict[str, object] | None]:
    orchestrator = agent_builder("orchestrator")
    response, _, trace = chat_logic(user_input, [], orchestrator, collect_trace=True)
    return response, trace


def check_tool_routing(required_tools: object, trace: dict | None) -> dict[str, object]:
    if not isinstance(required_tools, dict) or trace is None:
        raise ValueError(
            "Tool routing requires a tool dictionary and an execution trace."
        )
    called_tools = {record["tool"] for record in trace["tools"]}
    missing_tools = sorted(set(required_tools) - set(called_tools))
    return {"passed": not missing_tools, "missing_tools": missing_tools}


def check_agent_coverage(
    required_agents: object, trace: dict | None
) -> dict[str, object]:
    if not isinstance(required_agents, list) or trace is None:
        raise ValueError(
            "Agent coverage requires an agent list and an execution trace."
        )
    if any(
        not isinstance(record, dict) or not isinstance(record.get("agent"), str)
        for record in required_agents
    ):
        raise ValueError("Each required agent must contain a string agent name.")
    called_agents = {record["agent"] for record in trace["agents"]}
    expected_agents = {record["agent"] for record in required_agents}
    missing_agents = sorted(expected_agents - called_agents)
    return {"passed": not missing_agents, "missing_agents": missing_agents}


def extract_decisions(trace: dict | None) -> list[dict[str, object]]:
    if trace is None:
        raise ValueError("Extracting decisions requires an execution trace.")
    decisions = []
    for record in trace["agents"]:
        if record["agent"] != "decision_verdict":
            continue
        is_overall = record["arguments"].get("is_overall")
        if not isinstance(is_overall, bool):
            raise ValueError("Decision trace requires a boolean is_overall marker.")
        decision = {"claim": record["arguments"]["claim"], "is_overall": is_overall}
        if "error" in record:
            decision["error"] = record["error"]
        else:
            if not isinstance(record.get("result"), str):
                raise ValueError("Decision trace requires a result string.")
            answer = json.loads(record["result"])
            if not isinstance(answer, dict):
                raise ValueError("Decision result must be a JSON object.")
            decision["answer"] = answer
        decisions.append(decision)
    return decisions


def check_verdict_accuracy(
    expected_decision: object, decisions: list[dict[str, object]]
) -> dict[str, object]:
    categories = decision_verdict["verdict"]["criteria"]
    if not isinstance(expected_decision, str) or expected_decision not in categories:
        raise ValueError("Expected overall decision must be a valid verdict category.")
    result: dict[str, object] = {
        "passed": False,
        "expected": expected_decision,
        "result": None,
    }
    for decision in reversed(decisions):
        if decision.get("is_overall") is not True:
            continue
        if "error" in decision:
            result["error"] = decision["error"]
            return result
        answer = decision.get("answer")
        choice = answer.get("choice") if isinstance(answer, dict) else None
        if not isinstance(choice, str) or choice not in categories:
            result["error"] = "Overall decision has no valid choice."
            return result
        return {
            "passed": choice == expected_decision,
            "expected": expected_decision,
            "result": choice,
        }
    result["error"] = "No overall decision was recorded."
    return result


def aggregate_metrics(metrics: list[dict[str, object]]) -> dict[str, object]:
    if not metrics:
        raise ValueError("Cannot aggregate metrics without any cases.")
    aggregate: dict[str, object] = {"id": "agg", "seq_id": "agg"}
    for name in (
        "tool_routing",
        "agent_coverage",
        "latency_seconds",
        "verdict_accuracy",
    ):
        total = 0.0
        for metric in metrics:
            value = metric[name]
            if not isinstance(value, (int, float)):
                raise ValueError(f"Metric {name} must be numeric.")
            total += value
        aggregate[name] = total / len(metrics)
    return aggregate


def save_results(
    results: list[dict[str, object]],
    metrics: list[dict[str, object]],
    traces: list[dict[str, object]],
) -> Path:
    run_id = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    run_directory = RUNS_DIR / run_id
    run_directory.mkdir(parents=True, exist_ok=False)
    results_file = run_directory / "results.json"
    with results_file.open("w", encoding="utf-8") as output:
        json.dump(results, output, indent=2)
    metrics_file = run_directory / "metrics.json"
    with metrics_file.open("w", encoding="utf-8") as output:
        json.dump(metrics, output, indent=2)
    traces_file = run_directory / "traces.jsonl"
    with traces_file.open("w", encoding="utf-8") as output:
        for trace in traces:
            output.write(json.dumps(trace) + "\n")
    return run_directory


def main() -> None:
    results = []
    metrics = []
    traces = []
    for case in load_dataset():
        print(f"Case {case['id']}: {case['input']}")
        user_input = case["input"]
        if not isinstance(user_input, str):
            raise ValueError(f"Case {case['id']} input must be a string.")
        started = perf_counter()
        response, trace = run_case(user_input)
        latency_seconds = perf_counter() - started
        print(f"\tLatency: {latency_seconds:.2f} seconds")
        required_tools = case["required_tools"]
        tool_routing = check_tool_routing(required_tools, trace)
        print(f"\tTool routing: {tool_routing}")
        agent_coverage = check_agent_coverage(case["required_agents"], trace)
        print(f"\tAgent coverage: {agent_coverage}")
        decisions = extract_decisions(trace)
        print(f"\tDecisions: {decisions}")
        verdict_accuracy = check_verdict_accuracy(
            case["expected_overall_decision"], decisions
        )
        print(f"\tVerdict accuracy: {verdict_accuracy}")

        results.append(
            {
                "id": case["id"],
                "seq_id": case["seq_id"],
                "input": user_input,
                "response": response,
                "decisions": decisions,
                "tool_routing": tool_routing,
                "agent_coverage": agent_coverage,
                "decision": verdict_accuracy,
            }
        )
        metrics.append(
            {
                "id": case["id"],
                "seq_id": case["seq_id"],
                "tool_routing": 1 if tool_routing["passed"] else 0,
                "agent_coverage": 1 if agent_coverage["passed"] else 0,
                "latency_seconds": latency_seconds,
                "verdict_accuracy": 1 if verdict_accuracy["passed"] else 0,
            }
        )
        traces.append({"id": case["id"], "seq_id": case["seq_id"], "trace": trace})
    metrics.append(aggregate_metrics(metrics))
    print(
        f"Saved results, metrics and traces to {save_results(results, metrics, traces)}"
    )


if __name__ == "__main__":
    main()
