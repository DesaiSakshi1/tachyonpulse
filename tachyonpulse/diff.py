"""Compare two recordings (for example before and after a commit).

Recordings can have different lengths, so functions are compared by their share of all
samples in percent, never by raw sample counts. change_pct = after_pct - before_pct:
positive means the function now takes a bigger part of the time (it got worse).
"""

from collections import Counter

from tachyonpulse import folded


def self_shares(stacks: folded.Stacks) -> dict[str, float]:
    """{function: percent of all samples in which it was the one running}."""
    own = Counter()
    for stack, count in stacks.items():
        own[folded.function_name(stack[-1])] += count
    samples = sum(stacks.values()) or 1
    return {name: 100 * count / samples for name, count in own.items()}


def compare_functions(before: folded.Stacks, after: folded.Stacks, min_change: float = 0.1) -> list[dict]:
    """Functions whose share changed by at least `min_change` points, biggest increase first."""
    old, new = self_shares(before), self_shares(after)
    rows = []
    for name in old.keys() | new.keys():
        before_pct, after_pct = round(old.get(name, 0), 1), round(new.get(name, 0), 1)
        change = round(new.get(name, 0) - old.get(name, 0), 1)
        if abs(change) >= min_change:
            rows.append({"function": name, "before_pct": before_pct, "after_pct": after_pct, "change_pct": change})
    return sorted(rows, key=lambda row: (-row["change_pct"], row["function"]))


def _match_key(node: dict) -> str:
    """Thread ids change on every restart, so a thread is matched by the function it starts in."""
    if node["name"].startswith("tid:") and node["children"]:
        return "thread " + node["children"][0]["name"]
    return node["name"]


def compare_tree(before: folded.Stacks, after: folded.Stacks) -> dict:
    """The flamegraph tree of `after`, each bar with change_pct against the same call path in `before`."""
    tree, old = folded.to_tree(after), folded.to_tree(before)
    new_total, old_total = tree["value"] or 1, old["value"] or 1
    pending = [(tree, old)]  # walk both trees side by side; a path missing in `before` counts as 0
    while pending:
        node, match = pending.pop()
        old_value = match["value"] if match else 0
        node["change_pct"] = round(100 * (node["value"] / new_total - old_value / old_total), 1)
        old_children = {_match_key(child): child for child in match["children"]} if match else {}
        pending.extend((child, old_children.get(_match_key(child))) for child in node["children"])
    return tree
