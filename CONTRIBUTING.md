# Contributing

1. Reproduce the issue using synthetic inputs only.
2. Create a branch for a focused change.
3. Add a regression test and update the validation reference if behavior changes.
4. Run `python -m pip install .` and `python -m unittest discover -s tests -v`.
5. Explain the scientific rationale, supported formats and known limitations in the pull request.

Never commit patient data, private lab files, credentials, or reports containing
private identifiers. Contributions are licensed under the project's MIT license.
