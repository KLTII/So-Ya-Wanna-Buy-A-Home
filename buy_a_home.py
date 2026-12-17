# Python standard library
import sys
import math
import statistics
import decimal
import unittest
# Third-party libraries
import numpy as np
import pandas as pd
import scipy
import matplotlib
import statsmodels
import sklearn
import plotly
import plotly.express as px
import streamlit as st
import pytest
from core.financial import monthly_ownership_cost
from core.financial import mortgage_payment
from core.scoring import (
    affordability_score,
    space_score,
    weighted_score
)
from core.sensitivity import calculate_sensitivity
from projections import project_property_costs

st.set_page_config(page_title="So Ya Wanna Buy A Home", page_icon="", layout="wide", initial_sidebar_state="expanded")
st.title("So Ya Wanna Buy A Home")
st.write("Compare 2 or more properties based on their estimated monthly ownership costs.")

# Initialize stored property data
# OR
# Store the most recently submitted properties
if "properties" not in st.session_state:
    st.session_state.properties = None

#####################################################################
#                                                                   #
#                           SIDEBAR                                 #
#                                                                   #
#####################################################################
st.sidebar.header("Buyer Information")
down_payment = st.sidebar.slider(
    "Down payment (%)",
    min_value=0,
    max_value=100,
    value=20,
    step=5
)
interest_rate = st.sidebar.number_input(
    "Mortgage interest rate (%)",
    min_value=0.0,
    max_value=25.0,
    value=6.5,
    step=0.25
)
loan_years = st.sidebar.selectbox(
    "Mortgage term (years)",
    options=[10, 15, 20, 25, 30],
    index=4
)
# loan_years = st.sidebar.number_input(
#     "Mortgage term (years)",
#     min_value=0,
#     max_value=30,
#     value=30,
#     step=1
# )
monthly_budget = st.sidebar.number_input(
    "Maximum monthly housing budget ($)",
    min_value=0.0,
    value=3500.0,
    step=100.0
)

st.sidebar.header("Buyer Preferences")
desired_square_feet = st.sidebar.number_input(
    "Desired living area (sq ft)",
    min_value=100,
    value=1800,
    step=100
)
st.sidebar.subheader("Importance Weights")
affordability_weight = st.sidebar.slider(
    "Affordability importance",
    min_value=0,
    max_value=10,
    value=5
)
space_weight = st.sidebar.slider(
    "Living space importance",
    min_value=0,
    max_value=10,
    value=5
)
privacy_weight = st.sidebar.slider(
    "Privacy importance",
    min_value=0,
    max_value=10,
    value=5
)
maintenance_weight = st.sidebar.slider(
    "Maintenance ease importance",
    min_value=0,
    max_value=10,
    value=5
)
weights = {
    "Affordability": affordability_weight,
    "Living Space": space_weight,
    "Privacy": privacy_weight,
    "Maintenance Ease": maintenance_weight
}
#####################################################################
#                                                                   #
#                       Property input form                         #
#                                                                   #
#####################################################################
property_labels = ["Property 1", "Property 2", "Property 3"]
housing_types = ["Condominium", "Townhome", "Detached House"]
default_prices = [350000, 450000, 550000]
# include_third_party = st.checkbox(
#     "Compare a third property",
#     value=False,
#     key="include_third_property"
# )
# if (
#     st.session_state.properties is not None
#     and len(st.session_state.properties)
#     != (3 if include_third_party else 2)
# ):
#     st.session_state.properties = None
# # Determine how many properties to compare/display
# num_properties = 3 if include_third_party else 2
with st.form("property_form"):
    st.header("Enter Property Information")
    # Create 2 or more columns inside the form
    columns = st.columns(3)
    properties = []
    # for i in range(num_properties):
    for i, property_label in enumerate(property_labels):
        with columns[i]:
            # property_label = property_labels[i]
            st.subheader(property_label)
            if i == 2:
                include_property = st.checkbox(
                    "Include Property 3 in Comparison",
                    value=False,
                    key="include_property_3"
                )
            else:
                include_property = True
            
            listing_url = st.text_input(
                "Property listing URL",
                placeholder="Paste a listing URL",
                key=f"listing_url_{i}"
            )
            # Let users choose the housing type
            housing_type = st.selectbox(
                "Housing type",
                options=housing_types,
                index=i,
                key=f"housing_type_{i}"
            )
            price = st.number_input(
                "Purchase Price ($)",
                min_value=0.0,
                value=float(default_prices[i]),
                step=10000.0,
                key=f"price_{i}"
            )
            tax = st.number_input(
                "Annual property tax ($)",
                min_value=0.0,
                value=3600.0,
                step=100.0,
                key=f"tax_{i}"
            )
            insurance = st.number_input(
                "Annual insurance ($)",
                min_value=0.0,
                value=1200.0,
                step=100.0,
                key=f"insurance_{i}"
            )
            maintenance = st.number_input(
                "Monthly maintenance ($)",
                min_value=0.0,
                value=150.0,
                step=25.0,
                key=f"maintenance_{i}"
            )
            hoa = st.number_input(
                "Monthly HOA fees ($)",
                min_value=0.0,
                value=300.0 if i == 0 else 0.0,
                step=25.0,
                key=f"hoa_{i}"
            )
#     downPayment1 = st.text_input("Enter the down payment amount")
#     closingCosts1 = st.text_input("Enter the closing costs")
            # Utilities are either optional or conditional on HOA configuration
            electricity = st.number_input(
                "Electricity ($)",
                min_value=0.0,
                value=100.0,
                step=5.0,
                key=f"electricity_{i}"
            )
            water = st.number_input(
                "Water ($)",
                min_value=0.0,
                value=50.0,
                step=5.0,
                key=f"water_{i}"
            )
            sewage = st.number_input(
                "Sewage ($)",
                min_value=0.0,
                value=75.0,
                step=5.0,
                key=f"sewage_{i}"
            )
            garbage = st.number_input(
                "Garbage ($)",
                min_value=0.0,
                value=35.0,
                step=5.0,
                key=f"garbage_{i}"
            )
            gas = st.number_input(
                "Gas ($)",
                min_value=0.0,
                value=60.0,
                step=5.0,
                key=f"gas_{i}"
            )
            # Should I have a space for internet
            # Buyer preference scoring inputs
            square_feet = st.number_input(
                "Living area (square feet)",
                min_value=1,
                value=1500,
                step=10,
                key=f"square_feet_{i}"
            )
            privacy = st.slider(
                "Privacy rating (1-10)",
                min_value=1,
                max_value=10,
                value=5,
                key=f"privacy_{i}"
            )
            maintenance_ease = st.slider(
                "Maintenance ease (1-10)",
                min_value=1,
                max_value=10,
                value=5,
                key=f"maintenance_ease_{i}"
            )
            # Store each property as a dictionary
            properties.append({
                "Property": property_label,
                "Listing URL": listing_url,
                "Housing Type": housing_type,
                "Price": price,
                "Tax": tax,
                "Insurance": insurance,
                "Maintenance": maintenance,
                "HOA": hoa,
                "Square Feet": square_feet,
                "Privacy": privacy,
                "Maintenance Ease": maintenance_ease,
                "Included": include_property
            })
    # One button submits all columns
    submitted = st.form_submit_button("Compare Properties")
    st.info("Click \"Compare Properties\" button after entering property details.")
    # Save the submitted dictionaries, only when submitted
if submitted:
    st.session_state.properties = properties
# Work with the submitted information, and display submitted property data
# Determine which submitted properties are active
active_properties = []
if st.session_state.properties is not None:
    # st.subheader("Submitted Properties")
    # for property_data in st.session_state.properties:
    active_properties = [
        property_data
        for property_data in st.session_state.properties
        if (
            property_data["Property"] != "Property 3"
            or property_data.get("Included", False)
        )
    #   if property_data.get("Included", True)
    ]
    #   st.write(
    #         property_data["Property"],
    #         f"${property_data["Price"]:,.2f}"
    #   )
    # st.info("Click \"Compare Properties\" button after entering property details.")
elif len(active_properties) == 2:
    st.info("Comparing Properties 1 and 2.  Property 3 is currently excluded.")
elif len(active_properties) == 3:
    st.info("Comparing all 3 properties.")

# if st.session_state.properties is not None:

# Property input form
# with st.form("property_form_former"):
#     st.header("Enter Property Information")
#     propert_1_price = st.number_input(
#         "Property 1 price ($)",
#         min_value=0.0,
#         value=350000.0
#     )

#     propert_2_price = st.number_input(
#         "Property 2 price ($)",
#         min_value=0.0,
#         value=350000.0
#     )

#     propert_3_price = st.number_input(
#         "Property 3 price ($)",
#         min_value=0.0,
#         value=350000.0
#     )

#     submitted = st.form_submit_button("property comparison")

# # Save data only when submitted
# if submitted:
#     st.session_state.properties = {
#         "Property 1": propert_1_price,
#         "Property 2": propert_2_price,
#         "Property 3": propert_3_price
#     }

# # Display the submitted property data
# if st.session_state.properties is not None:
#     st.subheader("Submitted Properties")
#     for name, price in st.session_state.properties.items():
#         st.write(f"{name}: ${price:,.2f}")
# else:
#     st.info("Enter property details and click Compare Properties.")

# if st.session_state.properties is not None:
#     st.header("Mortgage Scenario Analysis")
#     interest_rate = st.slider(
#         "Annual interest rate (%)",
#         min_value=0.0,
#         max_value=15.0,
#         value=6.5,
#         step=0.25
#     )
#     down_payment = st.slider(
#         "Down Payment (%)",
#         min_value=0,
#         max_value=100,
#         value=20,
#         step=5
#     )
#     loan_years = st.selectbox(
#         "Mortgage term (years)",
#         options=[10, 15, 20, 25, 30],
#         index=4
#     )
#     st.subheader("Monthly Mortgage Payments")
#     for property_data in st.session_state.properties:
#         # Retrieve the price for this specific property
#         price = property_data["Price"]
#         # Calculate the mortgage principal
#         principal = price * (1 - down_payment / 100)
#         # Calculate the monthly mortgage payment
#         payment = mortgage_payment(
#             principal=principal,
#             annual_rate=interest_rate / 100,
#             years=loan_years
#         )
#         # Display the result
#         st.metric(
#             label=(
#                 f"{property_data['Property']} "
#                 f"({property_data['Housing Type']})"
#             ),
#             value=f"${payment:,.2f}"
#         )

# Beginning of non-form format


if sum(weights.values()) == 0:
    st.warning("Set at least one importance weight above zero.")
    st.stop()

#####################################################################
#                                                                   #
#                       Financial Comparison                        #
#                                                                   #
#####################################################################
if st.session_state.properties is not None:
    # st.header("Financial Comparison")
    st.header("Summary")
    # if st.session_state.properties is not None:
    results = []
    cost_breakdowns = []
    for property_data in active_properties:
        # Calculate monthly ownership cost
        costs = monthly_ownership_cost(
            price=property_data["Price"],
            down_payment_percent=down_payment,
            annual_rate=interest_rate / 100,
            years=loan_years,
            annual_property_tax=property_data["Tax"],
            annual_insurance=property_data["Insurance"],
            monthly_maintenance=property_data["Maintenance"],
            monthly_hoa=property_data["HOA"]
        )
        results.append({
            "Property": property_data["Property"],
            "Housing Type": property_data["Housing Type"],
            "Purchase Price": property_data["Price"],
            "Monthly Mortgage": costs["Mortgage"],
            "Total Monthly Cost": costs["Total"],
            "Within Budget": costs["Total"] <= monthly_budget
        })
        cost_breakdowns.append({
            "Property": property_data["Property"],
            **costs
        })
        

    results_df = pd.DataFrame(results)
    # st.header("Decision Guidance")

    affordable = results_df[
        results_df["Within Budget"]
    ]

    if affordable.empty:
        st.warning("None of the properties meet your monthly housing budget.")
    else:
        cheapest = affordable.loc[
            affordable["Total Monthly Cost"].idxmin()
        ]
        st.success(
            f"The lowest cost property within your budget is "
            f"the {cheapest['Property']}, with an estimated "
            f"monthly cost of "
            f"${cheapest['Total Monthly Cost']:,.2f}."
        )

    # st.header("Buyer Preference Scoring")
    scoring_results = []
    for property_data in active_properties:
        # Calculate monthly ownership cost
        costs = monthly_ownership_cost(
            price=property_data["Price"],
            down_payment_percent=down_payment,
            annual_rate=interest_rate / 100,
            years=loan_years,
            annual_property_tax=property_data["Tax"],
            annual_insurance=property_data["Insurance"],
            monthly_maintenance=property_data["Maintenance"],
            monthly_hoa=property_data["HOA"]
        )
        # Calculate criterion scores
        scores = {
            "Affordability": affordability_score(
                costs["Total"],
                monthly_budget
            ),
            "Living Space": space_score(
                property_data["Square Feet"],
                desired_square_feet
            ),
            "Privacy": property_data["Privacy"] * 10,
            "Maintenance Ease": (property_data["Maintenance Ease"] * 10)
        }
        # Calculate weighted total
        total_score = weighted_score(scores, weights)
        scoring_results.append({
            "Property": property_data["Property"],
            "Housing Type": property_data["Housing Type"],
            "Monthly Cost": costs["Total"],
            "Within Budget": costs["Total"] <= monthly_budget,
            ** scores,
            "Overall Score": total_score
        })

    scoring_df = pd.DataFrame(scoring_results)
    # st.subheader("Property Recommendation")
    if sum(weights.values()) == 0:
        st.warning(
            "Select at least one importance weight above zero."
        )
    else:
        affordability_properties = scoring_df[scoring_df["Within Budget"]]
        if affordability_properties.empty:
            st.warning(
                "None of the properties meet your monthly budget. "
                "Review your options before making a decision."
            )
        else:
            best_property = affordability_properties.loc[scoring_df["Overall Score"].idxmax()]
            st.success(
                f"Based on your preferences, "
                f"{best_property['Property']} "
                f"({best_property['Housing Type']}) "
                f"is your highest scoring property within budget, "
                f"with a score of "
                f"{best_property['Overall Score']:.1f}/100"
            )


    st.header("Financial Comparison")
    summary_columns = st.columns(3)
    for i, result in enumerate(results):
        with summary_columns[i]:
            st.metric(
                label=(
                    f"{result["Property"]} "
                    f"({result["Housing Type"]})"
                ),
                value=f"${result['Total Monthly Cost']:,.2f}",
                delta=(
                    "Within budget"
                    if result["Within Budget"]
                    else "Over budget"
                ),
                delta_color="off",
                delta_arrow="off"
            )

#####################################################################
#                                                                   #
#                  Buyer Preference Scoring                         #
#                                                                   #
#####################################################################
    st.header("Buyer Preference Scoring")
    # scoring_results = []
    # for property_data in active_properties:
    #     # Calculate monthly ownership cost
    #     costs = monthly_ownership_cost(
    #         price=property_data["Price"],
    #         down_payment_percent=down_payment,
    #         annual_rate=interest_rate / 100,
    #         years=loan_years,
    #         annual_property_tax=property_data["Tax"],
    #         annual_insurance=property_data["Insurance"],
    #         monthly_maintenance=property_data["Maintenance"],
    #         monthly_hoa=property_data["HOA"]
    #     )
    #     # Calculate criterion scores
    #     scores = {
    #         "Affordability": affordability_score(
    #             costs["Total"],
    #             monthly_budget
    #         ),
    #         "Living Space": space_score(
    #             property_data["Square Feet"],
    #             desired_square_feet
    #         ),
    #         "Privacy": property_data["Privacy"] * 10,
    #         "Maintenance Ease": (property_data["Maintenance Ease"] * 10)
    #     }
    #     # Calculate weighted total
    #     total_score = weighted_score(scores, weights)
    #     scoring_results.append({
    #         "Property": property_data["Property"],
    #         "Housing Type": property_data["Housing Type"],
    #         "Monthly Cost": costs["Total"],
    #         "Within Budget": costs["Total"] <= monthly_budget,
    #         ** scores,
    #         "Overall Score": total_score
    #     })

    # scoring_df = pd.DataFrame(scoring_results)
    # # st.subheader("Property Recommendation")
    # if sum(weights.values()) == 0:
    #     st.warning(
    #         "Select at least one importance weight above zero."
    #     )
    # else:
    #     affordability_properties = scoring_df[scoring_df["Within Budget"]]
    #     if affordability_properties.empty:
    #         st.warning(
    #             "None of the properties meet your monthly budget. "
    #             "Review your options before making a decision."
    #         )
    #     else:
    #         best_property = affordability_properties.loc[scoring_df["Overall Score"].idxmax()]
    #         st.success(
    #             f"Based on your preferences, "
    #             f"{best_property['Property']} "
    #             f"({best_property['Housing Type']}) "
    #             f"is your highest scoring property within budget, "
    #             f"with a score of "
    #             f"{best_property['Overall Score']:.1f}/100"
    #         )

    if not scoring_df.empty:
    # Sort properties by overall score
        # scoring_df = scoring_df.sort_values(
        #     by="Overall Score",
        #     ascending=False
        # )
        st.dataframe(
            scoring_df,
            hide_index=True,
            width="stretch"
        )
    # Temporary measure, may not need it    
    # st.write("Scoring columns:", scoring_df.columns.tolist())
#####################################################################
#                                                                   #
#                     Monthly Cost Breakdown                        #
#                                                                   #
#####################################################################
    st.subheader("Monthly Cost Breakdown")
    costs_df = pd.DataFrame(cost_breakdowns)
    if not costs_df.empty:
        chart_data = costs_df.melt(
            id_vars="Property",
            value_vars=[
                "Mortgage",
                "Property tax",
                "Insurance",
                "Maintenance",
                "HOA"
            ],
            var_name="Expense",
            value_name="Monthly Cost"
        )
        fig = px.bar(
            chart_data,
            x="Property",
            y="Monthly Cost",
            color="Expense",
            barmode="stack",
            title="Estimated Monthly Ownership Costs"
        )
        fig.update_layout(
            yaxis_title = "Monthly Cost ($)",
            xaxis_title = "Housing Type"
        )
        st.plotly_chart(
            fig,
            width="stretch"
        )


#####################################################################
#                                                                   #
#                  Buyer Preference Scoring                         #
#                                                                   #
#####################################################################
    # st.header("Buyer Preference Scoring")
    # scoring_results = []
    # for property_data in active_properties:
    #     # Calculate monthly ownership cost
    #     costs = monthly_ownership_cost(
    #         price=property_data["Price"],
    #         down_payment_percent=down_payment,
    #         annual_rate=interest_rate / 100,
    #         years=loan_years,
    #         annual_property_tax=property_data["Tax"],
    #         annual_insurance=property_data["Insurance"],
    #         monthly_maintenance=property_data["Maintenance"],
    #         monthly_hoa=property_data["HOA"]
    #     )
    #     # Calculate criterion scores
    #     scores = {
    #         "Affordability": affordability_score(
    #             costs["Total"],
    #             monthly_budget
    #         ),
    #         "Living Space": space_score(
    #             property_data["Square Feet"],
    #             desired_square_feet
    #         ),
    #         "Privacy": property_data["Privacy"] * 10,
    #         "Maintenance Ease": (property_data["Maintenance Ease"] * 10)
    #     }
    #     # Calculate weighted total
    #     total_score = weighted_score(scores, weights)
    #     scoring_results.append({
    #         "Property": property_data["Property"],
    #         "Housing Type": property_data["Housing Type"],
    #         "Monthly Cost": costs["Total"],
    #         "Within Budget": costs["Total"] <= monthly_budget,
    #         ** scores,
    #         "Overall Score": total_score
    #     })

    # scoring_df = pd.DataFrame(scoring_results)
    # # st.subheader("Property Recommendation")
    # if sum(weights.values()) == 0:
    #     st.warning(
    #         "Select at least one importance weight above zero."
    #     )
    # else:
    #     affordability_properties = scoring_df[scoring_df["Within Budget"]]
    #     if affordability_properties.empty:
    #         st.warning(
    #             "None of the properties meet your monthly budget. "
    #             "Review your options before making a decision."
    #         )
    #     else:
    #         best_property = affordability_properties.loc[scoring_df["Overall Score"].idxmax()]
    #         st.success(
    #             f"Based on your preferences, "
    #             f"{best_property['Property']} "
    #             f"({best_property['Housing Type']}) "
    #             f"is your highest scoring property within budget, "
    #             f"with a score of "
    #             f"{best_property['Overall Score']:.1f}/100"
    #         )

    # if not scoring_df.empty:
    # # Sort properties by overall score
    #     # scoring_df = scoring_df.sort_values(
    #     #     by="Overall Score",
    #     #     ascending=False
    #     # )
    #     st.dataframe(
    #         scoring_df,
    #         hide_index=True,
    #         width="stretch"
    #     )
    # Temporary measure, may not need it    
    # st.write("Scoring columns:", scoring_df.columns.tolist())

#####################################################################
#                                                                   #
#                 Financial Sensitivity Analysis                    #
#                                                                   #
#####################################################################
    st.header("Financial Sensitivity Analysis")
    st.write(
        "Explore how changing financial assumptions "
        "affect the monthly ownership costs of "
        "your selected properties."
    )
    if st.session_state.properties is not None:
    # for property_data in properties:
        sensitivity_variable = st.selectbox(
            "Choose a financial variable to analyze",
            options=["Down Payment", "Interest Rate"],
            # key="sensitivity_variable_selector"
        )
        if sensitivity_variable == "Down Payment":
            min_value, max_value = st.slider(
                "Down payment range (%)",
                min_value=0,
                max_value=100,
                value=(5, 40),
                step=5
            )
            sensitivity_values = list(
                range(min_value, max_value + 1, 5)
            )
        else:
            min_value, max_value = st.slider(
                "Interest rate range (%)",
                min_value=0.0,
                max_value=15.0,
                value=(4.0, 9.0),
                step=0.5
            )
            sensitivity_values = [
                round(min_value + i * 0.5, 2)
                for i in range(
                    int(round((max_value - min_value) / 0.5)) + 1
                )
            ]
        sensitivity_df = calculate_sensitivity(
            properties=active_properties,
            down_payment=down_payment,
            interest_rate=interest_rate,
            loan_years=loan_years,
            variable=sensitivity_variable,
            values=sensitivity_values
        )
        st.subheader("Sensitivity Results")
        st.dataframe(
            sensitivity_df,
            hide_index=True,
            width="stretch"
        )
        st.subheader("Sensitivity Comparison")
        fig = px.line(
            sensitivity_df,
            x="Value",
            y="Total Monthly Cost",
            color="Property",
            markers=True,
            title=(
                "Effect of " + sensitivity_variable +
                " on Monthly Ownership Costs"
            ),
            labels={
                "Value": (
                    "Interest Rate (%)"
                    if sensitivity_variable == "Interest Rate"
                    else "Down Payment (%)"
                ),
                "Total Monthly Cost": "Monthly Cost ($)"
            }
        )
        # Show the buyer's monthly housing budget
        fig.add_hline(
            y=monthly_budget,
            line_dash="dash",
            annotation_text="Monthly Budget"
        )
        st.plotly_chart(
            fig,
            width="stretch"
        )
        st.subheader("Affordability Across Scenarios")
        # Determine whether each scenario meets the budget
        sensitivity_df["Within Budget"] = (
            sensitivity_df["Total Monthly Cost"] <= monthly_budget
        )
        # Count affordable and total scenarios
        affordability_summary = (
            sensitivity_df.groupby("Property")["Within Budget"]
            .agg(
                **{
                    "Affordable Scenarios": "sum",
                    "Total Scenarios": "count"
                }
                # Affordability_Scenarios="sum",
                # Total_Scenarios="count"
            )
            .reset_index()
        )
        # Calculate the percentage of affordable scenarios
        affordability_summary["Affordable Percentage"] = (
            affordability_summary["Affordable Scenarios"]
            / affordability_summary["Total Scenarios"]
            * 100
        )
        st.dataframe(
            affordability_summary,
            hide_index=True,
            width="stretch"
        )
        fig_affordability = px.bar(
            affordability_summary,
            x="Property",
            y="Affordable Percentage",
            title="Percentage of Tested Scenarios Within Budget",
            text="Affordable Percentage"
        )
        fig_affordability.update_yaxes(range=[0, 100])
        st.plotly_chart(
            fig_affordability,
            width="stretch"
        )



#####################################################################
#                                                                   #
#                  Future Financial Projections                     #
#                                                                   #
#####################################################################
    st.divider()
    st.header("Long-Term Financial Projections")
    st.markdown(
        """
        Explore how the estimated costs of homeownership
        may change over time based on your financial
        assumptions.
        """
    )
    projection_years = st.select_slider(
        "Projection horizon (years)",
        options=[5, 10, 15, 20, 25, 30],
        value=10,
        key="projection_horizon"
    )
    with st.expander(
        "Future expense growth assumptions",
        expanded=True
    ):
        col1, col2 = st.columns(2)
        with col1:
            tax_growth = st.number_input(
                "Annual property tax growth (%)",
                min_value=0.0,
                max_value=20.0,
                value=3.0,
                step=0.5
            )
            hoa_growth = st.number_input(
                "Annual HOA fee growth (%)",
                min_value=0.0,
                max_value=20.0,
                value=4.0,
                step=0.5
            )
        with col2:
            insurance_growth = st.number_input(
                "Annual insurance cost growth (%)",
                min_value=0.0,
                max_value=20.0,
                value=5.0,
                step=0.5
            )
            maintenance_growth = st.number_input(
                "Annual maintenance cost growth (%)",
                min_value=0.0,
                max_value=20.0, 
                value=3.0,
                step=0.5
            )
        st.caption(
            "Growth rates are adjustable assumptions, "
            "not predictions of actual future expenses."
        )
        projection_frames = []
        for _, property_data in costs_df.iterrows():
            property_projection = project_property_costs(
                property_name=property_data["Property"],
                mortgage=property_data["Mortgage"],
                property_tax=property_data["Property tax"],
                insurance=property_data["Insurance"],
                maintenance=property_data["Maintenance"],
                hoa=property_data["HOA"],
                loan_term=loan_years,
                projection_years=projection_years,
                tax_growth=tax_growth,
                insurance_growth=insurance_growth,
                maintenance_growth=maintenance_growth,
                hoa_growth=hoa_growth
            )
            projection_frames.append(property_projection)
        projection_df = pd.concat(
            projection_frames,
            ignore_index=True
        )
#####################################################################
#                                                                   #
#                    Monthly Cost Projections                       #
#                                                                   #
#####################################################################
    st.header("Projected Monthly Cost Breakdown")
    selected_property = st.selectbox(
        "Select a property to examine",
        options=projection_df["Property"].unique(),
        key="projection_property"
    )
    selected_projection = projection_df[
        projection_df["Property"] == selected_property
    ]

    # Choose specific years for graph
    display_years = [0, 5, 10, 20, 30]
    selected_projection = selected_projection[
        selected_projection["Year"].isin(display_years)
    ]

    expense_columns = [
        "Mortgage",
        "Property tax",
        "Insurance",
        "Maintenance",
        "HOA"
    ]

    # Choose specific years for graph
    monthly_cost_long = selected_projection.melt(
        id_vars=["Year"],
        value_vars=expense_columns,
        var_name="Expense category",
        value_name="Monthly cost"
    )
    fig = px.bar(
        monthly_cost_long,
        x="Year",
        y="Monthly cost",
        color="Expense category",
        barmode="stack",
        title=f"Projected Monthly Costs: {selected_property}",
        labels={
            "Year": "Years into the future",
            "Monthly cost": "Monthly cost ($)"
        }
    )
    fig.update_xaxes(type="category")

    # fig = px.bar(
    #     selected_projection,
    #     x="Year",
    #     y=expense_columns,
    #     barmode="stack",
    #     title=f"Projected Monthly Costs: {selected_property}",
    #     labels={
    #         "value": "Monthly cost ($)",
    #         "variable": "Expense category",
    #         "Year": "Years into the future"
    #     }
    # )
    # # Choose specific years for graph
    # selected_years = [0, 5, 10, 20, 30]
    # filtered_df = costs_df[costs_df["Year"].isin(selected_years)]
    # fig = px.bar(filtered_df, x="Year", y=expense_columns)
    # fig.update_xaxes(type="category")
    # st.plotly_chart(fig)


    
    fig.update_layout(
        yaxis_tickprefix="$",
        legend_title_text="Expense category"
    )
    st.plotly_chart(fig, use_container_width=True)
#####################################################################
#                                                                   #
#                   Cost Comparison Projections                     #
#                                                                   #
#####################################################################
    st.subheader("Long-Term Property Cost Comparison")
    fig = px.line(
        projection_df,
        x="Year",
        y="Monthly total",
        color="Property",
        markers=True,
        labels={
            "Year": "Years into the future",
            "Monthly total": "Monthly housing cost ($)"
        }
    )
    fig.update_layout(yaxis_tickprefix="$")
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Future Monthly Cost Summary")
    summary_df = projection_df[
        projection_df["Year"].isin([5, 10, 15, 20, 25, 30])
    ]
    summary_table = summary_df.pivot(
        index="Property",
        columns="Year",
        values="Monthly total"
    )
    summary_table.columns = [
        "Today" if year == 0 else f"Year {year}"
        for year in summary_table.columns
    ]
    st.dataframe(
        summary_table.style.format("${:,.2f}"),
        use_container_width=True
    )
    st.subheader("Cumulative Housing Costs")
    fig = px.line(
        projection_df,
        x="Year",
        y="Cumulative cost",
        color="Property",
        markers=True,
        labels={
            "Year": "Years of ownership",
            "Cumulative cost": "Cumulative housing outflow ($)"
        }
    )
    fig.update_layout(yaxis_tickprefix="$")
    st.plotly_chart(fig, use_container_width=True)

#####################################################################
#                                                                   #
#                    Affordability Projections                      #
#                                                                   #
#####################################################################
    st.subheader("Future Affordability Analysis")
    budget_growth = st.number_input(
        "Expected annual housing budget growth (%)",
        min_value=0.0,
        max_value=15.0,
        value=2.0,
        step=0.5
    )
    projection_df["Projected budget"] = (
        monthly_budget * (1 + budget_growth / 100)
        ** projection_df["Year"]
    )
    projection_df["Budget surplus"] = (
        projection_df["Projected budget"]
        - projection_df["Monthly total"]
    )
    affordability_property = st.selectbox(
        "Select a property for affordability analysis",
        options=projection_df["Property"].unique(),
        key="affordability_property"
    )
    affordability_df = projection_df[
        projection_df["Property"] == affordability_property
    ]
    fig = px.line(
        affordability_df,
        x="Year",
        y=["Monthly total", "Projected budget"],
        markers=True,
        labels={
            "value": "Monthly amount ($)",
            "variable": "Financial measure",
            "Year": "Years into the future"
        }
    )
    fig.update_layout(yaxis_tickprefix="$")
    st.plotly_chart(fig, use_container_width=True)
    over_budget = affordability_df[
        affordability_df["Budget surplus"] < 0
    ]
    if not over_budget.empty:
        first_year = int(over_budget["Year"].min())
        if first_year == 0:
            st.warning(
                "This property currently exceeds your "
                "monthly housing budget."
            )
        else:
            st.warning(
                f"This property is projected to exceed "
                f"you monthly housing budget in year "
                f"{first_year}."
            )
    else:
        st.success(
            f"This property remains within the projected "
            f"housing budget over the selected "
            f"{projection_years}-year horizon."
        )

#####################################################################
#                                                                   #
#                     Sensitivity Projections                       #
#                                                                   #
#####################################################################
    st.subheader("Future Financial Sensitivity Analysis")
    sensitivity_property = st.selectbox(
        "Select a property for sensitivity analysis",
        options=costs_df["Property"].unique(),
        key="future_sensitivity_property"
    )
    growth_adjustment = st.slider(
        "Expense growth sensitivity (percentage points)",
        min_value=0.0,
        max_value=5.0,
        value=2.0,
        step=0.5
    )
    property_data = costs_df[
        costs_df["Property"] == sensitivity_property
    ].iloc[0]
    scenarios = {
        "Low growth": -growth_adjustment,
        "Base case": 0.0,
        "High growth": growth_adjustment
    }
    sensitivity_frames = []
    for scenario_name, adjustment in scenarios.items():
        scenario_projection = project_property_costs(
            property_name=sensitivity_property,
            mortgage=property_data["Mortgage"],
            property_tax=property_data["Property tax"],
            insurance=property_data["Insurance"],
            maintenance=property_data["Maintenance"],
            hoa=property_data["HOA"],
            loan_term=loan_years,
            projection_years=projection_years,
            tax_growth=max(0, tax_growth + adjustment),
            hoa_growth=max(0, hoa_growth + adjustment),
            insurance_growth=max(0, insurance_growth + adjustment),
            maintenance_growth=max(0, maintenance_growth + adjustment)
        )
        scenario_projection["Scenario"] = scenario_name
        sensitivity_frames.append(scenario_projection)
    sensitivity_df = pd.concat(
        sensitivity_frames,
        ignore_index=True
    )
    fig = px.line(
        sensitivity_df,
        x="Year",
        y="Monthly total",
        color="Scenario",
        markers=True,
        title=f"Future Financial Sensitivity: {sensitivity_property}",
        labels={
            "Year": "Years into the future",
            "Monthly total": "Projected monthly cost ($)"
        },
        color_discrete_map={
            "Low growth": "green",
            "Base case": "blue",
            "High growth": "red"
        }
    )
    fig.update_layout(yaxis_tickprefix="$")
    st.plotly_chart(fig, use_container_width=True)


#####################################################################
#                                                                   #
#                    Overall Property Scores                        #
#                                                                   #
#####################################################################
    st.subheader("Overall Property Scores")
    fig = px.bar(
        scoring_df,
        x="Property",
        y="Overall Score",
        color="Housing Type",
        text="Overall Score",
        title="Weighted Property Comparison"
    )
    fig.update_traces(
        texttemplate="%{text:.1f}",
        textposition="outside"
    )
    fig.update_yaxes(range=[0, 110])
    st.plotly_chart(fig, width="stretch")

#####################################################################
#                                                                   #
#                     Property Recommendation                       #
#                                                                   #
#####################################################################
    # st.subheader("Property Recommendation")
    # if sum(weights.values()) == 0:
    #     st.warning(
    #         "Select at least one importance weight above zero."
    #     )
    # else:
    #     affordability_properties = scoring_df[scoring_df["Within Budget"]]
    #     if affordability_properties.empty:
    #         st.warning(
    #             "None of the properties meet your monthly budget. "
    #             "Review your options before making a decision."
    #         )
    #     else:
    #         best_property = affordability_properties.loc[scoring_df["Overall Score"].idxmax()]
    #         st.success(
    #             f"Based on your preferences, "
    #             f"{best_property['Property']} "
    #             f"({best_property['Housing Type']}) "
    #             f"is your highest scoring property within budget, "
    #             f"with a score of "
    #             f"{best_property['Overall Score']:.1f}/100"
    #         )


#####################################################################
#                                                                   #
#                    Property Comparison Table                      #
#                                                                   #
#####################################################################
    # st.subheader("Property Comparison Table")
    # st.dataframe(
    #     results_df,
    #     hide_index=True,
    #     width="stretch"
    # )


#####################################################################
#                                                                   #
#                       Decision Guidance                           #
#                                                                   #
#####################################################################
    # st.header("Decision Guidance")

    # affordable = results_df[
    #     results_df["Within Budget"]
    # ]

    # if affordable.empty:
    #     st.warning("None of the properties meet your monthly housing budget.")
    # else:
    #     cheapest = affordable.loc[
    #         affordable["Total Monthly Cost"].idxmin()
    #     ]
    #     st.success(
    #         f"The lowest cost property within your budget is "
    #         f"the {cheapest['Property']}, with an estimated "
    #         f"monthly cost of "
    #         f"${cheapest['Total Monthly Cost']:,.2f}."
    #     )

    st.info(
        "These estimates exclude PMI (private mortgage insurance), "
        "closing costs, and other potential ownership expenses.  "
        "The lowest cost property is not necessarily the best "
        "overall choice."
    )

# form1.header("3 options to choose from")
# home1 = form1.text_input("Enter the 1st property you're interested in")
# home2 = form1.text_input("Enter the 2nd property you're interested in")
# home3 = form1.text_input("Enter the 3rd property you're interested in")
# st.write("3 options to choose from")
# with st.form(key="option1"):
#     home1 = st.text_input("Enter the 1st property you're interested in", key="h1")
#     purchasePrice1 = st.text_input("Enter the purchase price")
#     downPayment1 = st.text_input("Enter the down payment amount")
#     closingCosts1 = st.text_input("Enter the closing costs")
#     yearBuilt1 = st.text_input("Enter the year built")
#     propertyTaxRate1 = st.text_input("Enter the property tax rate")
#     insurance1 = st.text_input("Enter the monthly insurance cost")
#     hoa1 = st.text_input("Enter the monthly HOA fee")
#     electricity1 = st.text_input("Enter the monthly cost for electricity")
#     water1 = st.text_input("Enter the monthly cost for water")
#     sewer1 = st.text_input("Enter the monthly cost for sewer")
#     garbage1 = st.text_input("Enter the monthly cost for garbage")
#     gas1 = st.text_input("Enter the monthly cost for gas")
#     entered1 = st.form_submit_button("Enter")
# with st.form(key="option2"):
#     home2 = st.text_input("Enter the 2nd property you're interested in", key="h2")
#     purchasePrice2 = st.text_input("Enter the purchase price")
#     downPayment2 = st.text_input("Enter the down payment amount")
#     closingCosts2 = st.text_input("Enter the closing costs")
#     yearBuilt2 = st.text_input("Enter the year built")
#     propertyTaxRate2 = st.text_input("Enter the property tax rate")
#     insurance2 = st.text_input("Enter the monthly insurance cost")
#     hoa2 = st.text_input("Enter the monthly HOA fee")
#     electricity2 = st.text_input("Enter the monthly cost for electricity")
#     water2 = st.text_input("Enter the monthly cost for water")
#     sewer2 = st.text_input("Enter the monthly cost for sewer")
#     garbage2 = st.text_input("Enter the monthly cost for garbage")
#     gas2 = st.text_input("Enter the monthly cost for gas")
#     entered2 = st.form_submit_button("Enter")
# with st.form(key="option3"):
#     home3 = st.text_input("Enter the 3rd property you're interested in", key="h3")
#     purchasePrice3 = st.text_input("Enter the purchase price")
#     downPayment3 = st.text_input("Enter the down payment amount")
#     closingCosts3 = st.text_input("Enter the closing costs")
#     yearBuilt3 = st.text_input("Enter the year built")
#     propertyTaxRate3 = st.text_input("Enter the property tax rate")
#     insurance3 = st.text_input("Enter the monthly insurance cost")
#     hoa3 = st.text_input("Enter the monthly HOA fee")
#     electricity3 = st.text_input("Enter the monthly cost for electricity")
#     water3 = st.text_input("Enter the monthly cost for water")
#     sewer3 = st.text_input("Enter the monthly cost for sewer")
#     garbage3 = st.text_input("Enter the monthly cost for garbage")
#     gas3 = st.text_input("Enter the monthly cost for gas")
#     entered3 = st.form_submit_button("Enter")
# with st.form(key="generals"):
#     interestRate = st.text_input("Enter the interest rate")
#     loanTerm = st.text_input("Enter the loan term")
#     internet = st.text_input("Enter the monthly cost for internet")
# entered4 = st.button("Enter")
# form1 = st.form(key="3 options")
# if entered1:
#     form1.write(f"Property 1:  {home1}")
#     form1.write(f"Purchase Price:  {purchasePrice1}")
#     form1.write(f"Down Payment Amount:  {downPayment1}")
#     form1.write(f"Closing Costs:  {closingCosts1}")
#     form1.write(f"Year Built:  {yearBuilt1}")
#     form1.write(f"Property Tax:  {propertyTaxRate1}")
#     form1.write(f"Insurance:  {insurance1}")
#     form1.write(f"HOA fee:  {hoa1}")
#     form1.write(f"Electricity:  {electricity1}")
#     form1.write(f"Water:  {water1}")
#     form1.write(f"Sewer:  {sewer1}")
#     form1.write(f"Garbage:  {garbage1}")
#     form1.write(f"Gas:  {gas1}")

# if entered2:
#     form1.write(f"Property 2:  {home2}")
#     form1.write(f"Purchase Price:  {purchasePrice2}")
#     form1.write(f"Down Payment Amount:  {downPayment2}")
#     form1.write(f"Closing Costs:  {closingCosts2}")
#     form1.write(f"Year Built:  {yearBuilt2}")
#     form1.write(f"Property Tax:  {propertyTaxRate2}")
#     form1.write(f"Insurance:  {insurance2}")
#     form1.write(f"HOA fee:  {hoa2}")
#     form1.write(f"Electricity:  {electricity2}")
#     form1.write(f"Water:  {water2}")
#     form1.write(f"Sewer:  {sewer2}")
#     form1.write(f"Garbage:  {garbage2}")
#     form1.write(f"Gas:  {gas2}")

# if entered3:
#     form1.write(f"Property 3:  {home3}")
#     form1.write(f"Purchase Price:  {purchasePrice3}")
#     form1.write(f"Down Payment Amount:  {downPayment3}")
#     form1.write(f"Closing Costs:  {closingCosts3}")
#     form1.write(f"Year Built:  {yearBuilt3}")
#     form1.write(f"Property Tax:  {propertyTaxRate3}")
#     form1.write(f"Insurance:  {insurance3}")
#     form1.write(f"HOA fee:  {hoa3}")
#     form1.write(f"Electricity:  {electricity3}")
#     form1.write(f"Water:  {water3}")
#     form1.write(f"Sewer:  {sewer3}")
#     form1.write(f"Garbage:  {garbage3}")
#     form1.write(f"Gas:  {gas3}")

# if entered4:
#     form1.write(f"Interest Rate:  {interestRate}")
#     form1.write(f"Loan Term:  {loanTerm}")
#     form1.write(f"Internet:  {internet}")

# def mortgage_payment(principal, annual_rate, years):
#     if principal < 0 or annual_rate < 0 or years <= 0:
#         raise ValueError("Invalid mortgage parameters")
#     n = years * 12
#     r = annual_rate / 12
#     if r == 0:
#         return principal / n
#     growth = math.pow(1 + r, n)
#     return principal * r * growth / (growth - 1)

# # purchasePrice1Int = int(purchasePrice1)
# # interestRateInt = int(interestRate)
# # loanTermInt = int(loanTerm)
# # payment1 = mortgage_payment(principal=purchasePrice1Int, annual_rate=interestRateInt, years=loanTermInt)
# # st.write(f"Monthly payment 1: ${payment1:,.2f}")

# payment = mortgage_payment(principal=100, annual_rate=0.05, years=30)
# st.write(f"Monthly payment: ${payment:,.2f}")



# button1 = st.button("Click Me")
# if button1:
#     st.write("This is some text")

# st.header("Start of the Checkbox Section")
# like = st.checkbox("Do you like this app?")
# button2 = st.button("Submit")
# if button2:
#     if like:
#         st.write("Thanks.  I like it too.")
#     else:
#         st.write("I'm sorry.  You have bad tastes.")

# st.header("Start of the Radio Button Section")
# animal = st.radio("What animal is your favourite?", ("Lion", "Tiger", "Bear"))
# button3 = st.button("Submit Animal")
# if button3:
#     st.write(animal)
#     if animal == "Lion":
#         st.write("ROAR!")

# st.header("Start of the Selectbox Section")
# animal2 = st.selectbox("What animal is your favourite?", ("Lion", "Tiger", "Bear"))
# button4 = st.button("Submit Animal 2")
# if button4:
#     st.write(animal2)
#     if animal2 == "Lion":
#         st.write("ROAR!")

# st.header("Start of the Multiselect Section")
# options = st.multiselect("What animals do you like?", ["Lion", "Tiger", "Bear"])
# button5 = st.button("Print Animals")
# if button5:
#     st.write(options)

# st.header("Start of the Slider Section")
# epochs_num = st.slider("How many epochs?", 1, 100, 10)
# if st.button("Slider Button"):
#     st.write(epochs_num)

# st.header("Start of the Text Input Section")
# user_text = st.text_input("What's your favourite movie?", "Star Wars")
# if st.button("Text button"):
#     st.write(int(user_text))

# user_num = st.number_input("What's your favourite number?")
# if st.button("Number Button"):
#     st.write(user_num)

# def run_sentiment_analysis(txt):
#     st.write(f"Analysis Done. {txt}")
# txt = st.text_area('Text to analyze', '''Quarterbacks Kirk Cousins (Atlanta to Las Vegas), Kyler Murray (Arizona to Minnesota), Tua Tagovailoa (Miami to Atlanta), and Malik Willis (Green Bay to Miami)''')
# st.write('Sentiment:', run_sentiment_analysis(txt))
