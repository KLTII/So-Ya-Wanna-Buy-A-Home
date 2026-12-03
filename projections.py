import pandas as pd

def project_expense(
        current_cost: float,
        annual_growth_pct: float,
        years: int
) -> float:
    growth_rate = annual_growth_pct / 100
    return current_cost * (1 + growth_rate) ** years

def project_property_costs(
        property_name: str,
        mortgage: float,
        property_tax: float,
        hoa: float,
        insurance: float,
        maintenance: float,
        loan_term: int,
        projection_years: int,
        tax_growth: float = 3.0,
        hoa_growth: float = 4.0,
        insurance_growth: float = 5.0,
        maintenance_growth: float = 3.0
) -> pd.DataFrame:
    records = []
    cumulative_cost = 0.0
    for year in range(projection_years + 1):
        # Fixed rate mortgage payment ends at payoff.
        projected_mortgage = (mortgage if year < loan_term else 0.0)
        projected_tax = project_expense(
            property_tax, tax_growth, year
        )
        projected_hoa = project_expense(
            hoa, hoa_growth, year
        )
        projected_insurance = project_expense(
            insurance, insurance_growth, year
        )
        projected_maintenance = project_expense(
            maintenance, maintenance_growth, year
        )
        monthly_total = (
            projected_mortgage
            + projected_tax
            + projected_hoa
            + projected_insurance
            + projected_maintenance
        )
        # Accumulate the preceding year's expenses.
        if year > 0:
            cumulative_cost += (records[-1]["Monthly total"] * 12)
        records.append({
            "Property": property_name,
            "Year": year,
            "Mortgage": projected_mortgage,
            "Property tax": projected_tax,
            "HOA": projected_hoa,
            "Insurance": projected_insurance,
            "Maintenance": projected_maintenance,
            "Monthly total": monthly_total,
            "Annualized cost": monthly_total * 12,
            "Cumulative cost": cumulative_cost
        })
    return pd.DataFrame(records)


# Temporary script for monitoring
if __name__ == "__main__":
    result = project_property_costs(
        property_name="Townhome",
        mortgage=2000,
        property_tax=375,
        hoa=175,
        insurance=110,
        maintenance=225,
        loan_term=30,
        projection_years=20
    )
    print(result.round(2).to_string(index=False))