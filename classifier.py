import csv
from collections import deque


class Classifier:
    def __init__(self, cfg, path):
        with path.open(encoding="utf-8-sig") as f:
            ids = {r["display_name"]: int(r["index"]) for r in csv.DictReader(f)}
        if set(ids.values()) != set(range(521)):
            raise ValueError("Invalid class map")
        self.rules = {}
        self.history = deque(maxlen=3)
        self.ready = {}
        valid = set(cfg["scents"].values()) | {"wind", "fog"}
        for name, rule in cfg["rules"].items():
            pulses = rule["pulses"]
            if (not pulses or not pulses.keys() <= valid or not rule["labels"]
                    or not 0 < rule["threshold"] <= 1
                    or not all(0 < v <= 8 and v < rule["cooldown"] for v in pulses.values())):
                raise ValueError(name)
            labels = [(label, ids[label]) for label in rule["labels"]]
            self.rules[name] = rule, labels

    def reset(self):
        self.history.clear()

    def events(self, scores, now):
        votes = {}
        for name, (rule, labels) in self.rules.items():
            label, score = max(((k, float(scores[i])) for k, i in labels), key=lambda x: x[1])
            if score >= rule["threshold"]:
                votes[name] = label, score
        self.history.append(votes)
        if len(self.history) < 3:
            return
        for name, (rule, _) in self.rules.items():
            hits = [row[name] for row in self.history if name in row]
            if len(hits) >= 2 and now >= self.ready.get(name, 0):
                self.ready[name] = now + rule["cooldown"]
                yield name, *hits[-1], rule["pulses"]
