# Improvement of "Artificial Intelligence and High-Skilled Work: Evidence from Analysts" (Grennan and Michaely)

Swiss Finance Institute Research Paper 20-84, August 2020.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the paper
by the census project, for every step from the records the paper describes to Table II (the effect of the share of an analyst's stocks with high
AI intensity on the analyst leaving the profession, OLS and IV with the short-headline instrument). The main output is Table II, Panel B, column 1.
Everything is in `improved/`. It holds none of the authors' materials and no data. **The code has never run on the authors' data**: it has run
only on made-up files, and it reproduces no number of the paper.

## Where to get the original materials

- **The paper**: https://www.sfi.ch/en/publications/n-20-84-artificial-intelligence-and-high-skilled-work-evidence-from-analysts (working paper,
  DOI 10.2139/ssrn.3681574). No code and no data of the authors were found for it. Section 2 of the report lists the places searched.
- **IBES detail EPS file, CRSP monthly prices, SIC codes**: licensed, through WRDS with an institutional subscription.
- **TipRanks social media post counts by stock and quarter**: private, held by TipRanks; the paper says the firm provided them.
- **USA Today headlines linked to stocks**: the paper does not name the database.
- **Institutional Investor All-star lists**: published by the magazine; the code needs them keyed to the IBES analyst code.

## Running

Python 3 with numpy and pandas (statsmodels for the tests). From `improved/`:

    python3 test/make_fake.py inputs/fake 1                 # writes the made-up files, a few seconds
    python3 code/run_all.py inputs/fake out/fake            # Table II on made-up files
    python3 test/test_all.py inputs/fake out/checks.txt     # eight tests and ten planted errors, about a minute

The command for a holder of the data is in `improved/README.md`.
