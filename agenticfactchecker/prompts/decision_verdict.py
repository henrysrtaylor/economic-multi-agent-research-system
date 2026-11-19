"""Provide prompt for decision model in decision format."""


decision_verdict = {
    "verdict": {
        "type": "choice",
        "instructions": (
            "Assess the original claim using only the supplied evidence. "
            "Check dates, units, scope and limitations. "
            "Do not treat missing evidence as evidence against the claim."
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
