"""Run single-turn golden cases and display their answers and traces."""

import asyncio
import sys
from pathlib import Path
from time import perf_counter

from agenticfactchecker.agents.common import close_azure_credential
from agenticfactchecker.evaluation.common import (
    aggregate_metrics,
    calculate_tool_failure_rate,
    check_agent_coverage,
    check_tool_routing,
    check_verdict_accuracy,
    extract_decisions,
    extract_groundedness_context,
    load_dataset,
    run_case,
    save_results,
)
from agenticfactchecker.evaluation.judges import (
    evaluate_coherence,
    evaluate_completeness,
    evaluate_fluency,
    evaluate_groundedness,
    evaluate_relevance,
)
from agenticfactchecker.tools.common import investigation_trace

SPLIT = "val"


async def _run_cases(
    results: list[dict[str, object]],
    metrics: list[dict[str, object]],
    traces: list[dict[str, object]],
    run_directory: Path,
) -> None:
    for case in load_dataset(SPLIT):
        result: dict[str, object] = {
            "id": case["id"],
            "seq_id": case["seq_id"],
            "input": case["input"],
            "status": "running",
        }
        results.append(result)
        trace: dict[str, object] = {"agents": [], "tools": []}
        traces.append({"id": case["id"], "seq_id": case["seq_id"], "trace": trace})

        user_input = case["input"]
        print(f"Case {case['id']}: {user_input}")
        if not isinstance(user_input, str):
            raise ValueError(f"Case {case['id']} input must be a string.")

        started = perf_counter()
        current_trace = investigation_trace.set(trace)
        try:
            response = await run_case(user_input)
        finally:
            investigation_trace.reset(current_trace)
        result["response"] = response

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

        result.update(
            {
                "decisions": decisions,
                "tool_routing": tool_routing,
                "agent_coverage": agent_coverage,
                "decision": verdict_accuracy,
                "tool_failures": tool_failures,
            }
        )

        relevance = evaluate_relevance(user_input, response)
        result["relevance"] = relevance
        relevance_score = relevance.get("relevance")
        if (
            relevance.get("relevance_status") != "completed"
            or isinstance(relevance_score, bool)
            or not isinstance(relevance_score, (int, float))
            or not 1 <= relevance_score <= 5
        ):
            raise ValueError(
                f"Case {case['id']} relevance judgment is invalid: {relevance}"
            )
        print(f"\tRelevance: {relevance_score}/5")

        coherence = evaluate_coherence(user_input, response)
        result["coherence"] = coherence
        coherence_score = coherence.get("coherence")
        if (
            coherence.get("coherence_status") != "completed"
            or isinstance(coherence_score, bool)
            or not isinstance(coherence_score, (int, float))
            or not 1 <= coherence_score <= 5
        ):
            raise ValueError(
                f"Case {case['id']} coherence judgment is invalid: {coherence}"
            )
        print(f"\tCoherence: {coherence_score}/5")

        fluency = evaluate_fluency(response)
        result["fluency"] = fluency
        fluency_score = fluency.get("fluency")
        if (
            fluency.get("fluency_status") != "completed"
            or isinstance(fluency_score, bool)
            or not isinstance(fluency_score, (int, float))
            or not 1 <= fluency_score <= 5
        ):
            raise ValueError(
                f"Case {case['id']} fluency judgment is invalid: {fluency}"
            )
        print(f"\tFluency: {fluency_score}/5")

        context = extract_groundedness_context(trace)
        groundedness_score = None
        if context == "[]":
            groundedness = {
                "groundedness_status": "unavailable",
                "groundedness_reason": "No successful research-tool evidence.",
            }
            print("\tGroundedness: unavailable (no evidence)")
        else:
            groundedness = evaluate_groundedness(response, context)
            result["groundedness"] = groundedness
            groundedness_score = groundedness.get("groundedness")
            if (
                groundedness.get("groundedness_status") != "completed"
                or isinstance(groundedness_score, bool)
                or not isinstance(groundedness_score, (int, float))
                or not 1 <= groundedness_score <= 5
            ):
                raise ValueError(
                    f"Case {case['id']} groundedness judgment is invalid: "
                    f"{groundedness}"
                )
            print(f"\tGroundedness: {groundedness_score}/5")

        required_facts = case["required_report_facts"]
        if not isinstance(required_facts, list) or any(
            not isinstance(fact, str) for fact in required_facts
        ):
            raise ValueError(
                f"Case {case['id']} required report facts must be strings."
            )
        completeness = evaluate_completeness(required_facts, response)
        result["completeness"] = completeness
        completeness_score = completeness.get("completeness")
        if (
            isinstance(completeness_score, bool)
            or not isinstance(completeness_score, (int, float))
            or not 0 <= completeness_score <= 1
        ):
            raise ValueError(
                f"Case {case['id']} completeness judgment is invalid: {completeness}"
            )
        print(f"\tCompleteness: {completeness_score:.2f}")

        result.update(
            {
                "status": "completed",
                "response": response,
                "decisions": decisions,
                "tool_routing": tool_routing,
                "agent_coverage": agent_coverage,
                "decision": verdict_accuracy,
                "tool_failures": tool_failures,
                "relevance": relevance,
                "coherence": coherence,
                "fluency": fluency,
                "groundedness": groundedness,
                "completeness": completeness,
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
                "relevance": relevance_score,
                "coherence": coherence_score,
                "fluency": fluency_score,
                "groundedness": groundedness_score,
                "completeness": completeness_score,
            }
        )
        save_results(
            results,
            [*metrics, aggregate_metrics(metrics)],
            traces,
            split=SPLIT,
            run_directory=run_directory,
        )


async def main() -> None:
    results: list[dict[str, object]] = []
    metrics: list[dict[str, object]] = []
    traces: list[dict[str, object]] = []
    run_directory = save_results(results, metrics, traces, split=SPLIT)
    print(f"Saving results, metrics and traces to {run_directory}", flush=True)
    try:
        await _run_cases(results, metrics, traces, run_directory)
    except BaseException as exc:
        if results and results[-1]["status"] == "running":
            results[-1].update(
                {
                    "status": "failed",
                    "error": {"type": type(exc).__name__, "message": str(exc)},
                }
            )
        save_results(
            results,
            [*metrics, aggregate_metrics(metrics)] if metrics else [],
            traces,
            split=SPLIT,
            run_directory=run_directory,
        )
        print(f"Run aborted; partial output saved to {run_directory}", file=sys.stderr)
        raise
    finally:  # close when finishes
        await close_azure_credential()
    print(f"Saved results, metrics and traces to {run_directory}")


if __name__ == "__main__":
    asyncio.run(main())
