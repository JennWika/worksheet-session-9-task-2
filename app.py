import streamlit as st
import pandas as pd
import json
from google import genai
from google.genai import types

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

# Preserve complete dataset for AI assistant
full_data = df.copy()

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
st.caption("Ask questions about revenue, categories and regions.")

# Connect to Google Gemini
client = genai.Client(
    api_key=st.secrets["GEMINI_API_KEY"]
)

# Create chat history
if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": "Hello! How can I help you analyse your sales today?"
        }
    ]

# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Chat input
question = st.chat_input("Ask a question about your sales...")

if question:

    # Display user question
    st.session_state.messages.append({
        "role": "user",
        "content": question
    })

    with st.chat_message("user"):
        st.write(question)

    with st.chat_message("assistant"):
        with st.spinner("Analysing sales data..."):

            try:

                # Give Gemini information about the dataset
                prompt = f"""
                You are the sales assistant of Chiemgau Studio,
                a regional clothing brand.

                Yesterday's date: {yesterday.date()}.
                Simulated current date:
                {(yesterday + pd.Timedelta(days=1)).date()}.

                Available product categories:
                {full_data["category"].unique().tolist()}

                Available regions:
                {full_data["region"].unique().tolist()}

                Interpret the following question:
                {question}

                Return a JSON object with these fields:

                start_date: YYYY-MM-DD
                end_date: YYYY-MM-DD
                category: exact category name or All
                region: exact region name or All
                group_by: category, region, date or none

                If no time period is specified, use the
                last 30 days ending on yesterday.

                Last week means the previous completed
                Monday-to-Sunday calendar week.

                For unsupported questions, return an
                object with an error field instead.
                """

                # Send question to Gemini
                response = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json"
                    )
                )

                # Read Gemini's response
                query = json.loads(response.text)

                if "error" in query:
                    answer = query["error"]

                else:
                    # Filter the requested time period
                    start_date = pd.Timestamp(query["start_date"])
                    end_date = pd.Timestamp(query["end_date"])

                    if start_date > end_date:
                        raise ValueError("Invalid date range")

                    result = full_data[
                        (full_data["date"] >= start_date) &
                        (full_data["date"] <= end_date)
                    ]

                    # Filter product category
                    if query["category"] != "All":
                        result = result[
                            result["category"] == query["category"]
                        ]

                    # Filter region
                    if query["region"] != "All":
                        result = result[
                            result["region"] == query["region"]
                        ]

                    # Calculate actual revenue
                    revenue = result["revenue"].sum()

                    # Create answer
                    answer = (
                        f"### Sales Analysis\n\n"
                        f"**Period:** {start_date:%d.%m.%Y} – "
                        f"{end_date:%d.%m.%Y}\n\n"
                        f"**Category:** {query['category']}\n\n"
                        f"**Region:** {query['region']}\n\n"
                        f"**Total Revenue: €{revenue:,.2f}**\n\n"
                    )

                    # Revenue breakdown
                    group = query["group_by"]

                    if group in ["category", "region", "date"]:

                        breakdown = result.groupby(
                            group
                        )["revenue"].sum()

                        answer += "### Revenue Breakdown\n\n"

                        for name, value in breakdown.items():

                            if group == "date":
                                name = name.strftime("%d.%m.%Y")

                            answer += f"- {name}: €{value:,.2f}\n"

                    if result.empty:
                        answer += "\nNo matching sales records found."

                    # Check available date range
                    if (
                        start_date < full_data["date"].min()
                        or end_date > full_data["date"].max()
                    ):
                        answer += (
                            "\n\nNote: The dataset does not cover "
                            "the entire requested period."
                        )

            except Exception as e:
                error_code = getattr(e, "code", "Unknown")

                answer = (
                    f"Unable to complete the request. "
                    f"Error code: {error_code}. "
                    "Please check the API configuration "
                    "or try another question."
                )

            st.markdown(answer)

    # Save assistant response
    st.session_state.messages.append({
        "role": "assistant",
        "content": answer
    })
