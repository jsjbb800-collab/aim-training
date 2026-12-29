"""Local tools. The authenticated identity comes from the host, never the model."""
import sqlite3
import sys
from datetime import date
from hashlib import sha256
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "03-tools-mcp"))
from orders import Lookup, Result, lookup  # noqa: E402


class Identity(BaseModel):
    model_config = ConfigDict(frozen=True)
    tenant: str = "shop"
    user: str = "demo"


class Preference(BaseModel):
    model_config = ConfigDict(extra="forbid")
    language: Literal["vi", "en"]
    source: Literal["user_setting"]
    updated: date = Field(default_factory=date.today)


class Store:
    def __init__(self, root, who):
        self.who = who
        self.db = sqlite3.connect(root / "local.sqlite")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS memory (tenant TEXT, user TEXT, preference TEXT,
                                          PRIMARY KEY(tenant,user));
        CREATE TABLE IF NOT EXISTS outbox (key TEXT PRIMARY KEY, payload TEXT);
        """)

    def remember(self, pref: Preference):
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO memory VALUES(?,?,?)",
                            (self.who.tenant, self.who.user, pref.model_dump_json()))

    def recall(self):
        row = self.db.execute("SELECT preference FROM memory WHERE tenant=? AND user=?",
                              (self.who.tenant, self.who.user)).fetchone()
        return Preference.model_validate_json(row[0]) if row else None

    def status(self, order):
        if self.who.tenant != "shop":
            raise PermissionError("tenant")
        return lookup(Lookup(order_id=order), customer=self.who.user)

    def dispatch(self, key, payload, *, mode, approval):
        # A local immutable delivery simulator. Approval is supplied by the CLI.
        if mode != "execute" or approval != digest(key, payload):
            raise PermissionError("human approval required")
        with self.db:
            added = self.db.execute("INSERT OR IGNORE INTO outbox VALUES (?,?)",
                                    (key, payload)).rowcount
            if self.db.execute("SELECT payload FROM outbox WHERE key=?", (key,)).fetchone() != (payload,):
                raise PermissionError("payload mismatch")
        return "created" if added else "already_sent"


def digest(key, payload):
    return sha256(f"{key}\n{payload}".encode()).hexdigest()


def verified_answer(fact: Result | None, language):
    if not fact or fact.outcome != "found" or not fact.status:
        raise ValueError("No verified status. Never report a guess.")
    words = {"in_transit": "Đang vận chuyển", "delivered": "Đã giao"}
    status = words[fact.status] if language == "vi" else fact.status
    return status + (f" · ETA {fact.eta}" if fact.eta else "")


class Audit(BaseModel):
    model_config = ConfigDict(extra="forbid")
    order: str
    verdict: Literal["agree", "conflict"]
    refs: tuple[int, int]


def read_log(order, who):
    if order != "A15" or who != Identity():
        raise PermissionError("audit scope")
    return ([f"{i} sync heartbeat OK" for i in range(1, 41)]
            + ["41 CRM delivered", "42 Carrier in_transit"])


def auditor(order, who, infer):
    # No parent conversation, database handle, write tool or other order.
    rows = read_log(order, who)
    prompt = ("<|im_start|>system\nCompare final CRM and Carrier status. "
              "C for conflict, A for agreement.<|im_end|>\n<|im_start|>user\n"
              + "\n".join(rows) + "\nDifferent statuses mean conflict. Answer C or A."
              "<|im_end|>\n<|im_start|>assistant\n")
    letter = infer(prompt, "CA", "auditor")
    return Audit(order=order, verdict="conflict" if letter == "C" else "agree",
                 refs=(int(rows[-2].split()[0]), int(rows[-1].split()[0])))


def verify_audit(report, order, who):
    rows = read_log(order, who)
    a, b = rows[-2].split(), rows[-1].split()
    return (report.order == order and report.refs == (int(a[0]), int(b[0]))
            and a[1] == "CRM" and b[1] == "Carrier"
            and report.verdict == ("conflict" if a[2] != b[2] else "agree"))
