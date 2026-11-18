"""Agent as tools."""

from langchain_core.messages import HumanMessage
from langchain_core.tools import tool


# Head of research
@tool
def researcher(research_claim: str) -> str:
    """Research a claim and report how well the evidence supports it.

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
        A report with an overall verdict (Strong accept, Weak accept, Neutral,
        Weak reject or Strong reject), a verdict and the evidence for each part,
        counter-views and limitations, and sources. If the claim is too vague to
        test, it returns "NEEDS CLARIFICATION: <question>"; ask the user that
        question and call it again with their answer.
    """
    # Imported here to avoid a circular import (agents -> tools -> agents).
    from agenticfactchecker.agents import agent_builder

    return agent_builder("researcher").run([HumanMessage(content=research_claim)])


# Reviewer of the researcher's draft
@tool
def critic(draft_report: str) -> str:
    """Review a draft research report and return its weaknesses.

    Send the complete draft: the claim, each sub-claim with its verdict, and the
    figures with country, year, unit, indicator and provider. The critic has no
    tools and sees only what you send, so anything left out can't be reviewed.

    Call it at least once for every report, and again after you revise the draft
    until it raises nothing material. Its points are things to check, not facts:
    run the checks that matter, and change the verdict where the evidence doesn't
    support it. Keep any point you can't resolve for the report's limitations.

    Args:
        draft_report: The full draft report, including its evidence and verdicts.

    Returns:
        Up to five issues, each with why it matters and a check to run, and a
        closing line on whether the verdict looks too strong, about right or too
        weak. Or says the draft has no material problems.
    """
    # Imported here to avoid a circular import (agents -> tools -> agents).
    from agenticfactchecker.agents import agent_builder

    return agent_builder("critic").run([HumanMessage(content=draft_report)])


# Data finder
@tool
def research_world_bank(sub_claim: str) -> str:
    """Find economic statistics relevant to ONE self-contained claim.

    Use only for claims that economic data (GDP, inflation, unemployment, etc.)
    can test. Not for dates, general knowledge, or opinions.

    The claim may involve several countries or compare them, e.g.
    "UK GDP vs Finland GDP in 1998" or "UK CPI inflation 2019-2021".
    Put the countries, the measure and the time period in the claim. Returns
    figures with units and source URLs, or says that no data is available.
    """
    # Imported here to avoid a circular import (agents -> tools -> agents).
    from agenticfactchecker.agents import agent_builder

    return agent_builder("world_bank").run([HumanMessage(content=sub_claim)])


# Web News finder
@tool
def research_web_news(query: str) -> str:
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
    # Imported here to avoid a circular import (agents -> tools -> agents).
    from agenticfactchecker.agents import agent_builder

    return agent_builder("web_news").run([HumanMessage(content=query)])
