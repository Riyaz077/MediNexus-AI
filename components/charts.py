import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from core.config import PALETTE, CHART_COLORWAY


def apply_enterprise_theme(fig: go.Figure, title: str = "", height: int = 360) -> go.Figure:
    fig.update_layout(
        title=dict(
            text=title,
            font=dict(family="Manrope, Inter, sans-serif", size=15, color=PALETTE["text_primary"]),
            x=0.01,
            y=0.96,
        ),
        paper_bgcolor=PALETTE["bg_card"],
        plot_bgcolor=PALETTE["bg_secondary"],
        font=dict(family="Inter, sans-serif", size=12, color=PALETTE["text_secondary"]),
        colorway=CHART_COLORWAY,
        height=height,
        margin=dict(l=40, r=24, t=50, b=40),
        legend=dict(
            bgcolor="rgba(13,20,36,0.7)",
            bordercolor=PALETTE["border"],
            borderwidth=1,
            font=dict(size=11, color=PALETTE["text_primary"]),
        ),
        hoverlabel=dict(
            bgcolor=PALETTE["bg_elevated"],
            bordercolor=PALETTE["primary_accent"],
            font=dict(family="Inter, sans-serif", size=12, color=PALETTE["text_primary"]),
        ),
    )
    fig.update_xaxes(
        gridcolor="rgba(36, 50, 73, 0.55)",
        zerolinecolor=PALETTE["border"],
        tickfont=dict(color=PALETTE["text_secondary"], size=11),
        title_font=dict(color=PALETTE["text_secondary"], size=12),
    )
    fig.update_yaxes(
        gridcolor="rgba(36, 50, 73, 0.55)",
        zerolinecolor=PALETTE["border"],
        tickfont=dict(color=PALETTE["text_secondary"], size=11),
        title_font=dict(color=PALETTE["text_secondary"], size=12),
    )
    return fig


def line_chart(df: pd.DataFrame, x: str, y: str | list[str], title: str, color: str | None = None, height: int = 350) -> go.Figure:
    fig = px.line(df, x=x, y=y, color=color, markers=True)
    fig.update_traces(line=dict(width=2.4), marker=dict(size=5))
    return apply_enterprise_theme(fig, title=title, height=height)


def bar_chart(df: pd.DataFrame, x: str, y: str, title: str, color: str | None = None, barmode: str = "group", orientation: str = "v", height: int = 350) -> go.Figure:
    fig = px.bar(df, x=x, y=y, color=color, barmode=barmode, orientation=orientation)
    fig.update_traces(marker_line_width=0)
    return apply_enterprise_theme(fig, title=title, height=height)


def donut_chart(df: pd.DataFrame, names: str, values: str, title: str, height: int = 340) -> go.Figure:
    fig = px.pie(df, names=names, values=values, hole=0.56)
    fig.update_traces(textposition="inside", textinfo="percent+label", textfont=dict(size=11, color="#F1F5F9"))
    return apply_enterprise_theme(fig, title=title, height=height)


def heatmap_chart(z_df: pd.DataFrame, title: str, color_scale: str = "Blues", height: int = 360) -> go.Figure:
    fig = px.imshow(z_df, aspect="auto", color_continuous_scale=color_scale, text_auto=True)
    return apply_enterprise_theme(fig, title=title, height=height)
