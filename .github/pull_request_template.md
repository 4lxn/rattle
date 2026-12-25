## What changes and why

<!-- One or two sentences. Link the decision record if there is one. -->

## Kind of change

- [ ] Only the fork's own paths (`guizo/`, `.github/`, community files)
- [ ] A divergence from upstream, declared in `guizo/registry/policy.toml` and in `guizo/docs/DIVERGENCES.md`
- [ ] A port from another project, with its provenance record and licence
- [ ] A merge of `upstream-main`

## Evidence

<!-- The last line of `python3 guizo/tools/run.py check`, then the commands you ran and what they printed. A claim without a command is an assumption: label it as one. -->

## Checklist

- [ ] `python3 guizo/tools/run.py check` passes
- [ ] Every new fact has a label and a source
- [ ] No test, specification or check was removed or loosened to make this pass
- [ ] No notice or licence line was removed
- [ ] No secret, personal data or machine specific path
- [ ] `guizo/docs/STATUS.md` is still true after this change
