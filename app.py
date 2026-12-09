import streamlit as st
import pandas as pd
from google import genai

# Page configuration
st.set_page_config(
    page_title="Chiemgau Studio",
    layout="wide"
)

# Brand header
st.title("CHIEMGAU STUDIO.")
st.caption("Regional Clothing | Sales Analytics")
st.divider()

# Import dataset
df = pd.read_csv("sales_data.csv")

# Prepare the dates
df["date"] = pd.to_datetime(df["date"])
yesterday = df["date"].max()

# Region filter
regions = ["All regions"] + sorted(df["region"].unique().tolist())

selected_region = st.selectbox("Select region", regions)

if selected_region != "All regions":
    df = df[df["region"] == selected_region]

# Filter yesterday's sales
yesterday_data = df[df["date"] == yesterday]

# Calculate KPIs
total_revenue = yesterday_data["revenue"].sum()
number_of_orders = yesterday_data["order_id"].nunique()

if number_of_orders > 0:
    average_order_value = total_revenue / number_of_orders
else:
    average_order_value = 0

# Display KPIs
st.header("Yesterday's Performance")
st.caption(yesterday.strftime("%d.%m.%Y"))

col1, col2, col3 = st.columns(3)

with col1:
    with st.container(border=True):
        st.metric("Total Revenue", f"€{total_revenue:,.2f}")

with col2:
    with st.container(border=True):
        st.metric("Number of Orders", number_of_orders)

with col3:
    with st.container(border=True):
        st.metric("Average Order Value", f"€{average_order_value:,.2f}")

st.divider()

# Calculate daily revenue
daily_revenue = df.groupby("date")["revenue"].sum()

# Ensure all 30 days are included
all_dates = pd.date_range(end=yesterday, periods=30)
daily_revenue = daily_revenue.reindex(all_dates, fill_value=0)
daily_revenue.index.name = "Date"
daily_revenue.name = "Revenue (€)"

# Display line chart
st.subheader("Daily Revenue")
st.caption("Revenue over the last 30 days")

st.line_chart(
    daily_revenue,
    color="#849477"
)

st.divider()

# Calculate revenue by product category
category_revenue = yesterday_data.groupby("category")["revenue"].sum()
category_revenue.index.name = "Category"
category_revenue.name = "Revenue (€)"

# Display bar chart
st.subheader("Revenue by Product Category")
st.caption("Yesterday's sales by clothing category")

st.bar_chart(
    category_revenue,
    color="#849477",
    horizontal=True
)

st.divider()

# Detailed sales table
with st.expander("View Detailed Sales Data"):

    st.dataframe(
        df,
        hide_index=True,
        column_config={
            "order_id": "Order ID",
            "date": st.column_config.DateColumn(
                "Order Date", format="DD.MM.YYYY"
            ),
            "region": "Region",
            "category": "Category",
            "product": "Product Name",
            "quantity": "Quantity",
            "unit_price": st.column_config.NumberColumn(
                "Unit Price", format="€%.2f"
            ),
            "revenue": st.column_config.NumberColumn(
                "Revenue", format="€%.2f"
            )
        }
    )

# Footer
st.divider()
st.caption("CHIEMGAU STUDIO. | Internal Sales Dashboard")
st.caption("Source: AI-generated dummy sales data")

# AI Sales Assistant
st.divider()
st.header("AI Sales Assistant")

# Connect to Google Gemini
client = genai.Client(
    api_key=st.secrets["GEMINI_API_KEY"]
)

# Chat input
question = st.chat_input("Ask the AI assistant...")

if question:
    with st.chat_message("user"):
        st.write(question)

    with st.chat_message("assistant"):
        response = client.models.generate_content(
            model="gemini-2.5-flash-lite",
            contents=question
        )
