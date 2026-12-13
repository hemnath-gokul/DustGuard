"""Reproducible mechanics check only. This synthetic benchmark cannot validate real attack detection."""

import json
import math
from hashlib import sha256
from random import Random

from backend.detection import VERSION, assess


def fixture():
    rng = Random(7331)  # noqa: S311 - deterministic synthetic feature data only
    rows = []
    for group in range(120):
        for seq in range(4):
            small = rng.random() < 0.18
            rows.append(
                {
                    "address_group": group,
                    "timestamp": group * 10 + seq,
                    "sats": rng.randint(1, 950) if small else rng.randint(1100, 550000),
                    "fanout": rng.choice([1, 2, 2, 3, 6, 20, 40]),
                    "tx": group * 4 + seq,
                }
            )
    return rows


def features(rows):
    import networkx as nx

    graph = nx.Graph()
    counts: dict[int, int] = {}
    matrix = []
    rules = []
    for row in rows:
        group = row["address_group"]
        prior = counts.get(group, 0)
        amount = row["sats"]
        degree = graph.degree(group) if group in graph else 0
        matrix.append([math.log1p(amount), row["fanout"], prior, degree])
        rules.append(assess(amount, row["fanout"], prior, False)["score"])
        counts[group] = prior + int(amount < 1000)
        graph.add_edge(group, ("tx", row["tx"]))
    return matrix, rules


def evaluate():
    from sklearn import __version__
    from sklearn.ensemble import IsolationForest

    rows = fixture()
    earlier = [r for r in rows if r["timestamp"] < 900]
    later = [r for r in rows if r["timestamp"] >= 900]
    if {r["address_group"] for r in earlier} & {r["address_group"] for r in later}:
        raise ValueError("Cross-group leakage")
    train, _ = features(earlier)
    heldout, rules = features(later)
    model = IsolationForest(n_estimators=100, random_state=7331, contamination=0.1, n_jobs=1).fit(train)
    anomalies = model.predict(heldout) == -1
    # A diagnostic comparison of review volumes only. No production effect.
    return {
        "dataset": "synthetic/v1, unlabeled",
        "sha256": sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest(),
        "train": len(train),
        "held_out": len(heldout),
        "train_groups": 90,
        "held_out_groups": 30,
        "rules_version": VERSION,
        "model": "IsolationForest/1",
        "sklearn": __version__,
        "seed": 7331,
        "rule_flags": sum(score >= 50 for score in rules),
        "anomaly_flags": int(anomalies.sum()),
        "joint_flags": sum(int(a) for a, r in zip(anomalies, rules, strict=True) if r >= 50),
        "accuracy_metrics": None,
        "limitation": "No credible labels. Counts are not precision, recall or evidence of attack.",
    }


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
