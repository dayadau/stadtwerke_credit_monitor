"""Field list for extraction prompt v2 (prompts/extract_v2.txt) and the gold set.
Single source of truth for extract_llm.py, score_extraction.py and the gold template."""

# Gold set planned by the fixed rule (decisions.md, 4 Dec): 6 utilities.
GOLD_SET_PLANNED = {
    "r02": "Stadtwerke Ettlingen",
    "r05": "Neubrandenburg",
    "r06": "Wuelfrath",
    "r08": "Ribnitz-Damgarten",
    "r31": "ZVO Energie",
    "r37": "EEV Energie-Ems-Vechte",
}
# Gold set actually labelled and frozen on 6 Dec 2026 (decisions.md, 6 Dec): 3 of the 6.
GOLD_SET = {k: GOLD_SET_PLANNED[k] for k in ("r02", "r05", "r37")}

# Decision D3 (7 Dec 2026): in the gold set, but not in the stress test. run_model.py reads this.
STRESS_EXCLUDED = {
    "r37": "EEV Energie-Ems-Vechte: one gas pipeline, no employees, capex EUR 8 thousand; "
           "a multiple of almost zero capex says nothing about the energy transition (D3)",
}

METADATA = ["fiscal_year", "entity_type", "accounting_standard", "pl_layout",
            "has_cash_flow_statement", "has_profit_transfer_agreement"]

CORE = ["total_assets", "equity", "special_item_grants", "bank_debt", "cash",
        "depreciation", "interest_expense", "net_profit", "capex_ppe",
        "capex_intangible", "grants_received", "owner_equity_injection",
        "city_loss_compensation", "stated_equity_ratio_pct",
        "planned_capex_next_year", "grant_release"]

HELPERS = ["h_total_passiva", "h_asset_groups", "h_equity_parts", "h_capital_reserve",
           "h_provisions", "h_liabilities_total", "h_bank_debt_maturity",
           "h_cash_fund_end", "h_dep_schedule", "h_dep_cf", "h_interest_paid",
           "h_interest_unwinding", "h_profit_transferred", "h_loss_absorption_income",
           "h_dividend_paid", "h_appropriation", "h_retention_quote",
           "h_equity_other_movements", "h_additions_ppe", "h_additions_intangible"]

# Text helpers (y/n + quote), not numbers
TEXT_FIELDS = {"has_profit_transfer_agreement", "h_retention_quote", "h_equity_other_movements"}

# Fields the stress model actually uses -> headline accuracy is reported on these
MODEL_CRITICAL = ["total_assets", "equity", "special_item_grants", "bank_debt", "cash",
                  "depreciation", "interest_expense", "net_profit", "capex_ppe",
                  "capex_intangible", "grants_received", "h_profit_transferred",
                  "h_additions_ppe", "h_additions_intangible"]
