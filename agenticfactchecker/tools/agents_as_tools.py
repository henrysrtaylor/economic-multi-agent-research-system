"""Agent as tools.

Does not count towards tool budget.
"""

from langchain_core.messages import HumanMessage
from langchain_core.tools import tool
from mcp import Client

from agenticfactchecker.mcp.adapter import MCPToolAdapter
from agenticfactchecker.mcp.client import discover_tools, mcp_to_openai_tools
from agenticfactchecker.tools.common import get_required_env


async def _run_mcp_agent(agent_name: str, user_input: str) -> str:
    # Imported here to avoid a circular import (agents -> tools -> agents).
    from agenticfactchecker.agents import agent_builder

    agent = agent_builder(agent_name)
    async with agent.client:
        host = get_required_env("MCP_HOST")
        port = int(get_required_env("MCP_PORT"))
        async with Client(f"http://{host}:{port}/mcp") as client:
            tools = await discover_tools(client, agent.mcp_tool_names)
            agent.tool_schemas = mcp_to_openai_tools(tools)
            agent.tools_by_name = {
                tool.name: MCPToolAdapter(name=tool.name, client=client)
                for tool in tools
            }
            return await agent.run([HumanMessage(content=user_input)])


# Decision model. Evaluates evidence and provides probability.
@tool
async def decision_verdict(claim: str, evidence_report: str, is_overall: bool) -> str:
    """Assign an evidence-based verdict to a claim after research and review.

    Use after the researcher has gathered evidence and addressed material critic
    feedback. This tool classifies the supplied evidence; it does not search,
    open source URLs, verify source authenticity or provide written reasoning.
    Do not use it as a substitute for research or to resolve a clarification
    request or failed research call.

    The orchestrator must call this separately for the overall claim and every
    distinct sub-claim, using the full reviewed report for each. Present the
    returned choice, its probability and all five category probabilities for
    each target. Do not infer the overall result from sub-claim results.

    The decision model cannot see the conversation or previous tool results.
    Send the complete claim and a self-contained evidence report. Remove proposed
    verdicts and verdict probabilities from the report to reduce anchoring, but
    preserve the findings, analysis, conflicting evidence and limitations.
    Do not selectively omit evidence to encourage a particular verdict.

    Args:
        claim: The original claim written in full, including its subject,
            countries, period and any user clarification. Preserve qualifiers
            such as 'always', 'significantly' or 'caused'; do not weaken the
            claim to fit the evidence.
        evidence_report: The research findings and analysis without a proposed
            verdict. Include figures with units, countries, years, indicators
            and providers; reported statements with attribution and relevant
            passages; supporting source URLs and available dates; calculations,
            assumptions, methodology caveats, contradictions and missing data.
            Label estimates, proxies and unavailable metadata explicitly.
        is_overall: True for the complete original claim, False for a sub-claim.
            This marks the call in the trace; it is not sent to the decision model.

    Returns:
        A JSON string containing the decision answer: a choice from Strong
        accept, Weak accept, Neutral, Weak reject or Strong reject, with the
        model's probabilities for the options. These describe classification
        of the supplied evidence, not independently verified probabilities that
        the claim is true. Neutral can reflect insufficient or conflicting
        evidence. The response is not a new source or an explanation.

    If the call fails, report that no decision was obtained; do not invent one.
    If evidence materially changes, submit the revised report rather than
    repeatedly classifying the same report to obtain a preferred verdict.
    """
    # Imported here to avoid a circular import (agents -> tools -> agents).
    from agenticfactchecker.agents import decision_verdict_builder

    agent = decision_verdict_builder()

    # async 'with' closes the openai client as soon as the block exits
    async with agent.client:
        return await agent.run(claim, evidence_report)


# Head of research
@tool
async def researcher(research_claim: str) -> str:
    """Research a claim and return reviewed evidence without verdicts.

    Pass the whole claim, even if it has several parts (for example "the UK
    economy is bigger than Finland's and growing faster"). The researcher splits
    it up itself, so do not split it first. Do not use this for greetings,
    questions about how this application works, or anything you can answer from
    the conversation.

    The researcher cannot see the conversation, so state the claim in full:
    the subject, countries, measure and time period, plus any context from the
    user that changes what the claim means.

    Args:
        research_claim: The claim to test, written so it makes sense on its own.

    Returns:
        A reviewed evidence report with the complete claim, identified
        sub-claims, their logical relationships, source-linked findings,
        counter-views, limitations and assumptions. It contains no verdicts or
        confidence scores. The orchestrator must call decision_verdict for the
        overall claim and every distinct sub-claim. If the claim is too vague to
        test, it returns "NEEDS CLARIFICATION: <question>"; ask the user that
        question and call it again with their answer.
    """
    # Imported here to avoid a circular import (agents -> tools -> agents).
    from agenticfactchecker.agents import agent_builder
    from agenticfactchecker.chat.config import ChatConfig
    from agenticfactchecker.tools.common import researcher_tool_budget

    if type(ChatConfig.MAX_RESEARCHER_TOOL_CALLS) is not int or (
        ChatConfig.MAX_RESEARCHER_TOOL_CALLS <= 0
    ):
        raise ValueError("The researcher tool budget must be a positive integer.")
    with researcher_tool_budget.set(
        {"remaining": ChatConfig.MAX_RESEARCHER_TOOL_CALLS}
    ):
        agent = agent_builder("researcher")
        # async 'with' closes the openai client as soon as the block exits
        async with agent.client:
            return await agent.run([HumanMessage(content=research_claim)])


# Reviewer of the researcher's draft
@tool
async def critic(draft_report: str) -> str:
    """Review a draft research report and return its weaknesses.

    Send the complete draft: the claim, each identified sub-claim, and the
    figures with country, year, unit, indicator and provider. The critic has no
    tools and sees only what you send, so anything left out can't be reviewed.

    Call it at least once for every report, and again after you revise the draft
    when material evidence or analysis changes, up to three calls total.
    Its points are things to check, not facts: run the checks that matter and
    correct unsupported analysis. Keep unresolved points in the limitations.
    Neither the researcher nor the critic assigns verdicts or confidence scores.

    Args:
        draft_report: The full evidence report, including sources and caveats,
            without proposed verdicts or confidence scores.

    Returns:
        Up to five issues, each with why it matters and a check to run, and a
        closing line on readiness for the decision agent or material unresolved
        issues. Or says the draft has no material problems.
    """
    # Imported here to avoid a circular import (agents -> tools -> agents).
    from agenticfactchecker.agents import agent_builder

    agent = agent_builder("critic")

    # async 'with' closes the openai client as soon as the block exits
    async with agent.client:
        return await agent.run([HumanMessage(content=draft_report)])


# Data finder for world bank stats
@tool
async def research_world_bank(sub_claim: str) -> str:
    """Find economic statistics for a self-contained evidence request.

    Use only for claims that economic data (GDP, inflation, unemployment, etc.)
    can test. Not for dates, general knowledge, or opinions.

    Group related statistical needs for the same countries and period in one
    request, even if they support several sub-claims. For example, request UK
    GDP levels, growth, relevant per-person measures and migration trends for
    2022-2026 together, not in separate calls for each indicator. The specialist
    browses the catalogue, selects indicators and looks up country codes.

    The request may involve several countries or compare them, e.g.
    "UK GDP vs Finland GDP in 1998" or "UK CPI inflation 2019-2021".
    Put the countries, the measure and the time period in the claim. Returns
    figures with units and source URLs, or says that no data is available.
    """
    return await _run_mcp_agent("world_bank", sub_claim)


# Data finder for Web and News
@tool
async def research_web_news(query: str) -> str:
    """Ask the web and news research agent to investigate a claim or question.

    Use for current events or claims requiring web sources rather than only
    structured economic statistics. The agent cannot see the conversation, so
    include the full claim, relevant people or organisations, countries and
    time period. Specify dates when recency matters.

    Args:
        query: A self-contained claim or research question, including any
            context needed to find relevant evidence.

    Returns:
        The web and news agent's response to the query. Check its cited sources,
        dates and limitations before using it to support a verdict.
    """
    return await _run_mcp_agent("web_news", query)
