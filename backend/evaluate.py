"""Evaluate the configured text classifier against a labeled JSONL fixture."""
import argparse
import json
import time
from app.moderation import analyze

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("dataset", help="JSONL rows containing text and harmful (boolean)")
    args = parser.parse_args()
    tp = tn = fp = fn = failed = 0
    start = time.perf_counter()
    with open(args.dataset, encoding="utf-8") as data:
        for line in data:
            if not line.strip(): continue
            row = json.loads(line)
            result = analyze("text", row["text"])
            if "could not be completed" in result["explanation"]:
                failed += 1
                continue
            predicted = result["decision"] != "safe"
            actual = bool(row["harmful"])
            if predicted and actual: tp += 1
            elif predicted: fp += 1
            elif actual: fn += 1
            else: tn += 1
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None
    f1 = 2*precision*recall/(precision+recall) if precision is not None and recall is not None and precision+recall else None
    print(json.dumps({"true_positive":tp,"true_negative":tn,"false_positive":fp,"false_negative":fn,
        "failed":failed,"precision":precision,"recall":recall,"f1":f1,
        "elapsed_seconds":round(time.perf_counter()-start,2)}, indent=2))

if __name__ == "__main__":
    main()
