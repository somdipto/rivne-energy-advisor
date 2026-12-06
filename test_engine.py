from engine import estimate_bill, compare_plans, check_subsidies, savings_from_reduction

def test_flat_bill():
    b = estimate_bill(100, "standard_flat")
    assert b.total == round(45.0 + 100 * 4.32, 2)

def test_day_night_split():
    b = estimate_bill(200, "day_night", 0.5)
    assert b.total == round(45.0 + 100 * 4.32 + 100 * 2.16, 2)

def test_compare_sorted():
    r = compare_plans(300)
    assert r[0]["total_uah"] <= r[-1]["total_uah"]
    assert r[0]["rank"] == 1

def test_subsidy_income():
    hits = check_subsidies(10000, 4)   # 2500/member -> eligible
    assert any("income-tested" in h["label"] for h in hits)
    hits = check_subsidies(100000, 1)  # high income -> not eligible for income subsidy
    assert not any("income-tested" in h["label"] for h in hits)

def test_status_subsidy():
    hits = check_subsidies(100000, 1, ["veteran"])
    assert any("veteran" in h["label"].lower() for h in hits)

def test_savings():
    s = savings_from_reduction(400, 25)
    assert s["after_uah"] < s["before_uah"]
    assert abs(s["yearly_saving_uah"] - s["monthly_saving_uah"] * 12) < 0.05
