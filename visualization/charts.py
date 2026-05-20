"""Plotly chart builders — one function per analytics query result."""
from decimal import Decimal

import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd


def _force_numeric(df: pd.DataFrame) -> pd.DataFrame:
    """Convert Decimal columns to float so Plotly can consume them."""
    df = df.copy()
    for col in df.columns:
        if df[col].dtype == object:
            sample = df[col].dropna().iloc[0] if not df[col].dropna().empty else None
            if isinstance(sample, Decimal):
                df[col] = df[col].astype(float)
    return df


def daily_revenue_chart(df: pd.DataFrame) -> go.Figure:
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(x=df["full_date"], y=df["net_revenue"], name="Net Revenue",
               marker_color="#636EFA"),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(x=df["full_date"], y=df["avg_order_value"], name="Avg Order Value",
                   mode="lines+markers", line=dict(color="#EF553B", width=2)),
        secondary_y=True,
    )
    fig.update_layout(
        title="Daily Revenue (Last 30 Days)", xaxis_title="Date",
        hovermode="x unified", template="plotly_white", height=450,
    )
    fig.update_yaxes(title_text="Revenue ($)", secondary_y=False)
    fig.update_yaxes(title_text="Avg Order Value ($)", secondary_y=True)
    return fig


def sales_by_category_chart(df: pd.DataFrame) -> go.Figure:
    top = df.head(15).iloc[::-1]
    fig = go.Figure(go.Bar(
        x=top["revenue"], y=top["category_name"],
        orientation="h", marker_color="#00CC96",
        text=top["pct_of_total"].apply(lambda x: f"{x}%"),
        textposition="outside",
    ))
    fig.update_layout(
        title="Sales by Category", xaxis_title="Revenue ($)", yaxis_title="",
        template="plotly_white", height=500, margin=dict(l=200),
    )
    return fig


def week_over_week_chart(df: pd.DataFrame) -> go.Figure:
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(x=df["week_start"], y=df["weekly_revenue"], name="Weekly Revenue",
               marker_color="#636EFA"),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(x=df["week_start"], y=df["wow_growth_pct"], name="WoW Growth %",
                   mode="lines+markers", line=dict(color="#EF553B", width=2)),
        secondary_y=True,
    )
    fig.update_layout(
        title="Week-over-Week Revenue Growth", xaxis_title="Week Start",
        hovermode="x unified", template="plotly_white", height=450,
    )
    fig.update_yaxes(title_text="Revenue ($)", secondary_y=False)
    fig.update_yaxes(title_text="Growth (%)", secondary_y=True)
    return fig


def monthly_summary_chart(df: pd.DataFrame) -> go.Figure:
    df["label"] = df["year"].astype(str) + "-" + df["month"].astype(str).str.zfill(2)
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(x=df["label"], y=df["net_revenue"], name="Net Revenue",
               marker_color="#636EFA"),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(x=df["label"], y=df["order_count"], name="Order Count",
                   mode="lines+markers", line=dict(color="#FFA15A", width=2)),
        secondary_y=True,
    )
    fig.update_layout(
        title="Monthly Revenue & Order Count", xaxis_title="Month",
        hovermode="x unified", template="plotly_white", height=450,
    )
    fig.update_yaxes(title_text="Revenue ($)", secondary_y=False)
    fig.update_yaxes(title_text="Order Count", secondary_y=True)
    return fig


def top_customers_chart(df: pd.DataFrame) -> go.Figure:
    top = df.head(20).iloc[::-1]
    fig = go.Figure(go.Bar(
        x=top["lifetime_value"], y=top["email"],
        orientation="h", marker_color="#AB63FA",
        text=top["lifetime_value"].round(0).astype(int),
        textposition="outside",
    ))
    fig.update_layout(
        title="Top 20 Customers by Lifetime Value", xaxis_title="LTV ($)", yaxis_title="",
        template="plotly_white", height=500, margin=dict(l=200),
    )
    return fig


def segment_analysis_chart(df: pd.DataFrame) -> go.Figure:
    fig = make_subplots(
        rows=1, cols=2,
        specs=[[{"type": "pie"}, {"type": "bar"}]],
        subplot_titles=("Revenue Share by Segment", "ARPU by Segment"),
    )
    fig.add_trace(
        go.Pie(labels=df["segment"], values=df["total_revenue"],
               hole=0.4, marker_colors=["#636EFA", "#00CC96", "#AB63FA"]),
        row=1, col=1,
    )
    fig.add_trace(
        go.Bar(x=df["segment"], y=df["arpu"], marker_color=["#636EFA", "#00CC96", "#AB63FA"],
               text=df["arpu"].round(0).astype(int), textposition="outside"),
        row=1, col=2,
    )
    fig.update_layout(title="Customer Segment Analysis", template="plotly_white", height=400)
    return fig


def loyalty_distribution_chart(df: pd.DataFrame) -> go.Figure:
    fig = go.Figure(go.Pie(
        labels=df["loyalty_tier"], values=df["customer_count"],
        hole=0.4, marker_colors=["#FFA15A", "#B6E880", "#636EFA", "#AB63FA", "#EF553B"],
    ))
    fig.update_layout(title="Loyalty Tier Distribution", template="plotly_white", height=400)
    return fig


def top_products_chart(df: pd.DataFrame) -> go.Figure:
    top = df.head(15).iloc[::-1]
    fig = go.Figure(go.Bar(
        x=top["total_revenue"], y=top["product_name"],
        orientation="h", marker_color="#19D3F3",
        text=top["total_revenue"].round(0).astype(int),
        textposition="outside",
    ))
    fig.update_layout(
        title="Top 15 Products by Revenue", xaxis_title="Revenue ($)", yaxis_title="",
        template="plotly_white", height=500, margin=dict(l=250),
    )
    return fig


def margin_analysis_chart(df: pd.DataFrame) -> go.Figure:
    top = df.head(30).copy()
    margin_vals = top["margin_pct"].astype(float)
    sizes = margin_vals.clip(10, 60).tolist()
    colors = margin_vals.tolist()
    fig = go.Figure(go.Scatter(
        x=top["revenue"], y=top["gross_profit"],
        mode="markers",
        marker=dict(
            size=sizes,
            color=colors,
            colorscale="RdYlGn", showscale=True,
            colorbar=dict(title="Margin %"),
        ),
        text=top["product_name"],
        hovertemplate="%{text}<br>Revenue: $%{x:,.0f}<br>Profit: $%{y:,.0f}<extra></extra>",
    ))
    fig.update_layout(
        title="Product Margin Analysis (Bubble size = margin %)", xaxis_title="Revenue ($)",
        yaxis_title="Gross Profit ($)", template="plotly_white", height=500,
    )
    return fig


def category_contribution_chart(df: pd.DataFrame) -> go.Figure:
    top = df.head(10).iloc[::-1]
    fig = go.Figure(go.Bar(
        x=top["revenue"], y=top["category_name"],
        orientation="h", marker_color="#FF6692",
        text=top["pct_of_total"].apply(lambda x: f"{x}%"),
        textposition="outside",
    ))
    fig.update_layout(
        title="Category Revenue Contribution", xaxis_title="Revenue ($)", yaxis_title="",
        template="plotly_white", height=400, margin=dict(l=200),
    )
    return fig


def monthly_product_trend_chart(df: pd.DataFrame) -> go.Figure:
    top_products = df.groupby("product_name")["revenue"].sum().nlargest(8).index.tolist()
    filtered = df[df["product_name"].isin(top_products)]
    filtered["label"] = filtered["year"].astype(str) + "-" + filtered["month"].astype(str).str.zfill(2)
    pivoted = filtered.pivot_table(
        index="label", columns="product_name", values="revenue", aggfunc="sum"
    ).fillna(0)
    fig = go.Figure()
    for col in pivoted.columns:
        fig.add_trace(go.Scatter(
            x=pivoted.index, y=pivoted[col], name=col,
            mode="lines+markers",
        ))
    fig.update_layout(
        title="Top 8 Products — Monthly Revenue Trend", xaxis_title="Month",
        yaxis_title="Revenue ($)", template="plotly_white", height=500,
        hovermode="x unified",
    )
    return fig


def turnover_ratio_chart(df: pd.DataFrame) -> go.Figure:
    top = df[df["annual_cogs"] > 0].head(20).iloc[::-1]
    fig = go.Figure(go.Bar(
        x=top["turnover_ratio"], y=top["product_name"],
        orientation="h", marker_color="#EEC200",
        text=top["turnover_ratio"].round(1),
        textposition="outside",
    ))
    fig.update_layout(
        title="Inventory Turnover Ratio (Top 20)", xaxis_title="Turnover Ratio", yaxis_title="",
        template="plotly_white", height=500, margin=dict(l=250),
    )
    return fig


def stock_out_risk_chart(df: pd.DataFrame) -> go.Figure:
    color_map = {
        "OUT OF STOCK": "#EF553B",
        "REORDER": "#FFA15A",
        "LOW STOCK": "#EEC200",
        "HEALTHY": "#00CC96",
    }
    df = df.iloc[::-1]
    fig = go.Figure(go.Bar(
        x=df["quantity_on_hand"],
        y=df["product_name"] + " (" + df["warehouse_code"] + ")",
        orientation="h",
        marker_color=[color_map.get(s, "#636EFA") for s in df["stock_status"]],
        text=df["stock_status"],
        textposition="outside",
    ))
    fig.update_layout(
        title="Stock-Out Risk (Top 30 At-Risk Products)", xaxis_title="Quantity On Hand",
        yaxis_title="", template="plotly_white", height=600, margin=dict(l=300),
    )
    return fig


def warehouse_summary_chart(df: pd.DataFrame) -> go.Figure:
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(x=df["warehouse_code"], y=df["total_inventory_value"],
               name="Total Inventory Value", marker_color="#636EFA"),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(x=df["warehouse_code"], y=df["unique_products"],
                   name="Unique Products", mode="markers+text",
                   text=df["unique_products"], textposition="top center",
                   marker=dict(size=15, color="#EF553B")),
        secondary_y=True,
    )
    fig.update_layout(
        title="Warehouse Summary", xaxis_title="Warehouse",
        template="plotly_white", height=400,
    )
    fig.update_yaxes(title_text="Total Value ($)", secondary_y=False)
    fig.update_yaxes(title_text="Unique Products", secondary_y=True)
    return fig


def table_chart(title: str, df: pd.DataFrame, max_rows: int = 20) -> go.Figure:
    display = df.head(max_rows)
    fig = go.Figure(go.Table(
        header=dict(values=list(display.columns), fill_color="#636EFA",
                    font=dict(color="white"), align="left"),
        cells=dict(values=[display[col] for col in display.columns],
                   fill_color="#F8F9FA", align="left"),
    ))
    fig.update_layout(title=title, template="plotly_white", height=400 + len(display) * 20)
    return fig
