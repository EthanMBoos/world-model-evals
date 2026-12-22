# AGENTS.md

The research question is in `README.md` and the current experiments are in
`docs/TODO.md`. See `docs/PACE.md` to run the PERSIST example on ICE.

## Code

- Write the simple, direct version. No abstractions, options or tests for needs
  that do not exist yet.
- The policy, the simulator and the grader are set up in
  `../self-improving-policies`. Read how it is done there before setting any of
  them up again.
- GPU work runs on Georgia Tech's PACE ICE cluster. Say what was run there and
  what was not.

## Papers

`paper/references/paper_catalog.json` lists the papers behind this project.
Run `uv run --with "pymupdf4llm<2" paper/references/build_paper_sources.py` to
download each one into `paper/references/papers/KEY/`: the PDF, a Markdown copy
to search, and the authors' code. Read those before answering a question about
what a paper found. The folder is not committed. `paper/main.tex` is a stub.

When a paper has been read in full, correct what `docs/TODO.md` says about it.

## Writing

- Plain, full sentences, claim first and then the reason. American spelling, no
  "we".
- State each fact once, in one place. Keep the README short: what this is and
  pointers. Detail goes in `docs/`.
- Give measurements, not adjectives, and mark what is untried. Say whose
  number it is: a paper's claim, or something measured here.
- No dated history of runs.
