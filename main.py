import streamlit as st
import pandas as pd
import plotly.express as px
import json
import os

st.set_page_config(
    page_title="UPI Payments Analytics Dashboard",
    page_icon="💳",
    layout="wide"
)

DATA_PATH = "cleaned_upi_transactions_2024.csv"
GEOJSON_PATH = "indian_states_clean_final.geojson"


# ----------------------------------------------------------------------
# Cached data loaders (with proper error handling instead of crashing)
# ----------------------------------------------------------------------
@st.cache_data
def load_data(path: str) -> pd.DataFrame:
    return pd.read_csv(path)


@st.cache_data
def load_geojson(path: str) -> dict:
    with open(path, "r") as f:
        return json.load(f)


if not os.path.exists(DATA_PATH):
    st.error(f"❌ Could not find `{DATA_PATH}`. Please place the file next to `main.py` and reload.")
    st.stop()

try:
    df = load_data(DATA_PATH)
except Exception as e:
    st.error(f"❌ Failed to load transaction data: {e}")
    st.stop()

if df.empty:
    st.warning("The dataset loaded successfully but contains no rows.")
    st.stop()


# ----------------------------------------------------------------------
# Sidebar — real, working filters (previously the UI claimed the data
# was "filtered" but no filter controls existed at all)
# ----------------------------------------------------------------------
st.sidebar.title("🔍 Filters")

if st.sidebar.button("♻️ Reset Filters"):
    st.rerun()


def multiselect_filter(label, column):
    if column not in df.columns:
        return None
    options = sorted(df[column].dropna().unique().tolist())
    return st.sidebar.multiselect(label, options, default=options)


status_sel = multiselect_filter("Transaction Status", "transaction_status")
type_sel = multiselect_filter("Transaction Type", "transaction type")
merchant_sel = multiselect_filter("Merchant Category", "merchant_category")
sender_bank_sel = multiselect_filter("Sender Bank", "sender_bank")
state_sel = multiselect_filter("Sender State", "sender_state")
day_sel = multiselect_filter("Day of Week", "day_of_week")

fraud_only = st.sidebar.checkbox("🚨 Show fraud transactions only", value=False)

if "amount (INR)" in df.columns:
    amt_min, amt_max = float(df["amount (INR)"].min()), float(df["amount (INR)"].max())
    amt_range = st.sidebar.slider(
        "Amount Range (₹)",
        min_value=amt_min,
        max_value=amt_max,
        value=(amt_min, amt_max)
    )
else:
    amt_range = None

# Build the filter mask
mask = pd.Series(True, index=df.index)

if status_sel is not None:
    mask &= df["transaction_status"].isin(status_sel)
if type_sel is not None:
    mask &= df["transaction type"].isin(type_sel)
if merchant_sel is not None:
    mask &= df["merchant_category"].isin(merchant_sel)
if sender_bank_sel is not None:
    mask &= df["sender_bank"].isin(sender_bank_sel)
if state_sel is not None:
    mask &= df["sender_state"].isin(state_sel)
if day_sel is not None:
    mask &= df["day_of_week"].isin(day_sel)
if fraud_only and "fraud_flag" in df.columns:
    mask &= df["fraud_flag"] == 1
if amt_range is not None:
    mask &= df["amount (INR)"].between(amt_range[0], amt_range[1])

filtered_data = df.loc[mask].copy()

st.sidebar.markdown("---")
st.sidebar.caption(f"Showing **{len(filtered_data):,}** of **{len(df):,}** total transactions")


# ----------------------------------------------------------------------
# Header
# ----------------------------------------------------------------------
st.success(f"UPI Payments 2024 — Filtered data: {len(filtered_data):,} rows")

st.title("💳 UPI Payments Analytics Dashboard 2024")
st.divider()
st.caption(
    "An interactive dashboard for exploring UPI transaction trends, spending patterns, fraud analysis, banking insights, device usage, and user behavior across India in 2024."
)

st.divider()

if filtered_data.empty:
    st.warning("⚠️ No transactions match the selected filters. Adjust the filters in the sidebar to see results.")
    st.stop()

st.title('📊 Dashboard Overview')

col1, col2, col3 = st.columns(3)
col4, col5, col6 = st.columns(3)

col1.metric("💰 Total Transaction Value", f"₹{filtered_data['amount (INR)'].sum():,.0f}")
col2.metric("🔄 Total Transactions", f"{len(filtered_data):,}")

success_rate = (filtered_data["transaction_status"] == "SUCCESS").mean() * 100
col3.metric(label="✅ Success Rate", value=f"{success_rate:.2f}%")

col4.metric("🏦 Banking Partners", filtered_data['sender_bank'].nunique())
col5.metric("🛒 Merchant Categories", filtered_data['merchant_category'].nunique())
col6.metric("🛡️ Fraud Detection Rate", f"{filtered_data['fraud_flag'].mean()*100:.2f}%")

st.markdown("""
<style>
button[data-baseweb="tab"]{
    font-size:25px;
    font-weight:800;
    padding:12px 28px;
    margin-right:12px;
    border-radius:12px;
}

button[data-baseweb="tab"]:hover{
    background:#f1f5f9;
    transform:translateY(-2px);
    transition:0.3s;
}
</style>
""", unsafe_allow_html=True)

tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
    "💳 Transactions",
    "🛡️ Fraud",
    "👥 Customers",
    "🏦 Bank Analytics",
    "🛍️ Merchant Analytics",
    "🌍 Location Analytics",
    "📋 Cleaned Dataset"
])

DAYS_ORDER = [
    'Monday', 'Tuesday', 'Wednesday',
    'Thursday', 'Friday', 'Saturday', 'Sunday'
]

# ========================================================================
# TAB 1 — Transactions
# ========================================================================
with tab1:
    st.header("Transactions Types")

    trans_type_count = filtered_data['transaction type'].value_counts().reset_index()
    trans_type_count.columns = ['Transaction Type', 'Count']

    fig = px.bar(
        trans_type_count,
        x='Transaction Type',
        y='Count',
        color='Transaction Type',
        text='Count'
    )
    fig.update_traces(width=0.45)
    st.plotly_chart(fig, use_container_width=True)

    # Pie Chart
    fig = px.pie(
        trans_type_count,
        names='Transaction Type',
        values='Count',
        hole=0.45,
        color='Transaction Type'
    )
    fig.update_traces(
        textposition='inside',
        textinfo='percent+label',
        pull=[0.03] * len(trans_type_count),
        marker=dict(line=dict(color='white', width=2))
    )
    fig.update_layout(
        title="Transaction Type Distribution",
        title_x=0.3,
        legend_title="Transaction Type",
        height=500
    )
    st.plotly_chart(fig, use_container_width=True)

    st.divider()
    st.header('📌 Key Insights')
    col1, col2, col3 = st.columns(3)

    top_type = trans_type_count['Transaction Type'].iloc[0]
    top_count = trans_type_count['Count'].iloc[0]
    total_types = filtered_data['transaction type'].nunique()
    dominance = (top_count / len(filtered_data)) * 100

    with col1:
        st.metric("🏆 Most Used Type", top_type, f"{top_count:,} Txns")

    with col2:
        st.metric("💳 Transaction Types", total_types)

    with col3:
        st.metric("📈 Top Type Share", f"{dominance:.1f}%")

    st.subheader("📊 Transaction Highlights")
    st.caption("Explore the key metrics that highlight transaction behavior and payment trends.")


# ========================================================================
# TAB 2 — Fraud
# ========================================================================
with tab2:
    st.header("🛡️ Fraud Analysis")

    fraud_week = (
        filtered_data[filtered_data['fraud_flag'] == 1]
        .groupby('day_of_week')
        .size()
        .reset_index(name='Fraud Count')
    )

    fraud_week['day_of_week'] = pd.Categorical(
        fraud_week['day_of_week'],
        categories=DAYS_ORDER,
        ordered=True
    )
    fraud_week = fraud_week.sort_values('day_of_week')

    if fraud_week.empty:
        st.info("No fraudulent transactions found in the current filter selection.")
    else:
        fig = px.line(
            fraud_week,
            x='day_of_week',
            y='Fraud Count',
            markers=True,
            title='Fraud Trend by Day of Week'
        )
        fig.update_traces(line=dict(width=4), marker=dict(size=9))
        fig.update_layout(
            xaxis_title="Day of Week",
            yaxis_title="Fraud Transactions",
            hovermode="x unified",
            template="plotly_white"
        )
        st.plotly_chart(fig, use_container_width=True)

    # Count fraud vs genuine transactions
    fraud_status = filtered_data['fraud_flag'].value_counts().reset_index()
    fraud_status.columns = ['Status', 'Count']
    fraud_status['Status'] = fraud_status['Status'].map({0: '🟢 Genuine', 1: '🔴 Fraud'})

    fig = px.pie(
        fraud_status,
        names='Status',
        values='Count',
        hole=0.55,
        color='Status',
        color_discrete_map={'🟢 Genuine': '#2ECC71', '🔴 Fraud': '#E74C3C'}
    )
    fig.update_traces(
        textposition='inside',
        textinfo='percent+label',
        pull=[0.08 if s == '🔴 Fraud' else 0 for s in fraud_status['Status']],
        marker=dict(line=dict(color='red', width=2))
    )
    fig.update_layout(
        title='🛡️ Fraud vs Genuine Transactions',
        title_x=0.25,
        legend_title='Transaction Status',
        height=650
    )
    st.plotly_chart(fig, use_container_width=True)
    st.divider()

    st.subheader("📊 Fraud Insights")
    st.caption("Monitor key fraud indicators to identify suspicious transaction patterns and overall payment security.")

    fraud_count = filtered_data['fraud_flag'].sum()
    fraud_rate = (filtered_data['fraud_flag'].mean()) * 100
    fraud_amount = filtered_data.loc[filtered_data['fraud_flag'] == 1, 'amount (INR)'].sum()

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("🚨 Fraud Cases", f"{fraud_count:,}")
    with col2:
        st.metric("📉 Fraud Rate", f"{fraud_rate:.2f}%")
    with col3:
        st.metric("💰 Fraud Amount", f"₹{fraud_amount:,.0f}")


# ========================================================================
# TAB 3 — Customers
# ========================================================================
with tab3:
    col1, col2 = st.columns(2)

    with col1:
        sender_age = filtered_data['sender_age_group'].value_counts().reset_index()
        sender_age.columns = ['Sender Age Group', 'Transaction Count']

        fig = px.bar(
            sender_age,
            x='Sender Age Group',
            y='Transaction Count',
            color='Sender Age Group',
            text='Transaction Count',
            title='👤 Sender Age Group Distribution'
        )
        fig.update_traces(textposition='outside', width=0.5)
        fig.update_layout(
            bargap=0.35,
            xaxis_title=None,
            yaxis_title='Transactions',
            showlegend=False,
            height=450
        )
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        receiver_age = filtered_data['receiver_age_group'].value_counts().reset_index()
        receiver_age.columns = ['Receiver Age Group', 'Transaction Count']

        fig = px.bar(
            receiver_age,
            x='Receiver Age Group',
            y='Transaction Count',
            color='Receiver Age Group',
            text='Transaction Count',
            title='👥 Receiver Age Group Distribution'
        )
        fig.update_traces(textposition='outside', width=0.5)
        fig.update_layout(
            bargap=0.35,
            xaxis_title=None,
            yaxis_title='Transactions',
            showlegend=False,
            height=450
        )
        st.plotly_chart(fig, use_container_width=True)

    st.divider()
    col1, col2 = st.columns(2)

    with col1:
        fig = px.pie(
            sender_age,
            names='Sender Age Group',
            values='Transaction Count',
            hole=0.5,
            title='🥧 Sender Age Group Share'
        )
        fig.update_traces(textinfo='percent+label', marker=dict(line=dict(color='white', width=2)))
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        fig = px.pie(
            receiver_age,
            names='Receiver Age Group',
            values='Transaction Count',
            hole=0.5,
            title='🥧 Receiver Age Group Share'
        )
        fig.update_traces(textinfo='percent+label', marker=dict(line=dict(color='white', width=2)))
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("👥 Customer Insights")
    st.caption("Analyze transaction patterns across sender and receiver age groups to better understand customer demographics.")

    top_sender = filtered_data['sender_age_group'].mode()[0]
    top_receiver = filtered_data['receiver_age_group'].mode()[0]
    total_age_groups = filtered_data['sender_age_group'].nunique()

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("👤 Top Sender Age Group", top_sender)
    with col2:
        st.metric("👥 Top Receiver Age Group", top_receiver)
    with col3:
        st.metric("📊 Total Age Groups", total_age_groups)


# ========================================================================
# TAB 4 — Bank Analytics
# ========================================================================
with tab4:
    col1, col2 = st.columns(2)

    with col1:
        sender_bank = filtered_data['sender_bank'].value_counts().head(10).reset_index()
        sender_bank.columns = ['Sender Bank', 'Transactions']

        fig = px.bar(
            sender_bank,
            x='Transactions',
            y='Sender Bank',
            orientation='h',
            color='Transactions',
            text='Transactions',
            title='🏦 Top 10 Sender Banks'
        )
        fig.update_traces(textposition='outside')
        fig.update_layout(height=450, yaxis={'categoryorder': 'total ascending'})
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        receiver_bank = filtered_data['receiver_bank'].value_counts().head(10).reset_index()
        receiver_bank.columns = ['Receiver Bank', 'Transactions']

        fig = px.bar(
            receiver_bank,
            x='Transactions',
            y='Receiver Bank',
            orientation='h',
            color='Transactions',
            text='Transactions',
            title='🏛️ Top 10 Receiver Banks'
        )
        fig.update_traces(textposition='outside')
        fig.update_layout(height=450, yaxis={'categoryorder': 'total ascending'})
        st.plotly_chart(fig, use_container_width=True)

    st.divider()

    bank_matrix = (
        filtered_data
        .groupby(['sender_bank', 'receiver_bank'])
        .size()
        .reset_index(name='Transactions')
    )
    fig = px.density_heatmap(
        bank_matrix,
        x='sender_bank',
        y='receiver_bank',
        z='Transactions',
        text_auto=True,
        title='🔥 Sender Bank vs Receiver Bank Transaction Heatmap'
    )
    fig.update_layout(xaxis_title='Sender Bank', yaxis_title='Receiver Bank', height=550)
    st.plotly_chart(fig, use_container_width=True)
    st.divider()

    st.subheader("📌 Key Insights")
    st.caption("Quick summary of bank-wise transaction activity and payment network performance.")

    highest_avg_bank = filtered_data.groupby('sender_bank')['amount (INR)'].mean().idxmax()

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("🏦 Most Active Sender", filtered_data['sender_bank'].mode()[0])
    with col2:
        st.metric("🏛️ Most Active Receiver", filtered_data['receiver_bank'].mode()[0])
    with col3:
        st.metric("💰 Highest Avg Amount", highest_avg_bank)

    st.subheader("🏦 Bank Analytics")
    st.caption("Analyze transaction activity across sender and receiver banks to uncover payment patterns and banking insights.")

    sender_banks = filtered_data['sender_bank'].nunique()
    receiver_banks = filtered_data['receiver_bank'].nunique()
    top_sender_bank = filtered_data['sender_bank'].mode()[0]

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("🏦 Sender Banks", sender_banks)
    with col2:
        st.metric("🏛️ Receiver Banks", receiver_banks)
    with col3:
        st.metric("🥇 Top Sender Bank", top_sender_bank)

    st.divider()


# ========================================================================
# TAB 5 — Merchant Analytics
# ========================================================================
with tab5:
    merchant_count = filtered_data['merchant_category'].value_counts().reset_index()
    merchant_count.columns = ['Merchant Category', 'Transaction Count']

    fig = px.bar(
        merchant_count,
        x='Transaction Count',
        y='Merchant Category',
        orientation='h',
        color='Transaction Count',
        text='Transaction Count',
        title='🛍️ Top Merchant Categories by Transaction Volume'
    )
    fig.update_traces(textposition='outside')
    fig.update_layout(
        height=500,
        yaxis={'categoryorder': 'total ascending'},
        xaxis_title='Transaction Count',
        yaxis_title='Merchant Category',
        showlegend=False
    )
    st.plotly_chart(fig, use_container_width=True)

    merchant_day = (
        filtered_data.groupby(["day_of_week", "merchant_category"])
        .size()
        .reset_index(name="Transactions")
    )
    merchant_day["day_of_week"] = pd.Categorical(
        merchant_day["day_of_week"],
        categories=DAYS_ORDER,
        ordered=True
    )
    merchant_day = merchant_day.sort_values("day_of_week")

    fig = px.line(
        merchant_day,
        x="day_of_week",
        y="Transactions",
        color="merchant_category",
        markers=True,
        title="📈 Merchant Category Activity by Day of Week"
    )
    fig.update_layout(
        xaxis_title="Day of Week",
        yaxis_title="Transaction Count",
        height=550,
        legend_title="Merchant Category"
    )
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("📌 Key Insights")
    st.caption("Quick summary of merchant category performance based on transaction volume and spending patterns.")

    top_category = filtered_data["merchant_category"].value_counts().idxmax()
    highest_avg_category = filtered_data.groupby("merchant_category")["amount (INR)"].mean().idxmax()
    busiest_day_merchant = filtered_data["day_of_week"].value_counts().idxmax()

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("🛍️ Most Active Category", top_category)
    with col2:
        st.metric("💰 Highest Avg Amount", highest_avg_category)
    with col3:
        st.metric("📅 Busiest Day", busiest_day_merchant)


# ========================================================================
# TAB 6 — Location Analytics
# ========================================================================
with tab6:
    if not os.path.exists(GEOJSON_PATH):
        st.error(f"❌ Could not find `{GEOJSON_PATH}`. Map visualizations are unavailable without it.")
    else:
        try:
            india_geojson = load_geojson(GEOJSON_PATH)
        except Exception as e:
            india_geojson = None
            st.error(f"❌ Failed to load GeoJSON: {e}")

        if india_geojson is not None:
            state_df = (
                filtered_data["sender_state"]
                .dropna()
                .astype(str)
                .str.strip()
                .str.lower()
                .value_counts()
                .reset_index()
            )
            state_df.columns = ["State", "Transactions"]
            state_df["State"] = state_df["State"].str.replace(r"\s+", " ", regex=True)

            fig = px.choropleth(
                state_df,
                geojson=india_geojson,
                locations="State",
                featureidkey="properties.state_name",
                color="Transactions",
                color_continuous_scale="Viridis",
                title="📍 State-wise UPI Transactions Across India",
            )
            fig.update_geos(
                projection_type="mercator",
                showland=True,
                landcolor="rgb(245,245,245)",
                showcountries=True,
                countrycolor="black",
                showcoastlines=True,
                coastlinecolor="black",
                fitbounds=False,
                center={"lat": 22.5, "lon": 79},
                lataxis_range=[6, 38],
                lonaxis_range=[67, 98]
            )
            fig.update_layout(
                height=650,
                margin=dict(l=0, r=0, t=60, b=0),
                title_x=0.3,
                coloraxis_colorbar_title="Transactions"
            )
            st.plotly_chart(fig, use_container_width=True)

    # NOTE: this section previously referenced `col2` before the columns
    # existed, which crashed the whole tab. The columns are now created
    # right here, before first use.
    col1, col2 = st.columns(2)

    with col1:
        top_states_avg = (
            filtered_data.groupby("sender_state")["amount (INR)"]
            .mean()
            .sort_values(ascending=False)
            .head(10)
            .reset_index()
        )
        fig = px.bar(
            top_states_avg,
            x="sender_state",
            y="amount (INR)",
            title="💰 Top 10 States by Average Transaction Amount",
            color="amount (INR)",
            color_continuous_scale="Blues"
        )
        fig.update_layout(height=450, xaxis_title="State", yaxis_title="Average Amount (₹)")
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        state_avg = (
            filtered_data.groupby("sender_state")["amount (INR)"]
            .mean()
            .sort_values(ascending=False)
            .head(10)
            .reset_index()
        )
        fig = px.line(
            state_avg,
            x="sender_state",
            y="amount (INR)",
            markers=True,
            title="💰 Average Transaction Amount by State"
        )
        fig.update_layout(height=450, xaxis_title="State", yaxis_title="Average Amount (₹)")
        st.plotly_chart(fig, use_container_width=True)

    st.divider()
    col1, col2 = st.columns(2)

    state_day = (
        filtered_data.groupby(["day_of_week", "sender_state"])
        .size()
        .reset_index(name="Transactions")
    )

    top_states = filtered_data["sender_state"].value_counts().head(5).index
    state_day = state_day[state_day["sender_state"].isin(top_states)]

    state_day["day_of_week"] = pd.Categorical(
        state_day["day_of_week"],
        categories=DAYS_ORDER,
        ordered=True
    )
    state_day = state_day.sort_values("day_of_week")

    with col1:
        fig = px.line(
            state_day,
            x="day_of_week",
            y="Transactions",
            color="sender_state",
            markers=True,
            title="📈 Weekly Activity of Top States"
        )
        fig.update_layout(height=450)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        state_stats = (
            filtered_data.groupby("sender_state")
            .agg(
                Transactions=("transaction id", "count"),
                Avg_Amount=("amount (INR)", "mean")
            )
            .reset_index()
        )
        fig = px.scatter(
            state_stats,
            x="Transactions",
            y="Avg_Amount",
            size="Transactions",
            color="sender_state",
            hover_name="sender_state",
            title="🫧 State Performance Analysis"
        )
        fig.update_layout(height=450)
        st.plotly_chart(fig, use_container_width=True)

    st.divider()
    st.subheader("📌 Key Insights")
    st.caption("Summary of regional transaction activity and spending patterns.")

    highest_volume_state = filtered_data["sender_state"].value_counts().idxmax()
    highest_avg_state = filtered_data.groupby("sender_state")["amount (INR)"].mean().idxmax()
    busiest_day_location = filtered_data["day_of_week"].value_counts().idxmax()

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("🌍 Highest Volume State", highest_volume_state)
    with col2:
        st.metric("💰 Highest Avg Amount", highest_avg_state)
    with col3:
        st.metric("📅 Busiest Day", busiest_day_location)


# ========================================================================
# TAB 7 — Cleaned Dataset
# ========================================================================
with tab7:
    csv_bytes = filtered_data.to_csv(index=False).encode("utf-8")

    st.download_button(
        label="📥 Download Filtered Dataset",
        data=csv_bytes,
        file_name="filtered_upi_transactions.csv",
        mime="text/csv"
    )

    st.dataframe(filtered_data, use_container_width=True, height=600)
    st.divider()

    st.subheader("🗂️ Cleaned Dataset")
    st.caption("Browse the cleaned and preprocessed UPI transaction dataset used for analysis and visualization.")

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("📄 Total Records", f"{filtered_data.shape[0]:,}")
    with col2:
        st.metric("📋 Total Columns", filtered_data.shape[1])
    with col3:
        st.metric("❌ Missing Values", int(filtered_data.isnull().sum().sum()))
    with col4:
        st.metric("🔄 Duplicate Records", int(filtered_data.duplicated().sum()))
