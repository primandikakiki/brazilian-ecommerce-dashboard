from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import streamlit as st
from babel.numbers import format_currency

st.set_page_config(page_title="Brazilian E-Commerce Dashboard", layout="wide")
sns.set(style="dark")

# ==========================================
# Helper functions untuk menyiapkan DataFrame
# ==========================================
def create_daily_orders_df(df):
    daily_orders_df = df.resample(rule="D", on="order_purchase_timestamp").agg({
        "order_id": "nunique",
        "price": "sum"
    })
    daily_orders_df = daily_orders_df.reset_index()
    daily_orders_df.rename(columns={
        "order_id": "order_count",
        "price": "revenue"
    }, inplace=True)
    return daily_orders_df


def create_category_perf_df(df):
    category_perf_df = df.groupby("product_category_name_english").agg(
        total_revenue=("price", "sum"),
        total_orders=("order_id", "nunique")
    ).reset_index()
    return category_perf_df


def create_state_review_df(df):
    top_5_states = df.groupby("customer_state")["order_id"].nunique().nlargest(5).index.tolist()
    filtered_df = df[df["customer_state"].isin(top_5_states)]

    state_review_comp = filtered_df.groupby(
        ["customer_state", "delivery_status"]
    )["review_score"].mean().reset_index()

    review_pivot = state_review_comp.pivot(
        index="customer_state",
        columns="delivery_status",
        values="review_score"
    ).reset_index()

    for col in ["On Time", "Late"]:
        if col not in review_pivot.columns:
            review_pivot[col] = 0.0

    review_pivot["score_diff"] = review_pivot["On Time"] - review_pivot["Late"]
    review_pivot = review_pivot.sort_values(by="score_diff", ascending=False)
    return top_5_states, state_review_comp, review_pivot


def create_bystate_df(df):
    bystate_df = df.groupby(by="customer_state").customer_unique_id.nunique().reset_index()
    bystate_df.rename(columns={
        "customer_unique_id": "customer_count"
    }, inplace=True)
    return bystate_df


def create_rfm_df(df):
    rfm_df = df.groupby(by="customer_unique_id", as_index=False).agg({
        "order_purchase_timestamp": "max",
        "order_id": "nunique",
        "price": "sum"
    })
    rfm_df.columns = ["customer_unique_id", "max_order_timestamp", "frequency", "monetary"]

    rfm_df["max_order_timestamp"] = rfm_df["max_order_timestamp"].dt.date
    recent_date = (df["order_purchase_timestamp"].max() + pd.Timedelta(days=1)).date()
    rfm_df["recency"] = rfm_df["max_order_timestamp"].apply(lambda x: (recent_date - x).days)
    rfm_df.drop("max_order_timestamp", axis=1, inplace=True)
    return rfm_df


# ==========================================
# Load cleaned data (relatif terhadap dashboard.py)
# ==========================================
DATA_PATH = Path(__file__).parent / "main_data.csv"
all_df = pd.read_csv(DATA_PATH)

datetime_columns = [
    "order_purchase_timestamp",
    "order_delivered_customer_date",
    "order_estimated_delivery_date",
]
for column in datetime_columns:
    if column in all_df.columns:
        all_df[column] = pd.to_datetime(all_df[column])

all_df.sort_values(by="order_purchase_timestamp", inplace=True)
all_df.reset_index(drop=True, inplace=True)

# ==========================================
# Sidebar Filter
# ==========================================
min_date = all_df["order_purchase_timestamp"].min().date()
max_date = all_df["order_purchase_timestamp"].max().date()

with st.sidebar:
    st.title("Brazilian E-Commerce")

    date_range = st.date_input(
        label="Rentang Waktu",
        min_value=min_date,
        max_value=max_date,
        value=[min_date, max_date]
    )

    all_states = sorted(all_df["customer_state"].dropna().unique().tolist())
    selected_states = st.multiselect(
        label="Filter Wilayah (State)",
        options=all_states,
        default=[]
    )

# Menangani kondisi saat user baru memilih 1 tanggal di date_input
if len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date, end_date = min_date, max_date

main_df = all_df[
    (all_df["order_purchase_timestamp"].dt.date >= start_date) &
    (all_df["order_purchase_timestamp"].dt.date <= end_date)
]

if selected_states:
    main_df = main_df[main_df["customer_state"].isin(selected_states)]

if main_df.empty:
    st.warning("Tidak ada data transaksi pada rentang waktu atau wilayah yang dipilih.")
    st.stop()

# Menyiapkan seluruh DataFrame dari data terfilter
daily_orders_df = create_daily_orders_df(main_df)
category_perf_df = create_category_perf_df(main_df)
top_5_states, state_review_comp, review_pivot = create_state_review_df(main_df)
bystate_df = create_bystate_df(main_df)
rfm_df = create_rfm_df(main_df)

# ==========================================
# Header & Daily Orders
# ==========================================
st.header("Brazilian E-Commerce Dashboard :sparkles:")
st.subheader("Daily Orders")

col1, col2, col3 = st.columns(3)

with col1:
    total_orders = main_df["order_id"].nunique()
    st.metric("Total Orders", value=f"{total_orders:,}")

with col2:
    total_revenue = format_currency(daily_orders_df.revenue.sum(), "BRL", locale="pt_BR")
    st.metric("Total Revenue", value=total_revenue)

with col3:
    avg_review = main_df["review_score"].mean()
    st.metric("Average Review Score", value=f"{avg_review:.2f} / 5.00")

fig, ax = plt.subplots(figsize=(16, 6))
ax.plot(
    daily_orders_df["order_purchase_timestamp"],
    daily_orders_df["order_count"],
    linewidth=2,
    color="#90CAF9"
)
ax.set_ylabel("Number of Orders", fontsize=15)
ax.tick_params(axis="y", labelsize=15)
ax.tick_params(axis="x", labelsize=12)
st.pyplot(fig)
plt.close(fig)

# ==========================================
# Pertanyaan 1: Best & Worst Performing Product Category
# ==========================================
st.subheader("Best & Worst Performing Product Category")

tab1, tab2 = st.tabs(["By Total Revenue", "By Number of Orders"])
colors = ["#90CAF9", "#D3D3D3", "#D3D3D3", "#D3D3D3", "#D3D3D3"]

with tab1:
    best_rev = category_perf_df.sort_values(by="total_revenue", ascending=False).head(5)
    worst_rev = category_perf_df.sort_values(by=["total_revenue", "total_orders"], ascending=[True, True]).head(5)

    fig, ax = plt.subplots(nrows=1, ncols=2, figsize=(35, 15))

    sns.barplot(
        x="total_revenue",
        y="product_category_name_english",
        data=best_rev,
        hue="product_category_name_english",
        order=best_rev["product_category_name_english"].tolist(),
        palette=colors[:len(best_rev)],
        dodge=False,
        legend=False,
        ax=ax[0]
    )
    ax[0].set_ylabel(None)
    ax[0].set_xlabel("Total Revenue (BRL)", fontsize=30)
    ax[0].set_title("Highest Revenue Product Category", loc="center", fontsize=45)
    ax[0].tick_params(axis="y", labelsize=32)
    ax[0].tick_params(axis="x", labelsize=28)
    for container in ax[0].containers:
        ax[0].bar_label(container, fmt="%.2f", padding=8, fontsize=25)
    ax[0].set_xlim(0, best_rev["total_revenue"].max() * 1.22)

    sns.barplot(
        x="total_revenue",
        y="product_category_name_english",
        data=worst_rev,
        hue="product_category_name_english",
        order=worst_rev["product_category_name_english"].tolist(),
        palette=colors[:len(worst_rev)],
        dodge=False,
        legend=False,
        ax=ax[1]
    )
    ax[1].set_ylabel(None)
    ax[1].set_xlabel("Total Revenue (BRL)", fontsize=30)
    ax[1].invert_xaxis()
    ax[1].yaxis.set_label_position("right")
    ax[1].yaxis.tick_right()
    ax[1].set_title("Lowest Revenue Product Category", loc="center", fontsize=45)
    ax[1].tick_params(axis="y", labelsize=32)
    ax[1].tick_params(axis="x", labelsize=28)
    for container in ax[1].containers:
        ax[1].bar_label(container, fmt="%.2f", padding=8, fontsize=25)
    ax[1].set_xlim(worst_rev["total_revenue"].max() * 1.28, 0)

    plt.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

with tab2:
    best_ord = category_perf_df.sort_values(by="total_orders", ascending=False).head(5)
    worst_ord = category_perf_df.sort_values(by=["total_orders", "total_revenue"], ascending=[True, True]).head(5)

    fig, ax = plt.subplots(nrows=1, ncols=2, figsize=(35, 15))

    sns.barplot(
        x="total_orders",
        y="product_category_name_english",
        data=best_ord,
        hue="product_category_name_english",
        order=best_ord["product_category_name_english"].tolist(),
        palette=colors[:len(best_ord)],
        dodge=False,
        legend=False,
        ax=ax[0]
    )
    ax[0].set_ylabel(None)
    ax[0].set_xlabel("Number of Orders", fontsize=30)
    ax[0].set_title("Highest Orders Product Category", loc="center", fontsize=45)
    ax[0].tick_params(axis="y", labelsize=32)
    ax[0].tick_params(axis="x", labelsize=28)
    for container in ax[0].containers:
        ax[0].bar_label(container, fmt="%.0f", padding=8, fontsize=25)
    ax[0].set_xlim(0, best_ord["total_orders"].max() * 1.18)

    sns.barplot(
        x="total_orders",
        y="product_category_name_english",
        data=worst_ord,
        hue="product_category_name_english",
        order=worst_ord["product_category_name_english"].tolist(),
        palette=colors[:len(worst_ord)],
        dodge=False,
        legend=False,
        ax=ax[1]
    )
    ax[1].set_ylabel(None)
    ax[1].set_xlabel("Number of Orders", fontsize=30)
    ax[1].invert_xaxis()
    ax[1].yaxis.set_label_position("right")
    ax[1].yaxis.tick_right()
    ax[1].set_title("Lowest Orders Product Category", loc="center", fontsize=45)
    ax[1].tick_params(axis="y", labelsize=32)
    ax[1].tick_params(axis="x", labelsize=28)
    for container in ax[1].containers:
        ax[1].bar_label(container, fmt="%.0f", padding=8, fontsize=25)
    ax[1].set_xlim(worst_ord["total_orders"].max() * 1.28, 0)

    plt.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

# ==========================================
# Pertanyaan 2: Delivery Timeliness Impact & Customer States
# ==========================================
st.subheader("Delivery Performance & Customer States")

col1, col2 = st.columns(2)

with col1:
    fig, ax = plt.subplots(figsize=(20, 11))
    sns.barplot(
        data=state_review_comp,
        x="customer_state",
        y="review_score",
        hue="delivery_status",
        order=top_5_states,
        hue_order=["On Time", "Late"],
        palette=["#90CAF9", "#E57373"],
        ax=ax
    )
    ax.set_title("Avg Review Score: On Time vs Late (Top 5 States)", loc="center", fontsize=34)
    ax.set_ylabel("Average Review Score", fontsize=26)
    ax.set_xlabel(None)
    ax.set_ylim(0, 5.4)
    ax.tick_params(axis="x", labelsize=28)
    ax.tick_params(axis="y", labelsize=25)
    ax.legend(title="Delivery Status", fontsize=22, title_fontsize=24)
    for container in ax.containers:
        ax.bar_label(container, fmt="%.2f", padding=5, fontsize=22)
    plt.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

with col2:
    fig, ax = plt.subplots(figsize=(20, 11))
    diff_colors = ["#E57373"] + ["#D3D3D3"] * max(0, len(review_pivot) - 1)
    sns.barplot(
        data=review_pivot,
        x="score_diff",
        y="customer_state",
        hue="customer_state",
        order=review_pivot["customer_state"].tolist(),
        palette=diff_colors,
        dodge=False,
        legend=False,
        ax=ax
    )
    ax.set_title("Review Score Drop (On Time minus Late)", loc="center", fontsize=34)
    ax.set_ylabel(None)
    ax.set_xlabel("Score Difference (Points)", fontsize=26)
    ax.tick_params(axis="x", labelsize=25)
    ax.tick_params(axis="y", labelsize=28)
    if review_pivot["score_diff"].max() > 0:
        ax.set_xlim(0, review_pivot["score_diff"].max() * 1.25)
    for container in ax.containers:
        ax.bar_label(container, fmt="-%.2f pts", padding=6, fontsize=22)
    plt.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

# Distribusi pelanggan di 10 wilayah teratas (mengadaptasi grafik States di template)
top_10_states = bystate_df.sort_values(by="customer_count", ascending=False).head(10)
fig, ax = plt.subplots(figsize=(20, 9))
state_colors = ["#90CAF9"] + ["#D3D3D3"] * max(0, len(top_10_states) - 1)
sns.barplot(
    x="customer_count",
    y="customer_state",
    data=top_10_states,
    hue="customer_state",
    order=top_10_states["customer_state"].tolist(),
    palette=state_colors,
    dodge=False,
    legend=False,
    ax=ax
)
ax.set_title("Number of Customers by States (Top 10)", loc="center", fontsize=30)
ax.set_ylabel(None)
ax.set_xlabel("Number of Unique Customers", fontsize=20)
ax.tick_params(axis="y", labelsize=20)
ax.tick_params(axis="x", labelsize=16)
for container in ax.containers:
    ax.bar_label(container, fmt="%.0f", padding=5, fontsize=16)
ax.set_xlim(0, top_10_states["customer_count"].max() * 1.12)
plt.tight_layout()
st.pyplot(fig)
plt.close(fig)

# ==========================================
# Pertanyaan 3: Best Customer Based on RFM Parameters
# ==========================================
st.subheader("Best Customer Based on RFM Parameters")

col1, col2, col3 = st.columns(3)

with col1:
    avg_recency = round(rfm_df.recency.mean(), 1)
    st.metric("Average Recency (days)", value=avg_recency)

with col2:
    avg_frequency = round(rfm_df.frequency.mean(), 2)
    st.metric("Average Frequency", value=avg_frequency)

with col3:
    avg_monetary = format_currency(rfm_df.monetary.mean(), "BRL", locale="pt_BR")
    st.metric("Average Monetary", value=avg_monetary)

top_recency = rfm_df.sort_values(by="recency", ascending=True).head(5).copy()
top_recency["short_id"] = top_recency["customer_unique_id"].str[:8] + "..."

top_frequency = rfm_df.sort_values(by="frequency", ascending=False).head(5).copy()
top_frequency["short_id"] = top_frequency["customer_unique_id"].str[:8] + "..."

top_monetary = rfm_df.sort_values(by="monetary", ascending=False).head(5).copy()
top_monetary["short_id"] = top_monetary["customer_unique_id"].str[:8] + "..."

fig, ax = plt.subplots(nrows=1, ncols=3, figsize=(35, 14))
rfm_colors = ["#90CAF9"] * 5

sns.barplot(
    y="recency",
    x="short_id",
    data=top_recency,
    hue="short_id",
    order=top_recency["short_id"].tolist(),
    palette=rfm_colors[:len(top_recency)],
    dodge=False,
    legend=False,
    ax=ax[0]
)
ax[0].set_ylabel(None)
ax[0].set_xlabel("customer_unique_id", fontsize=28)
ax[0].set_title("By Recency (days)", loc="center", fontsize=45)
ax[0].tick_params(axis="y", labelsize=28)
ax[0].tick_params(axis="x", labelsize=24, rotation=20)
for container in ax[0].containers:
    ax[0].bar_label(container, fmt="%.0f", padding=5, fontsize=24)

sns.barplot(
    y="frequency",
    x="short_id",
    data=top_frequency,
    hue="short_id",
    order=top_frequency["short_id"].tolist(),
    palette=rfm_colors[:len(top_frequency)],
    dodge=False,
    legend=False,
    ax=ax[1]
)
ax[1].set_ylabel(None)
ax[1].set_xlabel("customer_unique_id", fontsize=28)
ax[1].set_title("By Frequency", loc="center", fontsize=45)
ax[1].tick_params(axis="y", labelsize=28)
ax[1].tick_params(axis="x", labelsize=24, rotation=20)
for container in ax[1].containers:
    ax[1].bar_label(container, fmt="%.0f", padding=5, fontsize=24)

sns.barplot(
    y="monetary",
    x="short_id",
    data=top_monetary,
    hue="short_id",
    order=top_monetary["short_id"].tolist(),
    palette=rfm_colors[:len(top_monetary)],
    dodge=False,
    legend=False,
    ax=ax[2]
)
ax[2].set_ylabel(None)
ax[2].set_xlabel("customer_unique_id", fontsize=28)
ax[2].set_title("By Monetary", loc="center", fontsize=45)
ax[2].tick_params(axis="y", labelsize=28)
ax[2].tick_params(axis="x", labelsize=24, rotation=20)
for container in ax[2].containers:
    ax[2].bar_label(container, fmt="%.2f", padding=5, fontsize=24)

plt.tight_layout()
st.pyplot(fig)
plt.close(fig)

st.caption("Copyright © Brazilian E-Commerce Dashboard 2026")