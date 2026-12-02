"""Streamlit dashboard. Run `python -m cloudspend.run` first, then: streamlit run app.py"""
import json

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Cloud Spend Intelligence", layout="wide")
daily = pd.read_csv("output/daily_costs.csv", parse_dates=["date"])
alerts = pd.read_csv("output/anomalies.csv", parse_dates=["date"])
recs = pd.read_csv("output/recommendations.csv")
facts = json.load(open("output/facts.json"))

st.title("Cloud Spend Intelligence")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Spend this month", f"${facts['total_spend']:,}", f"{facts['change_pct']}% vs prior")
c2.metric("Next month forecast", f"${facts['next_month_forecast']:,}")
c3.metric("Anomaly excess cost", f"${facts['anomaly_excess_cost']:,}")
c4.metric("Savings opportunity", f"${facts['savings_opportunity']:,}/mo")

teams = st.multiselect("Teams", sorted(daily.team.unique()), default=sorted(daily.team.unique()))
view = daily[daily.team.isin(teams)]
st.subheader("Daily spend by service")
st.line_chart(view.pivot_table(index="date", columns="service", values="cost", aggfunc="sum"))

st.subheader("Cost anomalies")
st.dataframe(alerts[alerts.team.isin(teams)].sort_values("excess_cost", ascending=False), use_container_width=True)

st.subheader("Optimization recommendations")
st.dataframe(recs[recs.team.isin(teams)].sort_values("est_monthly_savings", ascending=False), use_container_width=True)
