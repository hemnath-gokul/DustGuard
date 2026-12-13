"""Versioned evidence for test-network P2WPKH outputs. Scores are ordinal."""

VERSION = "p2wpkh-rules/1.0"


def assess(sats: int, fanout: int, prior_small: int, reviewed: bool):
    reasons = []
    score = 0
    if sats < 294:
        score += 25
        reasons.append("Below the 294 sat P2WPKH relay reference at 3 sat/vB")
    elif sats < 1000:
        score += 10
        reasons.append("Small output below 1,000 sats")
    if fanout >= 20:
        score += 25
        reasons.append(f"Transaction has {fanout} outputs")
    if sats < 1000 and prior_small:
        score += 20
        reasons.append("Repeated small receipts for this script")
    if reviewed:
        score += 30
        reasons.append("Matches a moderator-reviewed transaction indicator")
    return {
        "version": VERSION,
        "score": score,
        "reasons": reasons or ["No rule matched"],
        "features": {
            "fanout": fanout,
            "prior_small": prior_small,
            "reviewed": reviewed,
            "input_cost_at_1_sat_vb": 68,
        },
    }
