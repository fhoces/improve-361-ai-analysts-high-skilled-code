# Code for Table II of Grennan and Michaely (2020)

The report is [../IMPROVEMENT-REPORT.md](../IMPROVEMENT-REPORT.md).

A holder of the data puts six files in one folder, with the names in `code/build_panel.py` (`FILES`) and the columns of the made-up files
in `test/make_fake.py` (the TipRanks and headline column names can be mapped in `code/settings.py`), then runs:

    python3 code/run_all.py <inputs folder> <output folder>

Every choice the paper leaves open is a named switch in `code/settings.py`, listed with its place in the paper in `out/choices.tsv`.
