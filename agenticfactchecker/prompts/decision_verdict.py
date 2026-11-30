"""Provide prompt for decision model in decision format."""

decision_verdict = {
    "verdict": {
        "type": "choice",
        "instructions": (
            "Assess the original claim using only the supplied evidence. "
            "Check dates, units, scope and limitations. "
            "Use state.current_date as today's date; distinguish forecasts and "
            "incomplete current-year data from actuals, not as future-year data. "
            "Do not treat missing evidence as evidence against the claim. "
            "Classify only the claim in state.claim, whether it is an overall "
            "claim or a sub-claim; the report may contain evidence for other parts. "
            "Preserve the claim's qualifiers and distinguish direct evidence from "
            "proxies, estimates and unsupported causal inferences. "
            "For an overall claim, assess how its parts relate: 'and' requires "
            "all parts, while 'or' requires at least one. Do not average support "
            "across parts or let one supported part conceal a contradicted part."
        ),
        "criteria": {
            "Strong accept": "Direct, reliable evidence supports the claim.",
            "Weak accept": "Evidence leans towards support, with material caveats.",
            "Neutral": "Evidence is insufficient, balanced or conflicting.",
            "Weak reject": "Evidence leans against the claim, with material caveats.",
            "Strong reject": "Direct, reliable evidence contradicts the claim.",
        },
    }
}
