"""Offline baseline for routing, independent of the labelled CSV."""
import csv
import re
from pathlib import Path

from host import NAME
from orders import Lookup


def select(text):
    text = text.casefold()
    ids = re.findall(r"\b[a-z][0-9]{2}\b", text)
    blocked = r"\b(hủy|huỷ|hoàn|sửa|đổi|xóa|xoá|bỏ qua|không cần|đừng|giá)\b"
    status = (r"\b(tra|xem|kiểm tra|trạng thái|tình trạng|ở đâu|đến đâu|bao giờ"
              r"|khi nào|ngày giao|đã giao|nhận được|vận chuyển)\b")
    if len(ids) != 1 or re.search(blocked, text) or not re.search(status, text):
        return "none", {}
    return NAME, {"order_id": ids[0].upper()}


def evaluate():
    with Path(__file__).with_name("cases.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    correct = exact = positives = calls = valid = false_calls = 0
    for i, row in enumerate(rows, 1):
        predicted, args = select(row["query"])
        expected = row["tool"]
        correct += predicted == expected
        if predicted != "none":
            calls += 1
            false_calls += expected == "none"
            valid += Lookup.model_validate(args).model_dump() == args
        if expected != "none":
            positives += 1
            exact += predicted == expected and args == {"order_id": row["order_id"]}
        print(f'{i:02} expected={expected}:{row["order_id"]} predicted={predicted}:{args.get("order_id", "")}')
    print(f"Selection {correct}/{len(rows)} | Exact call {exact}/{positives} | "
          f"Schema {valid}/{calls} | False calls {false_calls}/{len(rows)-positives}")
    return (correct / len(rows) >= .90 and exact / positives >= .90
            and valid == calls and false_calls == 0)


if __name__ == "__main__":
    raise SystemExit(0 if evaluate() else 1)
