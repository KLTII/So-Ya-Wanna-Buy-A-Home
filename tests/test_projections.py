import pytest
from projections import (
    project_expense,
    project_property_costs
)

def test_zero_growth():
    assert project_expense(
        300, 0, 20
    ) == 300

def test_zero_years():
    assert project_expense(
        300, 4, 0
    ) == 300

def test_compound_growth():
    assert project_expense(
        300, 4, 10
    ) == pytest.approx(444.0732855)

def test_zero_expense():
    assert project_expense(
        0, 5, 20
    ) == 0

def make_projection(years=20, term=15):
    return project_property_costs(
        property_name="Test property",
        mortgage=2000,
        property_tax=300,
        hoa=200,
        insurance=100,
        maintenance=200,
        loan_term=term,
        projection_years=years
    )

def test_projection_length():
    result = make_projection()
    assert len(result) == 21

def test_initial_monthly_cost():
    result = make_projection()
    assert result.iloc[0]["Monthly total"] == 2800

def test_fixed_mortgage_payment():
    result = make_projection()
    assert result.loc[
        result["Year"] == 10,
        "Mortgage"
    ].iloc[0] == 2000

def test_mortgage_payoff():
    result = make_projection()
    assert result.loc[
        result["Year"] == 15,
        "Mortgage"
    ].iloc[0] == 0

def test_initial_cumulative_cost():
    result = make_projection()
    assert result.iloc[0]["Cumulative cost"] == 0

def test_first_year_cumulative_cost():
    result = make_projection()
    assert result.iloc[1]["Cumulative cost"] == 33600

@pytest.mark.parametrize("years", [5, 10, 15, 20, 25, 30])
def test_projection_horizons(years):
    result = make_projection(years=years)
    assert result["Year"].max() == years