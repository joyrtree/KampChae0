# Generated Data

Reserved for cards approved by the team at G4 under `rules/SYNTHETIC.md` §S0/§S6. A scenario PLAN is a document, not generated data. Do not create scenario outputs before named-card BUILD approval. Never write to `data/raw/`.

After approval, one directory per card/version, e.g. `SC-A01_<name>/` or `SC-B01_<name>/`, contains `generated.csv`, `provenance.csv`, and `config.json` (or an equivalent explicitly documented schema). Record parent burst and split, seed, severity, generator version, unchanged-channel checks, original and generated label meanings, and file hashes. Keep model-independent Track A and hypothetical Track B outputs separate. Children inherit their parents' splits; no validation or report child becomes training data.
