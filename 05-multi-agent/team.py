"""One role per process for M01. The coordinator alone may join sources."""
import argparse
import json
from pathlib import Path
import sys
import time
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "04-agent"), str(HERE.parent / "03-tools-mcp")]
from model import Qwen
from orders import ORDERS, carrier

BRIEFS = json.loads((HERE / "briefs.json").read_text())
LIMITS = BRIEFS["shared"]["limits"]
CASES = BRIEFS["shared"]["input"]
ROLES = ("crm", "carrier")
T, D = "in_transit", "delivered"
EXTRA = {"B10": (D, D), "B11": (T, D), "B12": (D, T)}
EXPECTED = {"A12": T, "A15": "conflict", "A16": T, "B10": D,
            "B11": "conflict", "B12": "conflict"}


class Finding(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    order: str = Field(pattern=r"^[A-Z][0-9]{2}$")
    role: Literal["crm", "carrier"]
    status: Literal["in_transit", "delivered"]
    ref: str = Field(max_length=48)
    tokens: int = Field(ge=1, le=LIMITS["tokens_per_order"])


def source(role, order):
    if role not in ROLES or order not in CASES:
        raise PermissionError("outside brief")
    if order in EXTRA:
        return EXTRA[order][ROLES.index(role)]
    if ORDERS[order].owner != "demo":
        raise PermissionError("out of scope")
    return ORDERS[order].crm_status if role == "crm" else carrier(order)[0]


def prompt(role, value):
    return (f"<|im_start|>system\nYou review {role} shipping records. "
            "T = in_transit, D = delivered. Copy the matching letter only.<|im_end|>\n"
            f"<|im_start|>user\nStatus: {value}<|im_end|>\n<|im_start|>assistant\n")


def finding(q, role, order, value, seed=42):
    if (role not in ROLES or value not in (T, D) or order not in CASES):
        raise ValueError("unknown input")
    ids = q.encode(prompt(role, value))
    if len(ids) + 1 > LIMITS["tokens_per_order"]:
        raise ValueError("over budget")
    choice = q.choose(ids, "TD", seed)
    return Finding(role=role, order=order, ref=f"{role}/{order}/v1", tokens=len(ids)+1,
                   status={"T": T, "D": D}[choice])


def verify(raw, role, order):
    # The untrusted message cannot nominate its own source, order or tools.
    f = Finding.model_validate(raw)
    if (f.role != role or f.order != order or f.ref != f"{role}/{order}/v1"
            or f.status != source(role, order)):
        raise ValueError("unsupported finding")
    return f


def single(q, order):
    """Strong single-agent baseline sees both inputs, with the same token ceiling."""
    values = [source(r, order) for r in ROLES]
    ids = q.encode("<|im_start|>system\nCompare the two shipping records. "
                   "If different choose C for conflict. If both in_transit choose T. "
                   "If both delivered choose D. One letter only.<|im_end|>\n"
                   f"<|im_start|>user\nCRM: {values[0]}\nCarrier: {values[1]}<|im_end|>\n"
                   "<|im_start|>assistant\n")
    assert len(ids) + 1 <= 2 * LIMITS["tokens_per_order"]
    answer = {"T": T, "D": D, "C": "conflict"}[q.choose(ids, "TDC", 42)]
    return dict(order=order, decision=answer, tokens=len(ids)+1, correct=answer == EXPECTED[order])


def session(role):
    start = time.time()
    q = Qwen()
    ready = time.time()
    answers = []
    for order in CASES:
        value = source(role, order)
        answers.append(finding(q, role, order, value).model_dump())
    return dict(session=uuid4().hex, branch=BRIEFS[role]["branch"], tool=BRIEFS[role]["tool"],
                started=start, ready=ready, finished=time.time(), role=role, model=q.name, findings=answers)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("role", choices=(*ROLES, "single"))
    role = parser.parse_args().role
    if role == "single":
        model = Qwen()
        report = [single(model, order) for order in CASES]
        path = HERE / "evidence/single.json"
    else:
        report = session(role)
        path = HERE / BRIEFS[role]["write"]
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(report, indent=2)+"\n")
