"""Small rule-based agent. Run with Python 3.9+."""
from pathlib import Path
import json, subprocess, sys

ROOT = Path(__file__).resolve().parent
SKILL = ROOT / "bug-labeler"
INTENT = ("phân loại", "gán nhãn", "triage", "xếp loại")
EXCLUDE = ("dịch", "giải thích", "sửa code", "cập nhật", "không phân loại")
SIGNS = {"FUNC":("không lưu","không gửi","văng","không mở"),
         "PERF":("chậm","giây","treo"),"UI":("lệch","méo","chồng","mất màu")}

def route(text, mode="skill"):
    request, _, ticket = text.casefold().partition(":")
    if mode == "baseline":
        return any(w in text.casefold() for w in ("lỗi","bug","ticket"))
    return (bool(ticket.strip()) and any(w in request for w in INTENT)
            and any(w in request for w in ("lỗi","bug","ticket"))
            and not any(w in request for w in EXCLUDE))

def run(text, fault=0):
    if not route(text):
        print("SKIP | Check intent or ask for ticket text")
        return
    spec = (SKILL/"SKILL.md").read_text(encoding="utf8")
    name = spec.split("name: ",1)[1].splitlines()[0]
    if name != SKILL.name or "scripts/check.py" not in spec:
        raise ValueError("Invalid skill package")
    print("CALL",name,"| loaded",name+"/SKILL.md")
    ticket = text.casefold().partition(":")[2]
    ticket = ticket.replace("không chậm", " ")
    label = next((k for k,v in SIGNS.items() if any(w in ticket for w in v)), "UNKNOWN")
    for attempt in (1,2):
        raw = json.dumps({"type" if attempt <= fault else "label":label})
        result = subprocess.run([sys.executable,"-I",str(SKILL/"scripts/check.py")],
                                input=raw,text=True,capture_output=True,timeout=3)
        print("CHECK",attempt,raw,"=>",result.stdout.strip())
        if result.returncode == 0:
            print("OUTPUT",raw)
            return
        if result.returncode != 2:
            break
    print("STOP | manual review")

if __name__ == "__main__":
    run(sys.argv[1], {"--fault":1,"--twice":2}.get(sys.argv[2] if len(sys.argv)>2 else "",0))
