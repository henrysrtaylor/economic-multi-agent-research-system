"""Helpers for running, evaluating and saving golden cases."""

import json
from datetime import datetime
from math import ceil
from pathlib import Path
from statistics import median

from agenticfactchecker.agents import agent_builder
from agenticfactchecker.prompts.decision_verdict import decision_verdict
from agenticfactchecker.utils.pipeline import chat_logic

EVAL_DIR = Path(__file__).resolve().parents[2] / "eval"
DATA_FILE = EVAL_DIR / "data" / "raw.jsonl"
RUNS_DIR = EVAL_DIR / "runs"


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


def calculate_tool_failure_rate(trace: dict | None) -> dict[str, int | float]:
    if trace is None:
        raise ValueError("Tool failure rate requires an execution trace.")
    statuses = [record.get("status") for record in trace["tools"]]
    if any(status not in ("success", "failed") for status in statuses):
        raise ValueError("Tool failure rate requires completed tool-attempt statuses.")
    failed = statuses.count("failed")
    total = len(statuses)
    return {
        "failed_attempts": failed,
        "total_attempts": total,
        "rate": failed / total if total else 0,
    }


def extract_groundedness_context(trace: dict | None) -> str:
    if trace is None:
        raise ValueError("Groundedness context requires an execution trace.")
    evidence_tools = {"get_indicator_data_world_bank", "search_web_news"}
    evidence = []
    seen = set()  # used internally to detect any duplicates
    for record in trace["tools"]:
        if record["tool"] not in evidence_tools:
            continue
        status = record.get("status")
        if status not in ("success", "failed"):
            raise ValueError("Evidence tool records require a completed status.")
        if status == "failed":
            continue
        if not isinstance(record.get("result"), str) or not isinstance(
            record.get("arguments"), dict
        ):
            raise ValueError("Evidence requires parsed arguments and a result string.")
        item = {
            "tool": record["tool"],
            "arguments": record["arguments"],
            "result": record["result"],
        }
        key = json.dumps(item, sort_keys=True, ensure_ascii=False)
        if key not in seen:
            evidence.append(item)
            seen.add(key)
    return json.dumps(evidence, ensure_ascii=False)


def aggregate_metrics(metrics: list[dict[str, object]]) -> dict[str, object]:
    if not metrics:
        raise ValueError("Cannot aggregate metrics without any cases.")
    aggregate: dict[str, object] = {"id": "agg", "seq_id": "agg"}
    for name in (
        "tool_routing",
        "agent_coverage",
        "latency_seconds",
        "verdict_accuracy",
        "relevance",
        "coherence",
        "fluency",
        "groundedness",
        "completeness",
    ):
        values: list[float] = []
        for metric in metrics:
            value = metric[name]
            if name == "groundedness" and value is None:
                continue
            if not isinstance(value, (int, float)):
                raise ValueError(f"Metric {name} must be numeric.")
            values.append(value)
        aggregate[name] = sum(values) / len(values) if values else None
        if name == "latency_seconds":
            ordered = sorted(values)
            aggregate["latency_median_seconds"] = median(ordered)
            aggregate["latency_p95_seconds"] = ordered[ceil(0.95 * len(ordered)) - 1]
            aggregate["latency_max_seconds"] = ordered[-1]
    counts: dict[str, int] = {}
    for name in ("tool_attempts", "failed_tool_attempts"):
        total = 0
        for metric in metrics:
            value = metric[name]
            if not isinstance(value, int) or value < 0:
                raise ValueError(f"Metric {name} must be a non-negative integer.")
            total += value
        counts[name] = total
    aggregate.update(counts)
    aggregate["tool_attempt_failure_rate"] = (
        counts["failed_tool_attempts"] / counts["tool_attempts"]
        if counts["tool_attempts"]
        else 0
    )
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
