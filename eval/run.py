"""Run single-turn golden cases and display their answers and traces."""

from time import perf_counter

from eval.utils import (
    aggregate_metrics,
    calculate_tool_failure_rate,
    check_agent_coverage,
    check_tool_routing,
    check_verdict_accuracy,
    extract_decisions,
    load_dataset,
    run_case,
    save_results,
)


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
        tool_failures = calculate_tool_failure_rate(trace)
        print(f"\tTool-attempt failures: {tool_failures}")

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
                "tool_failures": tool_failures,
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
                "tool_attempts": tool_failures["total_attempts"],
                "failed_tool_attempts": tool_failures["failed_attempts"],
                "tool_attempt_failure_rate": tool_failures["rate"],
            }
        )
        traces.append({"id": case["id"], "seq_id": case["seq_id"], "trace": trace})
    metrics.append(aggregate_metrics(metrics))
    print(
        f"Saved results, metrics and traces to {save_results(results, metrics, traces)}"
    )


if __name__ == "__main__":
    main()
