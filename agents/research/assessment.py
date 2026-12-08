
"""Conservative research answer assessment."""

import re


def assess_answer(answer, audit):
    text = answer.lower()

    insufficient = bool(re.search(
        r"insufficient evidence|"
        r"evidence is insufficient|"
        r"not possible to (answer|explain|determine)|"
        r"cannot (answer|determine|establish)|"
        r"could not (answer|determine|establish)|"
        r"insufficient to answer|"
        r"no usable evidence|"
        r"unable to answer",
        text,
    ))

    if insufficient:
        status = "insufficient_evidence"
    elif not audit["references_valid"]:
        status = "citations_unverified"
    else:
        status = "research_completed"

    return {
        "status": status,
        "insufficient_evidence": insufficient,
        "references_valid": audit["references_valid"],
        "semantic_verification": False,
    }
