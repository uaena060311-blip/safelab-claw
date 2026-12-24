# SafeLab Claw

A three-tier approval gate for AI-assisted electrical-engineering lab work,
packaged as an OpenClaw skill. Pure Python standard library, no network,
deterministic rules — the model never guesses a safety tier.

## The problem
An AI agent helping with lab reports and control-system design is useful right
up to the moment it deletes files, downloads a program to a real PLC, or
energises a bench supply. "Approve everything" is dangerous; "approve nothing
automatically" makes the agent useless.

## The three tiers
| Tier | Examples | Rule |
|---|---|---|
| `READONLY_AUTO` | analyse a Bode plot, offline simulation, read a manual | run automatically, no state changes |
| `ENGINEERING_AUTO` | edit a report, generate a diagram, run tests | only inside a time-boxed window (30/60/120 min) with backup + audit log + rollback; expiry falls back to strict |
| `HUMAN_RELEASE` | delete, download to PLC/hardware, power on mains, submit, pay, touch credentials, unknown task | stop; a human releases this exact action, this time |

Unknown tasks default to `HUMAN_RELEASE`. Dangerous keywords always win over
write keywords ("edit and then download to the PLC" is still human-release).

## Run it
```bash
python3 safelab.py classify "Download the program to the PLC"
python3 safelab.py batch examples/tasks.json
python3 safelab.py check-report examples/sample_report.md
python3 -m unittest discover -s tests -v
```
`classify --audit audit.jsonl` appends a hash-chained audit entry
(each entry commits to the previous hash, so edits to history are detectable).

## Report checker
`check-report` scores a lab report out of 100: required sections
(aim/theory/method/results/conclusion), units present, numbers present,
safety note present, no placeholders.

## Honest limitations
Keyword rules, not semantic understanding: a paraphrase can evade a pattern,
which is why unknown = stop. This gate advises and logs; enforcement belongs
in the agent harness that calls it.
