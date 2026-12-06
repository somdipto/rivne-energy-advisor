"""Deterministic calculation engine for the RivneEnergy Advisor demo.

RULE: the language model never computes. Every number in a user-facing
answer comes from these functions, implemented as plain Python with no
external dependencies. Tariff and subsidy figures are DEMO DATA authored
for the hackathon prototype (see corpus/); they are illustrative, not
official Rivne or Ukraine tariffs.
"""
from dataclasses import dataclass, field
from typing import List, Dict

# --- Demo tariff plans (illustrative sample data, UAH) -------------------
TARIFF_PLANS: Dict[str, Dict] = {
    "standard_flat": {
        "label": "Standard flat rate",
        "fixed_uah": 45.0,          # monthly fixed charge
        "bands": [(float("inf"), 4.32)],  # (up_to_kwh, price per kWh)
    },
    "day_night": {
        "label": "Day/night two-zone",
        "fixed_uah": 45.0,
        # day (07:00-23:00) 4.32, night (23:00-07:00) 2.16
        "bands": [(float("inf"), 4.32)],
        "night_price": 2.16,
    },
    "heat_pump": {
        "label": "Electric heating (heat pump) rate",
        "fixed_uah": 60.0,
        "bands": [(3000.0, 2.64), (float("inf"), 4.32)],
    },
}

# --- Demo subsidy rules (illustrative sample data) -----------------------
SUBSIDIES = [
    {
        "id": "housing_utility_subsidy",
        "label": "Housing & utility subsidy (income-tested)",
        "kind": "income",
        # eligible if average monthly income per household member below
        "max_income_per_member_uah": 5975.0,
        "benefit": "State pays the part of the utility bill above the mandatory household payment share.",
    },
    {
        "id": "veteran_discount",
        "label": "War veteran / combatant 50% discount",
        "kind": "status",
        "statuses": ["veteran", "combatant"],
        "benefit": "50% discount on electricity within consumption norms.",
    },
    {
        "id": "large_family",
        "label": "Large family (3+ children) discount",
        "kind": "status",
        "statuses": ["large_family"],
        "benefit": "50% discount within consumption norms.",
    },
    {
        "id": "energy_efficiency_grant",
        "label": "Home energy-efficiency grant (insulation / heat pump)",
        "kind": "program",
        "benefit": "Partial reimbursement (up to 70% demo rate) of approved efficiency upgrades.",
    },
]

@dataclass
class BillLine:
    label: str
    amount_uah: float

@dataclass
class Bill:
    plan: str
    lines: List[BillLine] = field(default_factory=list)
    @property
    def total(self) -> float:
        return round(sum(l.amount_uah for l in self.lines), 2)

def estimate_bill(kwh: float, plan: str = "standard_flat", night_share: float = 0.0) -> Bill:
    """Itemized monthly bill. night_share = fraction of kWh used 23:00-07:00."""
    if kwh < 0:
        raise ValueError("consumption cannot be negative")
    if not 0.0 <= night_share <= 1.0:
        raise ValueError("night_share must be in [0, 1]")
    p = TARIFF_PLANS[plan]
    b = Bill(plan=p["label"])
    b.lines.append(BillLine("Fixed monthly charge", p["fixed_uah"]))
    if plan == "day_night":
        night = kwh * night_share
        day = kwh - night
        b.lines.append(BillLine(f"Day energy ({day:.0f} kWh x {p['bands'][0][1]} UAH)", round(day * p["bands"][0][1], 2)))
        b.lines.append(BillLine(f"Night energy ({night:.0f} kWh x {p['night_price']} UAH)", round(night * p["night_price"], 2)))
    else:
        remaining = kwh
        for cap, price in p["bands"]:
            take = min(remaining, cap)
            if take > 0:
                b.lines.append(BillLine(f"Energy {take:.0f} kWh x {price} UAH", round(take * price, 2)))
            remaining -= take
            if remaining <= 0:
                break
    return b

def compare_plans(kwh: float, night_share: float = 0.25) -> List[Dict]:
    """All plans ranked by total cost for the given consumption."""
    out = []
    for key in TARIFF_PLANS:
        b = estimate_bill(kwh, key, night_share)
        out.append({"plan": b.plan, "total_uah": b.total})
    out.sort(key=lambda r: r["total_uah"])
    for i, r in enumerate(out):
        r["rank"] = i + 1
        r["savings_vs_most_expensive"] = round(out[-1]["total_uah"] - r["total_uah"], 2)
    return out

def check_subsidies(monthly_income_uah: float, household_members: int,
                    statuses: List[str] = None) -> List[Dict]:
    """Which demo subsidy programmes this household appears eligible for."""
    if household_members < 1:
        raise ValueError("household must have at least one member")
    statuses = statuses or []
    per_member = monthly_income_uah / household_members
    hits = []
    for s in SUBSIDIES:
        if s["kind"] == "income" and per_member <= s["max_income_per_member_uah"]:
            hits.append({"label": s["label"], "benefit": s["benefit"],
                         "basis": f"income per member {per_member:.0f} UAH <= {s['max_income_per_member_uah']:.0f} UAH"})
        elif s["kind"] == "status" and any(st in statuses for st in s["statuses"]):
            hits.append({"label": s["label"], "benefit": s["benefit"],
                         "basis": "household status matches"})
        elif s["kind"] == "program":
            hits.append({"label": s["label"], "benefit": s["benefit"],
                         "basis": "open programme, application required"})
    return hits

def savings_from_reduction(kwh: float, reduction_pct: float, plan: str = "standard_flat") -> Dict:
    """Bill impact of cutting consumption by reduction_pct (0-100)."""
    if not 0 <= reduction_pct <= 100:
        raise ValueError("reduction_pct must be 0-100")
    before = estimate_bill(kwh, plan)
    after = estimate_bill(kwh * (1 - reduction_pct / 100), plan)
    return {"before_uah": before.total, "after_uah": after.total,
            "monthly_saving_uah": round(before.total - after.total, 2),
            "yearly_saving_uah": round((before.total - after.total) * 12, 2)}
