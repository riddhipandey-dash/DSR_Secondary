from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

DATA_PATH = Path(__file__).resolve().parent / "DSR_Merged_CaseQty_Value.xlsx"

DATA_YEAR = "2025-26"
SECONDARY_LABEL = "Secondary Data"
TITLE_SUFFIX = f"{SECONDARY_LABEL} ({DATA_YEAR})"
PERIOD_LABEL = "(Apr,25- 3 Feb,26)"


def page_title(base_title: str) -> str:
    return f"{base_title} - {TITLE_SUFFIX}"


def with_period(text: str) -> str:
    return f"{text} {PERIOD_LABEL}"


ICONS = {
    "dashboard": "📊",
    "snapshot": "⚡",
    "filters": "🧰",
    "page1": "📦",
    "page2": "🗺️",
    "page3": "🏙️",
    "page4": "👥",
    "page5": "🧭",
    "page6": "🧩",
    "value": "💰",
    "cases": "📦",
    "top": "🏆",
    "bottom": "🔻",
    "trend": "📈",
}


@st.cache_data(show_spinner=False)
def load_data() -> tuple[pd.DataFrame, list[str], list[str]]:
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Merged file not found: {DATA_PATH}")

    df = pd.read_excel(DATA_PATH)
    df.columns = df.columns.str.strip()

    for col in ["State", "City", "Emp Name", "Designation"]:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()

    case_cols = [col for col in df.columns if col.endswith("_case_qty")]
    value_cols = [col for col in df.columns if col.endswith("_value")]

    df[case_cols + value_cols] = df[case_cols + value_cols].apply(
        pd.to_numeric, errors="coerce"
    )
    df[case_cols + value_cols] = df[case_cols + value_cols].fillna(0)

    df["Total_Case_Qty"] = df[case_cols].sum(axis=1)
    df["Total_Value"] = df[value_cols].sum(axis=1)

    return df, case_cols, value_cols


def product_summary(df: pd.DataFrame, case_cols: list[str], value_cols: list[str]) -> pd.DataFrame:
    products = sorted(
        {
            col.replace("_case_qty", "").replace("_value", "")
            for col in case_cols + value_cols
        }
    )
    products = [product for product in products if product.upper() != "BAKERY"]
    rows = []
    for product in products:
        case_col = f"{product}_case_qty"
        value_col = f"{product}_value"
        rows.append(
            {
                "Product": product,
                "CaseQty": df[case_col].sum() if case_col in df.columns else 0,
                "Value": df[value_col].sum() if value_col in df.columns else 0,
            }
        )
    return pd.DataFrame(rows)


def bar_chart(
    df: pd.DataFrame,
    x: str,
    y: str,
    title: str,
    color_sequence: list[str] | None = None,
) -> px.bar:
    title = with_period(title)
    y_label = y
    y_lower = y.lower()
    if "value" in y_lower:
        y_label = "Sales (₹)"
    elif "case" in y_lower or "caseqty" in y_lower:
        y_label = "Quantity (Cases)"

    fig = px.bar(
        df,
        x=x,
        y=y,
        title=title,
        text=y,
        color=x,
        color_discrete_sequence=color_sequence,
    )
    fig.update_layout(
        xaxis_title=x,
        yaxis_title=y_label,
        margin=dict(l=20, r=20, t=50, b=20),
        showlegend=False,
    )
    fig.update_xaxes(tickangle=-35)
    fig.update_traces(texttemplate="%{text:.2s}")
    return fig


def show_page_1(df: pd.DataFrame, case_cols: list[str], value_cols: list[str]) -> None:
    st.header(
        with_period(
            f"{ICONS['page1']} {page_title('Page 1 - Overall Product Performance')}"
        )
    )
    prod_df = product_summary(df, case_cols, value_cols)


    # Removed metric cards under the heading as requested

    case_sorted = prod_df.sort_values("CaseQty", ascending=False)
    value_sorted = prod_df.sort_values("Value", ascending=False)

    st.subheader(
        with_period(f"{ICONS['cases']} Total Case Quantity by Product Category")
    )
    st.plotly_chart(
        bar_chart(
            case_sorted,
            "Product",
            "CaseQty",
            "Total Case Quantity by Product",
            color_sequence=px.colors.qualitative.Set3,
        ),
        use_container_width=True,
    )

    st.subheader(
        with_period(f"{ICONS['value']} Total Sales Value (₹) by Product Category")
    )
    st.plotly_chart(
        bar_chart(
            value_sorted,
            "Product",
            "Value",
            "Total Sales Value by Product",
            color_sequence=px.colors.qualitative.Bold,
        ),
        use_container_width=True,
    )

    st.subheader(
        with_period(f"{ICONS['trend']} Value per Case (₹/Case) by Product")
    )
    ratio_df = prod_df.copy()
    ratio_df["ValuePerCase"] = ratio_df.apply(
        lambda row: (row["Value"] / row["CaseQty"]) if row["CaseQty"] else 0,
        axis=1,
    )
    ratio_df = ratio_df.sort_values("ValuePerCase", ascending=False)
    st.plotly_chart(
        bar_chart(
            ratio_df,
            "Product",
            "ValuePerCase",
            "Value per Case by Product",
            color_sequence=px.colors.qualitative.Prism,
        ),
        use_container_width=True,
    )

    top_case = case_sorted.iloc[0] if not case_sorted.empty else None
    top_value = value_sorted.iloc[0] if not value_sorted.empty else None

    if top_case is not None and top_value is not None:
        st.markdown(
            f"""
**Insights**
- Highest volume product: **{top_case['Product']}** with **{top_case['CaseQty']:.2f}** cases.
- Highest revenue product: **{top_value['Product']}** with **{top_value['Value']:.2f}** value.

**Supports**
- Inventory planning
- Production focus
- Margin optimization
"""
        )


def show_page_2(df: pd.DataFrame, value_cols: list[str]) -> None:
    st.header(
        with_period(f"{ICONS['page2']} {page_title('Page 2 - State Performance')}")
    )
    state_df = (
        df.groupby("State", dropna=False)[["Total_Value", "Total_Case_Qty"]]
        .sum()
        .reset_index()
    )

    k1, k2 = st.columns(2)
    k1.metric("Total States", f"{state_df['State'].nunique()}")
    k2.metric("Total Sales Value (₹)", f"{state_df['Total_Value'].sum():,.2f}")

    st.subheader(with_period("👥 Active vs Inactive Employees by State"))
    if "Emp Name" in df.columns and "Designation" in df.columns:
        emp_state = (
            df.groupby(["State", "Emp Name"], dropna=False)["Total_Value"].sum().reset_index()
        )
        emp_state["IsActive"] = emp_state["Total_Value"] > 0
        emp_counts = (
            emp_state.groupby("State")["IsActive"].value_counts().unstack(fill_value=0)
        )
        emp_counts = emp_counts.rename(columns={False: "Inactive", True: "Active"}).reset_index()

        designation_counts = (
            df.groupby(["State", "Designation"], dropna=False)["Emp Name"]
            .nunique()
            .reset_index()
        )
        designation_pivot = designation_counts.pivot(
            index="State",
            columns="Designation",
            values="Emp Name",
        ).fillna(0)
        designation_pivot.columns = [
            f"{col} (Count)" for col in designation_pivot.columns
        ]
        designation_pivot = designation_pivot.reset_index()

        state_summary = emp_counts.merge(designation_pivot, on="State", how="left")
        st.dataframe(state_summary, use_container_width=True)

        overall_designation = (
            df.groupby("Designation", dropna=False)["Emp Name"].nunique().reset_index()
        )
        overall_designation = overall_designation.rename(
            columns={"Emp Name": "Employee_Count"}
        )
        overall_designation = overall_designation.sort_values(
            "Employee_Count", ascending=False
        )

        st.subheader(with_period("🧾 Designation Summary (All States)"))
        st.dataframe(overall_designation, use_container_width=True)
    elif "Emp Name" in df.columns:
        st.info(
            "Designation names are missing, so designation-wise counts cannot be calculated."
        )
    else:
        st.info("Employee names are missing, so active/inactive counts cannot be calculated.")

    st.subheader(with_period(f"{ICONS['value']} State-wise Total Sales Value (₹)"))
    st.plotly_chart(
        bar_chart(
            state_df.sort_values("Total_Value", ascending=False),
            "State",
            "Total_Value",
            "Total Sales Value by State",
            color_sequence=px.colors.qualitative.Safe,
        ),
        use_container_width=True,
    )

    st.subheader(
        with_period(f"{ICONS['cases']} State-wise Total Case Quantity (Cases)")
    )
    st.plotly_chart(
        bar_chart(
            state_df.sort_values("Total_Case_Qty", ascending=False),
            "State",
            "Total_Case_Qty",
            "Total Case Quantity by State",
            color_sequence=px.colors.qualitative.Pastel,
        ),
        use_container_width=True,
    )

    st.subheader(with_period("🧩 Product Distribution by State (Sales ₹)"))
    state_product = df[["State", *value_cols]].copy()
    state_product = state_product.groupby("State", dropna=False).sum().reset_index()
    state_product = state_product.melt(
        id_vars="State",
        var_name="Product",
        value_name="Value",
    )
    state_product["Product"] = state_product["Product"].str.replace("_value", "", regex=False)

    fig = px.bar(
        state_product,
        x="State",
        y="Value",
        color="Product",
        title=with_period("Product Value Distribution by State"),
        color_discrete_sequence=px.colors.qualitative.Dark2,
    )
    fig.update_layout(
        xaxis_title="State",
        yaxis_title="Sales (₹)",
        margin=dict(l=20, r=20, t=50, b=20),
        barmode="stack",
        legend_title_text="Product",
    )
    fig.update_xaxes(tickangle=-35)
    st.plotly_chart(fig, use_container_width=True)

    st.subheader(with_period("⚙️ State Productivity (Sales per Employee / 10(months))"))
    if "Emp Name" in df.columns:
        state_emp = df.groupby("State", dropna=False)["Emp Name"].nunique().reset_index()
        state_emp = state_emp.rename(columns={"Emp Name": "Employee_Count"})

        state_value = (
            df.groupby("State", dropna=False)["Total_Value"].sum().reset_index()
        )
        overall = state_value.merge(state_emp, on="State", how="left")
        overall["Employee_Count"] = overall["Employee_Count"].fillna(0)
        overall["Productivity"] = overall.apply(
            lambda row: (row["Total_Value"] / row["Employee_Count"]) / 10
            if row["Employee_Count"]
            else 0,
            axis=1,
        )
        overall = overall.sort_values("Productivity", ascending=False)

        chart = px.bar(
            overall,
            x="State",
            y="Productivity",
            title=with_period(
                "Overall Productivity by State (Sales per Employee / 10(months))"
            ),
            text="Productivity",
            color="Productivity",
            color_continuous_scale="Tealgrn",
        )
        chart.update_layout(
            xaxis_title="State",
            yaxis_title="Sales per Employee / 10",
            margin=dict(l=20, r=20, t=50, b=20),
            coloraxis_showscale=False,
        )
        chart.update_xaxes(tickangle=-35)
        chart.update_traces(texttemplate="%{text:,.0f}", textposition="outside")
        st.plotly_chart(chart, use_container_width=True)

        if not overall.empty:
            top_state = overall.iloc[0]
            bottom_state = overall.iloc[-1]
            avg_prod = overall["Productivity"].mean()

            st.markdown(
                f"""
**Productivity Summary**
- Formula: $\\text{{Productivity}} = \\frac{{\\text{{Total Sales}}}}{{\\text{{Employee Count}}}} \\div 10$
- Highest productivity: **{top_state['State']}** at **{top_state['Productivity']:.2f}** sales/employee/10.
- Lowest productivity: **{bottom_state['State']}** at **{bottom_state['Productivity']:.2f}** sales/employee/10.
- Overall average: **{avg_prod:.2f}** sales/employee/10.
"""
            )
    else:
        st.info("Employee names are missing, so productivity cannot be calculated.")

    st.subheader(with_period("🧠 State Share of Total Sales Value (₹)"))
    pie = px.pie(
        state_df,
        names="State",
        values="Total_Value",
        title=with_period("State Value Contribution Share"),
        color_discrete_sequence=px.colors.qualitative.Set2,
    )
    pie.update_layout(margin=dict(l=20, r=20, t=50, b=20))
    st.plotly_chart(pie, use_container_width=True)

    top_state_value = state_df.sort_values("Total_Value", ascending=False).head(1)
    top_state_case = state_df.sort_values("Total_Case_Qty", ascending=False).head(1)

    if not top_state_value.empty and not top_state_case.empty:
        st.markdown(
            f"""
**Insights**
- Top revenue state: **{top_state_value.iloc[0]['State']}**.
- Top volume state: **{top_state_case.iloc[0]['State']}**.

**Useful for**
- Regional strategy
- Distribution expansion
- Sales target planning
"""
        )


def show_page_3(df: pd.DataFrame, case_cols: list[str], value_cols: list[str]) -> None:
    st.header(
        with_period(
            f"{ICONS['page3']} {page_title('Page 3 - City Performance (Top 10)')}"
        )
    )
    city_df = (
        df.groupby("City", dropna=False)["Total_Value"].sum().reset_index()
    )
    city_df = city_df[city_df["Total_Value"] > 0].sort_values("Total_Value", ascending=False)
    top10 = city_df.head(10)
    bottom10 = city_df.tail(10).sort_values("Total_Value", ascending=True)

    st.subheader(with_period(f"{ICONS['top']} Top 10 Cities by Sales Value (₹)"))
    st.plotly_chart(
        bar_chart(
            top10,
            "City",
            "Total_Value",
            "Top 10 Cities by Sales Value",
            color_sequence=px.colors.qualitative.D3,
        ),
        use_container_width=True,
    )

    st.subheader(
        with_period(f"{ICONS['bottom']} Bottom 10 Cities by Sales Value (₹)")
    )
    st.plotly_chart(
        bar_chart(
            bottom10,
            "City",
            "Total_Value",
            "Bottom 10 Cities by Sales Value",
            color_sequence=px.colors.qualitative.G10,
        ),
        use_container_width=True,
    )

    st.subheader(
        with_period(f"{ICONS['top']} Top 10 Cities by Case Quantity (Cases)")
    )
    city_case_total = (
        df.groupby("City", dropna=False)["Total_Case_Qty"].sum().reset_index()
    )
    city_case_total = city_case_total[city_case_total["Total_Case_Qty"] > 0].sort_values(
        "Total_Case_Qty", ascending=False
    )
    st.plotly_chart(
        bar_chart(
            city_case_total.head(10),
            "City",
            "Total_Case_Qty",
            "Top 10 Cities by Case Quantity",
            color_sequence=px.colors.qualitative.Pastel,
        ),
        use_container_width=True,
    )

    bottom10_case = city_case_total.tail(10).sort_values(
        "Total_Case_Qty", ascending=True
    )
    st.subheader(
        with_period(f"{ICONS['bottom']} Bottom 10 Cities by Case Quantity (Cases)")
    )
    st.plotly_chart(
        bar_chart(
            bottom10_case,
            "City",
            "Total_Case_Qty",
            "Bottom 10 Cities by Case Quantity",
            color_sequence=px.colors.qualitative.G10,
        ),
        use_container_width=True,
    )

    if not top10.empty:
        st.markdown(
            """
**Insights**
- Highlights key urban markets.
- Shows where brand penetration is strongest.

**Helps decide**
- Marketing spend allocation
- Dealer network expansion
- Promotional campaigns
"""
        )

    st.subheader(with_period("🏙️ Product-wise City Performance"))
    products = sorted(
        {
            col.replace("_case_qty", "").replace("_value", "")
            for col in case_cols + value_cols
        }
    )

    if not products:
        st.info("No product columns available for city-wise breakdown.")
        return

    product_tabs = st.tabs(products)
    for product, tab in zip(products, product_tabs):
        case_col = f"{product}_case_qty"
        value_col = f"{product}_value"

        with tab:
            city_case = (
                df.groupby("City", dropna=False)[case_col].sum().reset_index()
            )
            city_case = city_case[city_case[case_col] > 0].sort_values(
                case_col, ascending=False
            )
            city_value = (
                df.groupby("City", dropna=False)[value_col].sum().reset_index()
            )
            city_value = city_value[city_value[value_col] > 0].sort_values(
                value_col, ascending=False
            )

            top_case = city_case.head(10)
            top_value = city_value.head(10)
            bottom_case = city_case.tail(10).sort_values(case_col, ascending=True)
            bottom_value = city_value.tail(10).sort_values(value_col, ascending=True)

            st.markdown(f"**{product} – Case Quantity (Cases, Top 10 Cities)**")
            st.plotly_chart(
                bar_chart(
                    top_case,
                    "City",
                    case_col,
                    f"{product} Case Quantity by City",
                    color_sequence=px.colors.qualitative.Set3,
                ),
                use_container_width=True,
            )

            st.markdown(f"**{product} – Case Quantity (Cases, Bottom 10 Cities)**")
            st.plotly_chart(
                bar_chart(
                    bottom_case,
                    "City",
                    case_col,
                    f"{product} Case Quantity by City (Bottom)",
                    color_sequence=px.colors.qualitative.Pastel,
                ),
                use_container_width=True,
            )

            st.markdown(f"**{product} – Sales Value (₹, Top 10 Cities)**")
            st.plotly_chart(
                bar_chart(
                    top_value,
                    "City",
                    value_col,
                    f"{product} Sales Value by City",
                    color_sequence=px.colors.qualitative.Bold,
                ),
                use_container_width=True,
            )

            st.markdown(f"**{product} – Sales Value (₹, Bottom 10 Cities)**")
            st.plotly_chart(
                bar_chart(
                    bottom_value,
                    "City",
                    value_col,
                    f"{product} Sales Value by City (Bottom)",
                    color_sequence=px.colors.qualitative.G10,
                ),
                use_container_width=True,
            )


def show_page_4(df: pd.DataFrame, case_cols: list[str], value_cols: list[str]) -> None:
    st.header(
        with_period(f"{ICONS['page4']} {page_title('Page 4 - Employee Performance')}")
    )
    des_options = (
        sorted(df["Designation"].dropna().unique()) if "Designation" in df.columns else []
    )
    selected_designations = st.multiselect(
        "Filter by Designation",
        des_options,
        default=des_options,
    )

    emp_df = df.copy()
    if selected_designations:
        emp_df = emp_df[emp_df["Designation"].isin(selected_designations)]

    emp_summary = (
        emp_df.groupby(["Emp Name", "Designation"], dropna=False)["Total_Value"]
        .sum()
        .reset_index()
    ).sort_values("Total_Value", ascending=False)
    top10 = emp_summary.head(10)
    bottom10 = emp_summary[emp_summary["Total_Value"] > 0].tail(10).sort_values(
        "Total_Value", ascending=True
    )

    st.subheader(
        with_period(f"{ICONS['top']} Top 10 Employees by Sales Value (₹)")
    )
    top_chart = px.bar(
        top10,
        x="Emp Name",
        y="Total_Value",
        color="Designation",
        title=with_period("Top 10 Employees by Sales Value"),
        color_discrete_sequence=px.colors.qualitative.Set1,
        text="Total_Value",
    )
    top_chart.update_layout(
        xaxis_title="Employee",
        yaxis_title="Sales (₹)",
        margin=dict(l=20, r=20, t=50, b=20),
        showlegend=True,
    )
    top_chart.update_xaxes(tickangle=-30)
    top_chart.update_traces(texttemplate="%{text:,.0f}")
    st.plotly_chart(top_chart, use_container_width=True)

    st.subheader(
        with_period(f"{ICONS['bottom']} Bottom 10 Employees by Sales Value (₹)")
    )
    bottom_chart = px.bar(
        bottom10,
        x="Emp Name",
        y="Total_Value",
        color="Designation",
        title=with_period("Bottom 10 Employees by Sales Value"),
        color_discrete_sequence=px.colors.qualitative.G10,
        text="Total_Value",
    )
    bottom_chart.update_layout(
        xaxis_title="Employee",
        yaxis_title="Sales (₹)",
        margin=dict(l=20, r=20, t=50, b=20),
        showlegend=True,
    )
    bottom_chart.update_xaxes(tickangle=-30)
    bottom_chart.update_traces(texttemplate="%{text:,.0f}")
    st.plotly_chart(bottom_chart, use_container_width=True)

    st.subheader(with_period("🧾 Employee Product-wise Sales (₹) and Cases"))
    employee_options = sorted(df["Emp Name"].dropna().unique())
    selected_employee = st.selectbox("Select Employee", employee_options)

    emp_data = df[df["Emp Name"] == selected_employee]
    if not emp_data.empty:
        emp_case = product_summary(emp_data, case_cols, value_cols)
        emp_case = emp_case.sort_values("CaseQty", ascending=False)
        emp_value = product_summary(emp_data, case_cols, value_cols)
        emp_value = emp_value.sort_values("Value", ascending=False)
        c1, c2 = st.columns(2)
        c1.plotly_chart(
            bar_chart(
                emp_case,
                "Product",
                "CaseQty",
                f"{selected_employee} – Case Quantity by Product",
                color_sequence=px.colors.qualitative.Set3,
            ),
            use_container_width=True,
        )

        c2.plotly_chart(
            bar_chart(
                emp_value,
                "Product",
                "Value",
                f"{selected_employee} – Sales Value by Product",
                color_sequence=px.colors.qualitative.Bold,
            ),
            use_container_width=True,
        )

    st.subheader(with_period("🧩 Product Distribution by Designation (Sales ₹)"))
    des_product = df[["Designation", *value_cols]].copy()
    des_product = des_product.groupby("Designation", dropna=False).sum().reset_index()
    des_product = des_product.melt(
        id_vars="Designation",
        var_name="Product",
        value_name="Value",
    )
    des_product["Product"] = des_product["Product"].str.replace("_value", "", regex=False)
    fig = px.bar(
        des_product,
        x="Designation",
        y="Value",
        color="Product",
        title="Product Value Distribution by Designation",
        color_discrete_sequence=px.colors.qualitative.Dark2,
    )
    fig.update_layout(
        xaxis_title="Designation",
        yaxis_title="Sales (₹)",
        margin=dict(l=20, r=20, t=50, b=20),
        barmode="stack",
        legend_title_text="Product",
    )
    fig.update_xaxes(tickangle=-35)
    st.plotly_chart(fig, use_container_width=True)

    if not top10.empty:
        st.markdown(
            """
**Insights**
- Identifies star performers.

**Useful for**
- Incentive programs
- Training needs
- Performance benchmarking
"""
        )


def show_page_5(df: pd.DataFrame) -> None:
    st.header(
        with_period(
            f"{ICONS['page5']} {page_title('Page 5 - Designation Performance')}"
        )
    )
    des_df = (
        df.groupby("Designation", dropna=False)["Total_Value"].sum().reset_index()
    ).sort_values("Total_Value", ascending=False)

    if "Emp Name" in df.columns:
        des_count = (
            df.groupby("Designation", dropna=False)["Emp Name"].nunique().reset_index()
        )
        des_count = des_count.rename(columns={"Emp Name": "Employee_Count"})
        des_count = des_count.sort_values("Employee_Count", ascending=False)

        st.subheader(with_period("👤 Designation-wise Employee Count"))
        st.plotly_chart(
            bar_chart(
                des_count,
                "Designation",
                "Employee_Count",
                "Employee Count by Designation",
                color_sequence=px.colors.qualitative.Dark2,
            ),
            use_container_width=True,
        )
    else:
        st.info("Employee names are missing, so designation counts cannot be calculated.")

    st.subheader(
        with_period(f"{ICONS['value']} Designation-wise Sales Value (₹)")
    )
    st.plotly_chart(
        bar_chart(
            des_df,
            "Designation",
            "Total_Value",
            "Sales Value by Designation",
            color_sequence=px.colors.qualitative.Alphabet,
        ),
        use_container_width=True,
    )

    st.subheader(
        with_period(f"{ICONS['cases']} Designation-wise Case Quantity (Cases)")
    )
    des_case = (
        df.groupby("Designation", dropna=False)["Total_Case_Qty"].sum().reset_index()
    ).sort_values("Total_Case_Qty", ascending=False)
    st.plotly_chart(
        bar_chart(
            des_case,
            "Designation",
            "Total_Case_Qty",
            "Case Quantity by Designation",
            color_sequence=px.colors.qualitative.Pastel,
        ),
        use_container_width=True,
    )

    if not des_df.empty:
        st.markdown(
            """
**Insights**
- Shows which job roles drive maximum revenue.

**Helps**
- Optimize hierarchy
- Allocate manpower
- Redesign sales structure if needed
"""
        )


def show_page_6(df: pd.DataFrame, case_cols: list[str], value_cols: list[str]) -> None:
    st.header(
        with_period(
            f"{ICONS['page6']} {page_title('Page 6 - Product Mix / Contribution')}"
        )
    )
    prod_df = product_summary(df, case_cols, value_cols)
    prod_df = prod_df.sort_values("Value", ascending=False)

    fig = px.pie(
        prod_df,
        names="Product",
        values="Value",
        title=with_period("Product Value Contribution Share"),
        color="Product",
        color_discrete_sequence=px.colors.qualitative.Vivid,
    )
    fig.update_layout(margin=dict(l=20, r=20, t=50, b=20))
    st.plotly_chart(fig, use_container_width=True)

    st.subheader(
        with_period(f"{ICONS['top']} Product Value Contribution (₹, Top 5)")
    )
    top5 = prod_df.head(5)
    st.plotly_chart(
        bar_chart(
            top5,
            "Product",
            "Value",
            "Top 5 Products by Value",
            color_sequence=px.colors.qualitative.Dark24,
        ),
        use_container_width=True,
    )

    if not prod_df.empty:
        st.markdown(
            """
**Insights**
- Shows percentage contribution of each product to total revenue.

**Helps in**
- Portfolio management
- Risk diversification
- Identifying over-dependence on a single product
"""
        )


PAGES = {
    page_title("Page 1 - Overall Product Performance"): show_page_1,
    page_title("Page 2 - State Performance"): show_page_2,
    page_title("Page 3 - City Performance (Top 10)"): show_page_3,
    page_title("Page 4 - Employee Performance"): show_page_4,
    page_title("Page 5 - Designation Performance"): show_page_5,
    page_title("Page 6 - Product Mix / Contribution"): show_page_6,
}


def main() -> None:
    st.set_page_config(page_title=f"DSR Dashboard - {TITLE_SUFFIX}", layout="wide")
    st.markdown(
        """
        <style>
        :root {
            --brand-1: #0b3c49;
            --brand-2: #0f766e;
            --accent-1: #f59e0b;
            --accent-2: #ef4444;
            --ink-1: #181818;
            --ink-2: #232323;
            --panel: #f8fafc;
        }
        .stApp {
            background: radial-gradient(circle at 12% 10%, #fff7ed 0%, #fef3c7 38%, #e0f2f1 100%);
            color: #181818 !important;
        }
        .stSidebar {
            background: linear-gradient(180deg, #fef3c7 0%, #fff7ed 45%, #ecfeff 100%);
            color: #181818 !important;
        }
        .stSidebar, .stSidebar * {
            color: #181818 !important;
        }
        .app-hero {
            background: linear-gradient(135deg, #e2f3f2 0%, #fef3c7 55%, #fde68a 100%);
            border: 1px solid #e2e8f0;
            border-radius: 18px;
            padding: 22px 24px;
            margin-bottom: 18px;
            box-shadow: 0 10px 24px rgba(15, 23, 42, 0.08);
            color: #181818 !important;
        }
        .app-hero h1 {
            color: #181818 !important;
            font-size: 2.1rem;
            margin: 0 0 6px 0;
        }
        .app-hero p {
            color: #232323 !important;
            margin: 0;
            font-size: 1rem;
        }
        .badge-row {
            display: flex;
            gap: 10px;
            margin-top: 10px;

            # Removed metric cards from snapshot area as requested
        }
        .filter-icon {
            font-size: 1.1rem;
            margin: 6px 0 4px 2px;
            color: #181818 !important;
        }
        .stPlotlyChart {
            border: 1px solid #e2e8f0;
            border-radius: 14px;
            padding: 6px 8px;
            background: #ffffff;
            color: #181818 !important;
        }
        .stMarkdown, .stDataFrame, .stTable, .stText, .stSubheader, .stHeader, .stCaption, .stInfo, .stMetric {
            color: #181818 !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        f"""
        <div class="app-hero">
            <h1>{ICONS['dashboard']} DSR Sales Dashboard</h1>
            <p>Performance view for {DATA_YEAR} with {SECONDARY_LABEL} coverage.</p>
            <div class="badge-row">
                <span class="badge">{DATA_YEAR}</span>
                <span class="badge secondary">{SECONDARY_LABEL}</span>
                <span class="badge">{ICONS['trend']} Interactive Insights</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    try:
        df, case_cols, value_cols = load_data()
    except FileNotFoundError as exc:
        st.error(str(exc))
        return

    st.sidebar.divider()
    page = st.sidebar.radio("Select page", list(PAGES.keys()))
    # Removed duplicate filter icon, keep only with Filters header
    st.sidebar.divider()
    st.sidebar.header(f"{ICONS['filters']} Filters")
    st.sidebar.caption("Narrow the view to compare performance quickly.")
    state_options = sorted(df["State"].dropna().unique()) if "State" in df.columns else []
    city_options = sorted(df["City"].dropna().unique()) if "City" in df.columns else []
    designation_options = (
        sorted(df["Designation"].dropna().unique()) if "Designation" in df.columns else []
    )
    emp_options = (
        sorted(df["Emp Name"].dropna().unique()) if "Emp Name" in df.columns else []
    )

    selected_states = st.sidebar.multiselect("State", state_options, default=state_options)
    selected_cities = st.sidebar.multiselect("City", city_options, default=city_options)
    selected_designations = st.sidebar.multiselect(
        "Designation", designation_options, default=designation_options
    )
    selected_emps = st.sidebar.multiselect(
        "Employee", emp_options, default=emp_options
    )

    filtered_df = df.copy()
    if selected_states:
        filtered_df = filtered_df[filtered_df["State"].isin(selected_states)]
    if selected_cities:
        filtered_df = filtered_df[filtered_df["City"].isin(selected_cities)]
    if selected_designations:
        filtered_df = filtered_df[filtered_df["Designation"].isin(selected_designations)]
    if selected_emps:
        filtered_df = filtered_df[filtered_df["Emp Name"].isin(selected_emps)]

    total_value = filtered_df["Total_Value"].sum()
    total_case = filtered_df["Total_Case_Qty"].sum()
    active_emps = (
        filtered_df["Emp Name"].nunique() if "Emp Name" in filtered_df.columns else 0
    )
    active_states = (
        filtered_df["State"].nunique() if "State" in filtered_df.columns else 0
    )

    st.markdown(
        f"<h3 class='section-title'>{ICONS['snapshot']} Snapshot</h3>",
        unsafe_allow_html=True,
    )
    c1, c2, c3, c4 = st.columns(4)
    c1.markdown(
        f"""
        <div class="metric-card">
            <h4>{ICONS['value']} Total Sales Value</h4>
            <p>₹ {total_value:,.2f}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    c2.markdown(
        f"""
        <div class="metric-card">
            <h4>{ICONS['cases']} Total Case Quantity</h4>
            <p>{total_case:,.2f}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    c3.markdown(
        f"""
        <div class="metric-card">
            <h4>👤 Active Employees</h4>
            <p>{active_emps}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    c4.markdown(
        f"""
        <div class="metric-card">
            <h4>📍 Active States</h4>
            <p>{active_states}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    

    if page in {
        page_title("Page 1 - Overall Product Performance"),
        page_title("Page 6 - Product Mix / Contribution"),
    }:
        PAGES[page](filtered_df, case_cols, value_cols)
    elif page == page_title("Page 2 - State Performance"):
        PAGES[page](filtered_df, value_cols)
    elif page == page_title("Page 3 - City Performance (Top 10)"):
        PAGES[page](filtered_df, case_cols, value_cols)
    elif page == page_title("Page 4 - Employee Performance"):
        PAGES[page](filtered_df, case_cols, value_cols)
    else:
        PAGES[page](filtered_df)


if __name__ == "__main__":
    main()
