# Housekeeping issues — not part of the G3 scientific revision

Opened 2026-09-28 by the lead, on the team's instruction to keep these out of the G3 revision. None of these
affects a result, a threshold, a probability or any number in the R2 table. They are repository and
submission hygiene, to be cleared before G6 (submission 2026-10-04).

## H-01 — ~~`THIRD_PARTY_NOTICES.md` deleted on the remote~~ — **RESOLVED by the team 2026-09-28**

**The team restored the file in commit `f2ab9b4` (16:20).** `CLAUDE.md` §2's reference resolves again and
no rule-file edit is needed. Kept below for the record.


- **What happened.** Commit `abe4158` ("Delete THIRD_PARTY_NOTICES.md") removed the file on `kampye`. It was
  picked up into this working tree by a rebase during the G2 push.
- **The dangling reference.** `CLAUDE.md` §2 still reads: *"Adapted from the MIT-licensed
  andrej-karpathy-skills CLAUDE.md (see `THIRD_PARTY_NOTICES.md`)"*. There is now no such file.
- **Why it matters.** The attribution itself is a licence obligation, not decoration: the working-behavior
  rules in `CLAUDE.md` §2 are adapted from an MIT-licensed source, and `rules/CREATIVITY.md` also carries a
  "Sources (checked 2026-09-27)" list of borrowed material. The submission ZIP ships source code
  (`COMPETITION.md` §4), so third-party attribution should travel with it.
- **Options for the team** — this is the team's call, since deleting the file looked deliberate:
  1. restore `THIRD_PARTY_NOTICES.md` and leave `CLAUDE.md` unchanged; or
  2. keep it deleted and remove the parenthetical from `CLAUDE.md` §2, folding the attribution into the
     submission README instead.
- **Not done by Claude on its own**, because `CLAUDE.md` is a rule file and the deletion was a team action.

## H-02 — root `README.md` is one line; Z1 requires a real one

- `README.md` currently contains `# KampChae0` and nothing else.
- `COMPETITION.md` §4 requires the source ZIP to contain **source code, `requirements.txt` or
  `environment.yml`, training data, a README, and a prediction-result file for the test data**. Four of the
  five exist; the README does not.
- **Owner:** `reporter`, at G6. Listed here so Z1 is not discovered late.

## H-03 — no submission ZIP has been built

- Nothing assembles the Z1 inventory yet. `.claude/skills/kamp-reproducibility/SKILL.md` covers the audit;
  the packaging step itself is unwritten.
- **Owner:** G6 `/submit-check final`.

## H-04 — `environment.yml` pins `notebook>=7.0`, which was never exercised

- The determinism checks ran headless (`jupyter nbconvert --execute`); the run environment had only
  ipykernel and nbconvert. `COMPETITION.md` §4 names **Anaconda + Jupyter Notebook** as the target
  environment, so a GUI "Restart & Run All" has not actually been demonstrated.
- **Smallest fix:** either run one GUI Restart & Run All before G6 and record it, or state plainly in the
  README that reproduction was verified headless with the pinned versions.

---

**Not on this list, deliberately:** the open scientific items from the G3 revision (§E11's 2-D interaction
view, the within-day design ruling, the post-revision submission prediction file, and A005's blank
probability) live in `research/reviews/G3_revision_response.md` §6 and belong to the G3 gate, not here.
