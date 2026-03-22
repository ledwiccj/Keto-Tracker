import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from datetime import timedelta, date
import os

# --- 1. PAGE SETUP ---
st.set_page_config(page_title="Keto Macro Tracker", layout="wide")
st.title("🥩 Keto Macro & Weight Tracker")

FILE_PATH = 'data.csv'

# --- 2. LOAD & SAVE DATA ---
@st.cache_data
def load_data():
    if os.path.exists(FILE_PATH):
        df = pd.read_csv(FILE_PATH)
    else:
        df = pd.DataFrame(columns=['Date', 'Weight', 'Calories', 'Carbs', 'Fiber', 'Fat', 'Protein'])
        return df
        
    if not df.empty:
        df['Date'] = pd.to_datetime(df['Date'])
        df = df.sort_values('Date')
        
        # Calculate 7-day rolling averages and net carbs on the fly!
        df['7-Day Weight Avg'] = df['Weight'].rolling(window=7, min_periods=1).mean()
        df['Net Carbs'] = df['Carbs'] - df['Fiber']
    return df

def save_data(new_df):
    cols_to_save = ['Date', 'Weight', 'Calories', 'Carbs', 'Fiber', 'Fat', 'Protein']
    save_df = new_df.copy()
    save_df['Date'] = pd.to_datetime(save_df['Date']).dt.strftime('%Y-%m-%d')
    save_df[cols_to_save].to_csv(FILE_PATH, index=False)
    load_data.clear() # Clears the cache so the chart updates instantly!

df = load_data()

# --- 3. SIDEBAR CONTROLS ---
st.sidebar.header("Chart Controls")

if not df.empty:
    min_date = df['Date'].min().date()
    max_date = df['Date'].max().date()
else:
    min_date = date.today() - timedelta(days=90)
    max_date = date.today()

start_date, end_date = st.sidebar.date_input(
    "Select Date Range",
    value=(max_date - timedelta(days=90) if max_date >= min_date + timedelta(days=90) else min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

# Axis Boundaries
st.sidebar.subheader("Adjust Boundaries")
weight_min = st.sidebar.number_input("Min Weight (lbs)", value=int(df['Weight'].min()) - 5 if not df.empty and not pd.isna(df['Weight'].min()) else 150)
weight_max = st.sidebar.number_input("Max Weight (lbs)", value=int(df['Weight'].max()) + 5 if not df.empty and not pd.isna(df['Weight'].max()) else 250)
macro_max = st.sidebar.number_input("Max Macros (g)", value=300)

if not df.empty:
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
else:
    st.warning("No data available. Add some entries below!")

# --- 5. DATA ENTRY & EDITING ---
st.markdown("---")
st.subheader("📝 Log or Edit Data")

tab1, tab2 = st.tabs(["Add New Entry", "Edit Historical Data"])

with tab1:
    st.write("Log your daily metrics here.")
    with st.form("new_entry_form"):
        col1, col2, col3 = st.columns(3)
        with col1:
            new_date = st.date_input("Date", value=date.today())
            new_weight = st.number_input("Weight (lbs)", min_value=100.0, max_value=400.0, value=200.0, step=0.1)
            new_cals = st.number_input("Calories", min_value=0, max_value=10000, value=2000, step=50)
        with col2:
            new_carbs = st.number_input("Carbs (g)", min_value=0.0, value=20.0)
            new_fiber = st.number_input("Fiber (g)", min_value=0.0, value=10.0)
        with col3:
            new_fat = st.number_input("Fat (g)", min_value=0.0, value=150.0)
            new_protein = st.number_input("Protein (g)", min_value=0.0, value=150.0)
            
        submitted = st.form_submit_button("Save Entry")
        
        if submitted:
            new_row = pd.DataFrame({
                'Date': [pd.to_datetime(new_date)], 'Weight': [new_weight], 'Calories': [new_cals],
                'Carbs': [new_carbs], 'Fiber': [new_fiber], 'Fat': [new_fat], 'Protein': [new_protein]
            })
            
            # If the date already exists, replace it. Otherwise append it.
            if not df.empty:
                df = df[df['Date'].dt.date != new_date]
                df = pd.concat([df, new_row], ignore_index=True)
            else:
                df = new_row
                
            save_data(df)
            st.rerun()

with tab2:
    st.write("Modify existing entries, fix typos, or delete rows entirely.")
    edit_cols = ['Date', 'Weight', 'Calories', 'Carbs', 'Fiber', 'Fat', 'Protein']
    
    if not df.empty:
        # The data_editor allows you to edit cells directly just like Excel!
        edited_df = st.data_editor(
            df[edit_cols].copy(),
            num_rows="dynamic",
            use_container_width=True,
            key="data_editor"
        )
        
        colA, colB = st.columns([1, 4])
        with colA:
            if st.button("Save Edits"):
                save_data(edited_df)
                st.rerun()
        with colB:
            # Download button to backup your data locally
            csv = df[edit_cols].to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Download Backup CSV",
                data=csv,
                file_name='keto_backup.csv',
                mime='text/csv',
            )
