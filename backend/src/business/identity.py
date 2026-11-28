"""Identify physical signs from flow records and keep each sign in one cohort."""

from .features import AUDIT, FIT, QUEUE, TUNE

HISTORY = (FIT, TUNE, AUDIT)


def identify(records: list[dict]) -> dict[str, str]:
    """Map photo ids to physical sign ids. Conflicts are rejected at intake."""
    return {record["sample_id"]: record["sign_id"] for record in records}


def choose_target(stages: list[str]) -> str:
    """Pick the single history cohort for a sign whose photos were split.

    Original audit photos stay in the audit cohort whenever the sign has any,
    so regrouping keeps as many of them as possible. Otherwise the sign joins
    the cohort holding most of its photos, ties going to the pruning cohort.
    """
    if AUDIT in stages:
        return AUDIT
    return FIT if stages.count(FIT) > stages.count(TUNE) else TUNE


def regroup(rows: list[dict], mapping: dict[str, str]):
    """Assign every identified photo to a cohort so each sign stays in one.

    Queue rows keep today's batch; history photos of one sign are merged into
    a single cohort. Photos without a flow record cannot be matched to a
    physical sign and are shelved. Returns the assigned rows, the shelved
    photo ids and the merges that fixed split signs.
    """
    shelved = []
    queued = []
    signs = {}
    for row in rows:
        sign = mapping.get(row["sample_id"])
        if sign is None:
            shelved.append(row["sample_id"])
        elif row["stage"] == QUEUE:
            queued.append(row)
        else:
            signs.setdefault(sign, []).append(row)
    assigned = list(queued)
    merges = []
    for sign in sorted(signs):
        members = signs[sign]
        proposed = sorted({row["stage"] for row in members})
        if len(proposed) == 1:
            target = proposed[0]
        else:
            target = choose_target([row["stage"] for row in members])
            merges.append({
                "sign_id": sign,
                "samples": sorted(row["sample_id"] for row in members),
                "from": proposed,
                "to": target,
            })
        assigned.extend({**row, "stage": target} for row in members)
    return assigned, sorted(shelved), merges


def contaminated(grouping: dict, mapping: dict[str, str]) -> bool:
    """Check whether a run's cohort assignment splits any physical sign."""
    signs = {}
    for sample, stage in grouping.items():
        sign = mapping.get(sample)
        if sign is None:
            continue
        stages = signs.setdefault(sign, set())
        stages.add(stage)
        if len(stages) > 1:
            return True
    return False
