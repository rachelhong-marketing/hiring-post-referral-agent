import json


def load_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)
