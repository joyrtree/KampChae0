# Official-code adoption contract

1. Follow the paper's own repository link; verify author/title in README. Pin commit, exact source files, Git blob SHA and retrieval date. Inspect license status rather than inventing one. Cache unlicensed complete sources through a reproducible bootstrap; do not silently rehost them as project-owned code.
2. Read actual training, preprocessing, defaults, validation split, score direction and evaluation. Record paper/code discrepancies. Stars do not certify suitability or correctness.
3. Reuse the original executable function/class where feasible. When adapting architecture, dtype, device, labels or split logic, write each replacement and reason in the prospective card. Source-only cloning with a wholly reconstructed runtime is insufficient.
4. Test meaningful boundaries before model performance: loss/gradient, source forward versus inference adapter, dtype/device, source HVP versus known Hessian, deterministic mixing, causal/no-future inputs and parent isolation. Test the actual adapted path, not only float32 artificial data when the learner is float64.
5. Distinguish full original reproduction, source-derived adaptation and paper-equation proxy in detector IDs and claims. A failed proxy does not refute the paper. A source reuse test does not establish physical realism or novelty.
6. Freeze configuration and review before scientific outcomes. Preserve failures; consult relevant primary sources; predeclare the next bounded correction. Never keep revising after locked/report reads until an attractive result appears.

Concrete path for the current study: `configs/paper_sources.json`, `scripts/bootstrap_paper_sources.py`, `src/kamp/paper_code.py`, `scripts/test_paper_code.py`. The manifest verifies actual originals; the adapter executes pinned source definitions and records limited changes. `research/reviews/IMPACT_official_source_review.md` is independent source evidence, not final model acceptance.
