import streamlit as st
import pandas as pd
from google import genai
from io import BytesIO

st.set_page_config(
    page_title="Smart Sales Dashboard",
    layout="wide"
)

st.title("Smart Sales Dashboard")
st.write("Upload your Excel or CSV sales file.")

uploaded_file = st.file_uploader(
    "Choose a file",
    type=["csv", "xlsx"]
)

if uploaded_file is not None:
    try:
        if uploaded_file.name.lower().endswith(".csv"):
            df = pd.read_csv(uploaded_file)
        else:
            df = pd.read_excel(uploaded_file)

        required = ["Product", "Quantity", "UnitPrice"]
        missing = [c for c in required if c not in df.columns]

        if missing:
            st.error(f"Missing columns: {missing}")
            st.stop()

        data = df.copy()

        for col in ["Quantity", "UnitPrice"]:
            data[col] = pd.to_numeric(
                data[col], errors="coerce"
            )

        invalid = (
            data[["Quantity", "UnitPrice"]]
            .isna().any(axis=1)
            | (data["Quantity"] < 0)
            | (data["UnitPrice"] < 0)
            | data["Product"].isna()
            | data["Product"].astype(str).str.strip().eq("")
        )

        if invalid.any():
            st.error(f"Invalid rows: {invalid.sum()}")
            st.stop()

        data["Revenue"] = (
            data["Quantity"] * data["UnitPrice"]
        )

        report = (
            data.groupby("Product", as_index=False)["Revenue"]
            .sum()
            .sort_values("Revenue", ascending=False)
        )

        col1, col2 = st.columns(2)

        col1.metric(
            "Total Revenue",
            f"{report['Revenue'].sum():,.2f}"
        )
        col2.metric(
            "Products",
            len(report)
        )

        st.subheader("Revenue by Product")
        st.bar_chart(
            report.set_index("Product")["Revenue"]
        )

        st.subheader("Sales Report")
        st.dataframe(report, use_container_width=True)

        output = BytesIO()
        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            report.to_excel(
                writer,
                index=False,
                sheet_name="Sales Report"
            )

        st.download_button(
            "Download Excel Report",
            data=output.getvalue(),
            file_name="sales_report.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

    except Exception as e:
        st.error(f"Could not process file: {e}")
