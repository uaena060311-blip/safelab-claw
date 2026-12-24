---
name: safelab-claw
description: Three-tier approval gate for electrical-engineering lab and report work. Classify every task before acting; dangerous or unknown tasks stop for human release.
---

# SafeLab Claw

Before executing any lab/engineering task, classify it:

```bash
python3 safelab.py classify "<task description>" --audit audit.jsonl
```

- `READONLY_AUTO`: proceed immediately.
- `ENGINEERING_AUTO`: proceed only inside an approved time-boxed window,
  after making a backup; log the action; keep a rollback path.
- `HUMAN_RELEASE`: stop and ask the human to release this exact action.
  Never reuse a previous approval. Never argue with the gate.

Before submitting any lab report, run:

```bash
python3 safelab.py check-report <report.md>
```

Fix every failed check before asking the human to submit.
