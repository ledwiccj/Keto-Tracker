import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from datetime import timedelta

# --- 1. PAGE SETUP ---
st.set_page_config(page_title="Keto Macro Tracker", layout="wide")
st.title("🥩 Keto Macro & Weight Tracker")

# --- 2. LOAD DATA ---
@st.cache_data
def load_data():
    df = pd.read_csv('data.csv')
    if df.empty:
        return df
    df['Date'] = pd.to_datetime(df['Date'])
    df = df.sort_values('Date')
    
    # Calculate 7-day rolling averages on the fly!
    df['7-Day Weight Avg'] = df['Weight'].rolling(window=7, min_periods=1).mean()
    df['Net Carbs'] = df['Carbs'] - df['Fiber']
    return df

df = load_data()

if df.empty:
    st.warning("Your data.csv file is empty! Please add some rows of data to see the chart.")
    st.stop()

# --- 3. SIDEBAR CONTROLS ---
st.sidebar.header("Chart Controls")

min_date = df['Date'].min().date()
max_date = df['Date'].max().date()

start_date, end_date = st.sidebar.date_input(
    "Select Date Range",
    value=(max_date - timedelta(days=90) if max_date >= min_date + timedelta(days=90) else min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

# Axis Boundaries
st.sidebar.subheader("Adjust Boundaries")
weight_min = st.sidebar.number_input("Min Weight (lbs)", value=int(df['Weight'].min()) - 5 if not pd.isna(df['Weight'].min()) else 150)
weight_max = st.sidebar.number_input("Max Weight (lbs)", value=int(df['Weight'].max()) + 5 if not pd.isna(df['Weight'].max()) else 250)
macro_max = st.sidebar.number_input("Max Macros (g)", value=300)

mask = (df['Date'].dt.date >= start_date) & (df['Date'].dt.date <= end_date)
filtered_df = df.loc[mask]

# --- 4. BUILD THE CHART ---
st.subheader("Weight vs. Macros")

fig = go.Figure()

fig.add_trace(go.Bar(x=filtered_df['Date'], y=filtered_df['Fat'], name='Fat (g)', marker_color='#FFA07A', opacity=0.7))
fig.add_trace(go.Bar(x=filtered_df['Date'], y=filtered_df['Protein'], name='Protein (g)', marker_color='#87CEFA', opacity=0.7))
fig.add_trace(go.Bar(x=filtered_df['Date'], y=filtered_df['Net Carbs'], name='Net Carbs (g)', marker_color='#98FB98', opacity=0.7))

fig.add_trace(go.Scatter(x=filtered_df['Date'], y=filtered_df['Weight'], name='Daily Weight', mode='lines+markers', yaxis='y2', line=dict(color='white', width=2)))
fig.add_trace(go.Scatter(x=filtered_df['Date'], y=filtered_df['7-Day Weight Avg'], name='7-Day Avg Weight', mode='lines', yaxis='y2', line=dict(color='yellow', width=3, dash='dot')))

fig.update_layout(
    barmode='stack',
    hovermode='x unified',
    yaxis=dict(title="Macros (grams)", range=[0, macro_max], side="left"),
    yaxis2=dict(title="Weight (lbs)", range=[weight_min, weight_max], side="right", overlaying="y", showgrid=False),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
)

st.plotly_chart(fig, use_container_width=True)

with st.expander("View Raw Data"):
    st.dataframe(filtered_df)
