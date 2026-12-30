# Improvement report: AI exposure and analysts leaving the profession

| | |
|---|---|
| Study | Artificial Intelligence and High-Skilled Work: Evidence from Analysts |
| Authors | Jillian Grennan and Roni Michaely, 2020 |
| Version used | Swiss Finance Institute Research Paper 20-84, August 26, 2020 (https://www.sfi.ch/en/publications/n-20-84-artificial-intelligence-and-high-skilled-work-evidence-from-analysts) |
| Census score before | 2 of 6: method described in detail; no code or data published |
| Census score after | 3 of 6: code written from the paper for the main table, tested on made-up files; mark "our code, never run on the authors' data" |
| Date | 28 December 2026 |
| Done by | Claude Opus 5.5, under the census project's improvement protocol |
| Cost | 4.84 dollars at API list prices: 2.37 for the searches, the code and its checks and 2.47 for the second check and this repository |

## 1. Summary
The authors published no code and no data, and their data are private or licensed. This repository adds Python code, written from the paper, that goes from the records the paper describes to every cell of Table II (analysts leaving the profession and the share of their stocks with high AI intensity, OLS and IV). It has been tested only on made-up files, so the score rises to 3 and the published result is not computed.

## 2. What the authors published
The paper and its internet appendix (variable definitions in Appendix A). No code, no data, no availability statement. Searches on 28 December 2026: GitHub repository search (two queries, nothing), DataCite (nothing), Crossref (only the working-paper DOI, no journal version), one web search (no journal version, no package), the first author's web page (the paper is listed with a working-paper link only, while four of the author's other papers carry data and code links), the Harvard Dataverse search (the answer could not be read) and openICPSR (the search page returned an error). Earlier searches by the census (November 2026) found no materials either. Part of the data comes from TipRanks, a firm in which one author holds equity, as the paper's first page states.

## 3. What was improved
Code in `code/`. `build_panel.py` builds the analyst-quarter panel: coverage from the IBES detail file, the quarter an analyst leaves (last appearance in the whole IBES file), the share of the analyst's stocks in the top quartile of social media posts in the quarter (AI intensity), the share of stocks with below-median USA Today headline length (the instrument), the top-25% accuracy flag of the previous quarter, All-star nominations and the controls of Table II. `estimate.py` runs OLS and two-stage least squares with the fixed effects of Table II and standard errors clustered by analyst, with both the outcome and the share in standard deviations, as the text reads the coefficients. `run_all.py` runs it all with one command. `settings.py` holds every choice the paper leaves open as a named switch, with its place in the paper.

Made-up input files in `test/make_fake.py`, in the shape the paper describes (IBES column names, monthly prices with some negative values, missing actuals, stocks with no posts or no headline). Tests in `test/test_all.py`.

## 4. How it was checked
All by the builder on made-up data. (1) Quits fall on the right quarter in a hand-built panel. (2) The top quartile is cut within each quarter in a hand-built example. (3) The accuracy flag of a quit comes from the previous quarter, and the most accurate are those with the smallest errors. (4) On simulated data with a known effect and a confounder, the IV estimate is within 3 standard errors of the truth while OLS is far from it. (5) The IV and OLS estimates and their clustered standard errors equal an independent computation (full-matrix two-stage least squares and statsmodels) to 8 decimals. (6) A missing input stops the run with a message. Six planted errors (quits one quarter early, a quartile pooled over quarters, accuracy of the same quarter, accuracy reversed, a reduced form taken as the IV estimate, no small-sample factor) each make a test fail. A first version of test 4 let the planted reduced form pass; its simulated first stage was made stronger and it now fails. A rerun from a clean copy gave identical files. The results are in `out/checks.txt`.

A second check by a new agent, on 28 December 2026, wrote its own code from the paper before reading ours and ran it on the same made-up files: 0.0932 (standard error 0.0297) for column 1, first-stage F 894, 5,435 analyst-quarters, as ours. It found one error: the last and first appearance of an analyst were taken from quarterly and annual forecasts only, while Appendix A counts any appearance in IBES. This is fixed. The made-up files hold only those two kinds of forecast, so no made-up number moved. It also found that no test covered the headline step: a change that silently dropped stocks without a headline passed every test and moved the made-up estimate from 0.093 to 0.087. Two tests were added, on the short-headline flag and on appearance over every kind of forecast, with four planted errors that each make them fail. Every option of every switch runs.

## 5. What it does not do
It does not compute the published numbers. The main result, 0.029 (standard error 0.014) for all analysts in Table II, Panel B, column 1, and 0.054 (0.017) for the most accurate analysts in column 3, need data that are not public. The numbers in `out/` come from made-up files and mean nothing about analysts. The code does not match analyst names to the Institutional Investor All-star lists (the paper describes that step only in one sentence): it takes the nominations already keyed to the IBES analyst code. It covers Table II only, not the other tables.

## 6. Choices the paper does not state
24 choices, listed in `out/choices.tsv` with their defaults and places in the paper. Those that may matter most: which forecasts make coverage (quarterly and annual EPS); how a stock's headline length in a quarter is summarized (mean, in characters) and what happens to stocks with no USA Today headline (counted as not short); the population over which the top quartile of posts is cut (the stocks covered in the quarter); whether accuracy uses the analyst's own forecast (Appendix A) or the consensus (Section I); year or quarter fixed effects (Table II says year, equation (1) says quarter); what "early career" means (under 3 years, not defined). Every option of every switch was run on the made-up files.

Three of these deserve care with real data. First, the paper defines the short-headline flag only for stocks with a USA Today headline in the quarter. Counting stocks with none as not short makes the instrument rise with newspaper coverage as well as with headline length, and coverage may itself go with social media posts. The made-up files draw headlines independently of posts, so they cannot show this; the option "drop" should be run beside the default. Second, the paper compares a stock with the median headline length of the newspaper in the quarter: that median could be taken over all headlines of the quarter rather than over stocks, a reading not built. Third, Appendix A builds accuracy from forecasts one to eight quarters out, revisions included; the code keeps the analyst's last next-quarter forecast before the actual.

## 7. How to get the data
IBES detail EPS file, CRSP monthly prices and SIC codes: licensed, through WRDS with an institutional subscription. TipRanks social media post counts by stock and quarter: private, held by TipRanks; the paper says the firm provided them. USA Today headlines linked to stocks: the paper does not name the database. Institutional Investor All-star lists: published by the magazine; matching names to IBES codes needs the IBES recommendation file. Nothing was obtained in this improvement. The repository holds no data.

## 8. How to run it
Python 3.11 with numpy 1.26, pandas 2.2 and statsmodels 0.14 (statsmodels for the tests only). From the folder `improved/`: `python3 test/make_fake.py inputs/fake 1` writes the made-up files. `python3 code/run_all.py inputs/fake out/fake` writes `panel.csv` and `table2.csv`. `python3 test/test_all.py inputs/fake out/checks.txt` runs the tests. A holder of the data runs `python3 code/run_all.py <inputs folder> <output folder>`; real files must carry the names and columns listed in `build_panel.py` (`FILES`) and `settings.py` (column maps).

## 9. Files
There is no `original/` folder: the authors published no code or data. `improved/code/` holds the build and the estimates; `improved/test/` the made-up data generator and the tests; `improved/out/` the results on made-up data (`fake/table2.csv`), `checks.txt` and `choices.tsv`; `improved/log/frozen.txt` the choices written before any run; `improved/inputs/SOURCES.tsv` the inputs and their checksums.
