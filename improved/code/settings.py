"""Every choice the paper leaves open, as a named switch. Places refer to the August 2020 version (SFI Research Paper 20-84).
The id in brackets is the one used in log/frozen.txt and out/choices.tsv."""

SETTINGS = {
    # [S1] Section I and Table I: "our main sample period runs from 2010Q1 to 2016Q4"
    "sample_start": "2010Q1",
    "sample_end": "2016Q4",
    # [S2] which IBES forecasts make "coverage" (the paper says only IBES). FPI 6 = next fiscal quarter, 1 = current fiscal year.
    "coverage_fpi": ["6", "1"],
    # [S3] Appendix A, Analyst Leaves; equation (1). "last_seen" or "first_absent" (row in the next quarter, carrying the last portfolio)
    "quit_timing": "last_seen",
    # [S4] Appendix A, "top quartile of AI intensity in a given quarter". "covered_stocks" or "all_tipranks"
    "ai_quartile_population": "covered_stocks",
    "ai_top_share": 0.25,
    # [S5] a covered stock with no TipRanks record: "zero" posts or "drop"
    "missing_posts": "zero",
    # [S6] stock-quarter headline length: "mean", "median" or "min"; unit "chars" (p.12 gives characters) or "words"
    "headline_agg": "mean",
    "headline_unit": "chars",
    # [S7] p.14, "below median headline length in a given quarter": median within the "quarter" or "pooled"
    "headline_median_scope": "quarter",
    # [S8] a covered stock with no USA Today headline in the quarter: "zero" (not short) or "drop"
    "no_headline": "zero",
    # [S9] Appendix A, accuracy: "own_forecast" (analyst's last quarterly forecast) or "consensus" (Section I.A wording)
    "accuracy_error": "own_forecast",
    # [S9b] quarter an error belongs to: "forecast" (quarter of the analyst's last forecast) or "actual" (quarter the actual is announced)
    "accuracy_quarter": "forecast",
    # [S10] Appendix A: "top 25% of accuracy across all analysts in quarter t-1"
    "accurate_top_pct": 25,
    # [S11] Section I.A: firms with absolute consensus bias below $0.10 per share. "accuracy_only" or "off"
    "small_eps_filter": "accuracy_only",
    "small_eps_cut": 0.10,
    # [S12] Table I marks stocks and industries covered as quarterly; Appendix A says "during the year". "quarter" or "year"
    "stocks_covered_window": "quarter",
    # [S13] early career: not defined in the paper
    "early_career_years": 3,
    # [S16] main industry: two-digit SIC with most of the analyst's stocks in the quarter, ties to the lowest code
    # [S17] Table II: year fixed effects; equation (1): quarter. "year" or "quarter"
    "time_fe": "year",
    # [S19] text p.18: effects in standard deviations of the outcome and of the share of high-AI stocks. "both" or "none"
    "standardize": "both",
    # [S20] Section I: "We winsorize all variables at the 1st and 99th percentiles" (applied to the continuous controls, pooled)
    "winsor_pct": [1, 99],
    # [S21] clustered by analyst, Stata-style small-sample factor
    "cluster": "analys",
    # [S22] fixed effects as dummies, singletons kept
    "drop_singletons": False,
    # input column names (unknown for the private files: map them here)
    "tipranks_cols": {"ticker": "ticker", "quarter": "quarter", "n_posts": "n_posts"},
    "headline_cols": {"ticker": "ticker", "date": "date", "headline": "headline"},
}

# Table II columns: (outcome, employer fixed effects)
TABLE2_COLUMNS = [
    ("quit", False), ("quit", True),
    ("quit_accurate", False), ("quit_accurate", True),
    ("quit_allstar", False), ("quit_allstar", True),
]
CONTROLS = ["early_career", "gen_experience", "times_nominated", "stocks_covered", "industries_covered"]
