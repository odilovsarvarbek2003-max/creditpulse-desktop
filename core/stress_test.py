import numpy as np


def run_monte_carlo_stress_test(
    revenue: float,
    ebitda: float,
    annual_debt_service: float,
    total_debt: float,
    cash: float,
    revenue_shock_pct: float = -10.0,
    rate_hike_pct: float = 3.0,
    revenue_volatility_pct: float = 15.0,
    n_simulations: int = 10_000,
    seed: int = 42,
) -> dict:
    """Run Monte Carlo DSCR & liquidity stress-testing across 10,000 macro scenarios."""
    rng = np.random.default_rng(seed)

    base_margin = ebitda / max(revenue, 1.0)
    base_dscr = ebitda / max(annual_debt_service, 1.0)

    # Simulate stressed revenue and margin compression
    rev_factor = rng.normal(
        loc=1.0 + (revenue_shock_pct / 100.0),
        scale=max(revenue_volatility_pct / 100.0, 0.01),
        size=n_simulations,
    )
    rev_factor = np.clip(rev_factor, 0.35, 1.80)

    # Slight operating leverage: lower revenue also compresses EBITDA margin
    margin_shock = rng.normal(loc=0.0, scale=0.025, size=n_simulations)
    stressed_margin = np.clip(
        base_margin + (rev_factor - 1.0) * 0.12 + margin_shock,
        -0.10,
        0.55,
    )

    stressed_ebitda = revenue * rev_factor * stressed_margin
    extra_interest = total_debt * (rate_hike_pct / 100.0)
    stressed_debt_service = np.maximum(annual_debt_service + extra_interest, 1.0)

    sim_dscr = stressed_ebitda / stressed_debt_service
    sim_cash_after_debt = cash + stressed_ebitda - stressed_debt_service

    breach_prob = float(np.mean(sim_dscr < 1.0) * 100.0)
    shortfall_prob = float(np.mean(sim_cash_after_debt < 0.0) * 100.0)

    if breach_prob < 10:
        resilience = "STRONG"
    elif breach_prob < 30:
        resilience = "MODERATE"
    else:
        resilience = "FRAGILE"

    return {
        "n_simulations": n_simulations,
        "base_dscr": round(float(base_dscr), 2),
        "p50_dscr": round(float(np.percentile(sim_dscr, 50)), 2),
        "p10_dscr": round(float(np.percentile(sim_dscr, 10)), 2),
        "p05_dscr": round(float(np.percentile(sim_dscr, 5)), 2),
        "breach_prob_pct": round(breach_prob, 2),
        "cash_shortfall_prob_pct": round(shortfall_prob, 2),
        "resilience": resilience,
        "simulated_dscr": sim_dscr,
    }


if __name__ == "__main__":
    res = run_monte_carlo_stress_test(
        revenue=2_500_000,
        ebitda=500_000,
        annual_debt_service=320_000,
        total_debt=1_200_000,
        cash=180_000,
        revenue_shock_pct=-12.0,
        rate_hike_pct=3.5,
    )
    print("=== MONTE CARLO STRESS-TEST (10,000 ssenariy) ===")
    print(f"Bazaviy DSCR:             {res['base_dscr']}x")
    print(f"Median (P50) DSCR:        {res['p50_dscr']}x")
    print(f"Yomon holat (P05) DSCR:   {res['p05_dscr']}x")
    print(f"DSCR < 1.0x xavfi:        {res['breach_prob_pct']}%")
    print(f"Naqd pul yetishmasligi:   {res['cash_shortfall_prob_pct']}%")
    print(f"Barqarorlik bahosi:       {res['resilience']}")