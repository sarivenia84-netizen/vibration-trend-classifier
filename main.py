"""Entrypoint klasifikasi vibrasi yang membaca input JSON dan menulis label beserta estimasi onset."""

import json, os

from viblib import classify


def main():
    ind = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    outd = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outd, exist_ok=True)
    for fn in sorted(os.listdir(ind)):
        if not fn.endswith(".in"):
            continue
        with open(os.path.join(ind, fn), encoding="utf-8") as f:
            d = json.loads(f.readline())
        lab, on = classify(d["timestamps"], d["values"])
        with open(os.path.join(outd, fn[:-3] + ".out"), "w", encoding="utf-8") as f:
            f.write(json.dumps({"label": lab, "onset_time": on}) + "\n")


if __name__ == "__main__":
    main()