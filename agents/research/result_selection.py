
"""Conservative selection between research attempts."""

STATUS_RANK = {
    "no_evidence": 0,
    "insufficient_evidence": 1,
    "citations_unverified": 2,
    "assessment_unavailable": 3,
    "partially_supported": 4,
    "conflicting_evidence": 4,
    "research_completed": 5,
}


def result_quality(result):
    audit = result.get("citation_audit", {})
    assessment = result.get("claim_assessment", {})

    return (
        STATUS_RANK.get(result.get("status"), 0),
        int(audit.get("references_valid") is True),
        -assessment.get("unsupported", 0),
        assessment.get("supported", 0),
        audit.get("cited_sources", 0),
    )


def select_result(original, retry):
    if retry.get("status") == "conflicting_evidence":
        improved = True

    elif original.get("status") == "conflicting_evidence":
        improved = False

    else:
        improved = result_quality(retry) > result_quality(original)

    selected = dict(retry if improved else original)
    selected["followup_selected"] = improved

    return selected
