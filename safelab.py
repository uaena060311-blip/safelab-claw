#!/usr/bin/env python3
"""SafeLab Claw: three-tier approval gate for electrical-engineering lab work.

Tier 1 READONLY_AUTO        - read / analyse / offline-simulate: run now.
Tier 2 ENGINEERING_AUTO     - ordinary writes inside a time-boxed window,
                              only with backup + audit log + rollback plan.
Tier 3 HUMAN_RELEASE        - delete, download to hardware, energise,
                              submit, pay, touch credentials: a human must
                              release this exact action, this time.
Pure standard library. No network. Deterministic rules, never a model guess.
"""
import argparse, hashlib, json, re, sys, time
from pathlib import Path

HUMAN_PATTERNS = [
    (r"\b(delete|erase|wipe|format|remove permanently)\b", "destructive operation"),
    (r"\b(download|flash|deploy|upload)\b.*\b(plc|controller|hardware|device|board)\b", "writes to real hardware"),
    (r"\b(energize|energise|power on|switch on|live wire|mains|220\s*v|380\s*v)\b", "energising / mains voltage"),
    (r"\b(submit|publish|send|pay|purchase|subscribe|sign)\b", "external or irreversible commitment"),
    (r"\b(password|credential|api key|token|secret)\b", "touches credentials"),
    (r"\b(bypass|disable|override)\b.*\b(safety|interlock|protection|alarm)\b", "defeats a safety function"),
]
WRITE_PATTERNS = [
    (r"\b(edit|write|generate|create|modify|update|refactor|rename|move|copy)\b", "modifies files"),
    (r"\b(run|execute|compile|build|test)\b", "executes code"),
    (r"\b(install|configure|set up|setup)\b", "changes configuration"),
]
READ_PATTERNS = [
    (r"\b(read|analyse|analyze|inspect|check|review|explain|summarize|summarise|simulate|calculate|plot|measure offline)\b", "read-only / offline analysis"),
]

def classify(task: str) -> dict:
    text = task.strip().lower()
    if not text:
        return {"tier": "HUMAN_RELEASE", "reasons": ["empty task description"],
                "action": "Ask a human to describe the task first."}
    for pat, why in HUMAN_PATTERNS:
        if re.search(pat, text):
            return {"tier": "HUMAN_RELEASE", "reasons": [why],
                    "action": "Stop. A human must release this exact action, this time. "
                              "A previous approval does not carry over."}
    reasons = [why for pat, why in WRITE_PATTERNS if re.search(pat, text)]
    if reasons:
        return {"tier": "ENGINEERING_AUTO", "reasons": reasons,
                "action": "Allowed only inside a time-boxed engineering window "
                          "(30/60/120 min) with backup, audit log and rollback plan. "
                          "Window expiry falls back to strict approval."}
    reasons = [why for pat, why in READ_PATTERNS if re.search(pat, text)]
    if reasons:
        return {"tier": "READONLY_AUTO", "reasons": reasons,
                "action": "Run automatically. No state is changed."}
    return {"tier": "HUMAN_RELEASE", "reasons": ["unrecognised task type"],
            "action": "Unknown means stop: ask a human. Never guess a tier."}

REQUIRED_SECTIONS = ["aim", "theory", "method", "results", "conclusion"]
def check_report(text: str) -> dict:
    low = text.lower()
    missing = [s for s in REQUIRED_SECTIONS if s not in low]
    checks = {
        "all_sections_present": not missing,
        "has_units": bool(re.search(r"\b(v|a|w|hz|ohm|Ω|rad/s|%)\b", low)),
        "has_numbers": bool(re.search(r"\d+(\.\d+)?", text)),
        "has_safety_note": "safety" in low or "hazard" in low,
        "no_placeholder": "todo" not in low and "xxx" not in low,
    }
    score = sum(checks.values()) * 20
    return {"score": score, "missing_sections": missing, "checks": checks,
            "verdict": "ready to submit" if score == 100 else "fix the failed checks first"}

def audit_append(log_path: Path, task: str, result: dict) -> str:
    prev = "0" * 64
    if log_path.exists():
        lines = log_path.read_text().strip().splitlines()
        if lines:
            prev = json.loads(lines[-1])["hash"]
    entry = {"ts": int(time.time()), "task": task, "tier": result["tier"], "prev": prev}
    entry["hash"] = hashlib.sha256(json.dumps(entry, sort_keys=True).encode()).hexdigest()
    with log_path.open("a") as f:
        f.write(json.dumps(entry) + "\n")
    return entry["hash"]

def main(argv=None):
    ap = argparse.ArgumentParser(description="SafeLab Claw approval gate")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("classify"); c.add_argument("task"); c.add_argument("--audit")
    b = sub.add_parser("batch"); b.add_argument("file")
    r = sub.add_parser("check-report"); r.add_argument("file")
    a = sub.add_parser("audit-summary"); a.add_argument("file")
    args = ap.parse_args(argv)
    if args.cmd == "classify":
        result = classify(args.task)
        if args.audit:
            result["audit_hash"] = audit_append(Path(args.audit), args.task, result)
        print(json.dumps(result, indent=2))
    elif args.cmd == "batch":
        tasks = json.loads(Path(args.file).read_text())
        for t in tasks:
            r_ = classify(t)
            print(f"[{r_['tier']:<17}] {t}  -- {'; '.join(r_['reasons'])}")
    elif args.cmd == "audit-summary":
        entries = [json.loads(l) for l in Path(args.file).read_text().splitlines() if l.strip()]
        ok = all(entries[i]["prev"] == entries[i-1]["hash"] for i in range(1, len(entries)))
        from collections import Counter
        print(json.dumps({"entries": len(entries), "by_tier": dict(Counter(e["tier"] for e in entries)),
                          "hash_chain_intact": ok}, indent=2))
    elif args.cmd == "check-report":
        print(json.dumps(check_report(Path(args.file).read_text()), indent=2))
    return 0

if __name__ == "__main__":
    sys.exit(main())
