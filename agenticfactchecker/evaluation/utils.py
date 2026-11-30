"""Helpers for running, evaluating and saving golden cases."""

import json
from datetime import datetime
from math import ceil
from pathlib import Path
from statistics import median
from tempfile import NamedTemporaryFile

from agenticfactchecker.agents import agent_builder
from agenticfactchecker.prompts.decision_verdict import decision_verdict
from agenticfactchecker.utils.pipeline import chat_logic

EVAL_DIR = Path(__file__).resolve().parents[2] / "eval"
DATA_FILE = EVAL_DIR / "data" / "raw.jsonl"
RUNS_DIR = EVAL_DIR / "runs"


def load_dataset(split: str) -> list[dict[str, object]]:
    if split not in ("val", "test"):
        raise ValueError("Evaluation split must be 'val' or 'test'.")
    with DATA_FILE.open(encoding="utf-8") as dataset:
        cases = [json.loads(line) for line in dataset]
    if any(
        not isinstance(case, dict) or case.get("split") not in ("val", "test")
        for case in cases
    ):
        raise ValueError("Every evaluation case must have split 'val' or 'test'.")
    selected = [case for case in cases if case["split"] == split]
    if not selected:
        raise ValueError(f"No evaluation cases found for split {split!r}.")
    return selected


def run_case(user_input: str) -> str:
    orchestrator = agent_builder("orchestrator")
    response, _ = chat_logic(user_input, [], orchestrator)
    return response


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
    *,
    split: str,
    run_directory: Path | None = None,
) -> Path:
    """Save a snapshot, replacing each file only after its write completes."""
    if split not in ("val", "test"):
        raise ValueError("Evaluation split must be 'val' or 'test'.")
    if run_directory is None:
        run_id = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        run_directory = RUNS_DIR / split / run_id
        run_directory.mkdir(parents=True, exist_ok=False)
    
    for name, records in (
        ("results.json", results),
        ("metrics.json", metrics),
        ("traces.jsonl", traces),
    ):
        temporary_path = None
        try:
            # Write a temporary file so a failed write preserves the previous snapshot.
            with NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=run_directory, delete=False
            ) as output:
                temporary_path = Path(output.name)
                if name == "traces.jsonl":
                    for record in records:
                        output.write(json.dumps(record) + "\n")
                else:
                    json.dump(records, output, indent=2)
            temporary_path.replace(run_directory / name)
        
        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)
    
    return run_directory
