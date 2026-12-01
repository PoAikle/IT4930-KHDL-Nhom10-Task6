"""Interactive Plotly chart builders for the Vietnam IT Job Market Dashboard & Salary Estimator."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from src.task5.config import PALETTE, SITE_VN
from src.task6.data_service import filter_time_series

PORTAL_COLORS = {
    "itviec": "#2563EB",
    "vietnamworks": "#EA580C",
    "careerviet": "#059669",
    "topdev": "#7C3AED",
}

CAT_COLORS = [
    "#2563EB",
    "#EA580C",
    "#059669",
    "#7C3AED",
    "#D97706",
    "#0891B2",
    "#DB2777",
    "#4F46E5",
    "#65A30D",
    "#64748B",
]

FONT_FAMILY = "Inter, Segoe UI, -apple-system, BlinkMacSystemFont, sans-serif"


def _apply_base_layout(fig: go.Figure, title: str, height: int = 430) -> go.Figure:
    fig.update_layout(
        title=dict(
            text=title,
            font=dict(family=FONT_FAMILY, size=15.5, color="#0F172A"),
            x=0.01,
            xanchor="left",
        ),
        height=height,
        margin=dict(l=45, r=32, t=60, b=45),
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FFFFFF",
        font=dict(family=FONT_FAMILY, color="#334155", size=12),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1.0,
            font=dict(size=11.5, color="#475569"),
            bgcolor="rgba(255,255,255,0)",
        ),
        hoverlabel=dict(
            bgcolor="#0F172A",
            bordercolor="#0F172A",
            font=dict(family=FONT_FAMILY, size=12, color="#FFFFFF"),
        ),
    )
    fig.update_xaxes(
        gridcolor="#F1F5F9",
        linecolor="#E2E8F0",
        zerolinecolor="#CBD5E1",
        tickfont=dict(color="#475569"),
    )
    fig.update_yaxes(
        gridcolor="#F1F5F9",
        linecolor="#E2E8F0",
        zerolinecolor="#CBD5E1",
        tickfont=dict(color="#475569"),
    )
    return fig


def make_weekly_source_chart(
    series_df: pd.DataFrame,
    granularity: str = "weekly",
    selected_sites: list[str] | None = None,
    only_core_7w: bool = False,
) -> go.Figure:
    """Stacked bar + total trend line of job postings over time by portal."""
    sites = selected_sites or ["itviec", "vietnamworks", "careerviet", "topdev"]
    df = filter_time_series(
        series_df,
        granularity=granularity,
        selected_sites=sites,
        only_core_7w=only_core_7w,
    )
    fig = go.Figure()

    for site in sites:
        if site not in df.columns:
            continue
        fig.add_trace(
            go.Bar(
                x=df["period_start"],
                y=df[site],
                name=SITE_VN.get(site, site),
                marker_color=PORTAL_COLORS.get(site, PALETTE["BLUE"]),
                hovertemplate="%{x}<br>" + SITE_VN.get(site, site) + ": <b>%{y} tin</b><extra></extra>",
            )
        )

    if not df.empty:
        fig.add_trace(
            go.Scatter(
                x=df["period_start"],
                y=df["total_selected"],
                name="Tổng cộng",
                mode="lines+markers",
                line=dict(color="#0F172A", width=2.3),
                marker=dict(size=6, color="#0F172A"),
                hovertemplate="%{x}<br>Tổng cộng: <b>%{y} tin</b><extra></extra>",
            )
        )

    fig.update_layout(barmode="stack", bargap=0.28)
    title = (
        "Số lượng tin tuyển dụng theo tuần và nền tảng"
        if granularity == "weekly"
        else "Số lượng tin tuyển dụng theo ngày và nền tảng"
    )
    return _apply_base_layout(fig, title, height=430)


def make_hot_cold_forest_chart(
    signals_df: pd.DataFrame,
    is_10w: bool = False,
    selected_roles: list[str] | None = None,
) -> go.Figure:
    """Forest plot of weekly growth IRR and 95% CI (or 10w sensitivity) with role focus highlight."""
    df = signals_df[signals_df["in_fdr_family"] == True].copy()  # noqa: E712
    sel_set = set(selected_roles or [])
    has_focus = bool(sel_set)
    fig = go.Figure()

    if is_10w:
        df = df.sort_values("w12_10w_irr", ascending=True)
        colors = []
        for rg, q, irr in zip(df["role_group"], df["w12_10w_q_bh_glm"], df["w12_10w_irr"]):
            if has_focus:
                colors.append(("#EA580C" if irr >= 1.0 else "#2563EB") if rg in sel_set else "#CBD5E1")
            else:
                colors.append("#EA580C" if (q < 0.05 and irr > 1.0) else ("#2563EB" if (q < 0.05 and irr < 1.0) else "#94A3B8"))
        labels_y = [f"★ {vn}" if rg in sel_set else vn for rg, vn in zip(df["role_group"], df["role_vn"])]
        fig.add_trace(
            go.Bar(
                x=(df["w12_10w_irr"] - 1.0) * 100.0,
                y=labels_y,
                orientation="h",
                marker_color=colors,
                text=[f"{v:+.1f}%" for v in df["w12_10w_pct_change_wk"]],
                textposition="outside",
                cliponaxis=False,
                hovertemplate="<b>%{y}</b><br>Thay đổi/tuần: %{x:+.1f}%<extra></extra>",
            )
        )
        fig.add_vline(x=0.0, line_dash="dash", line_color="#64748B")
        fig.update_xaxes(title_text="Thay đổi tỷ trọng trung bình mỗi tuần (%)")
        return _apply_base_layout(fig, "Xu hướng vị trí trên chuỗi 10 tuần mở rộng", height=470)

    df = df.sort_values("irr_per_week", ascending=True)
    colors = []
    sizes = []
    for rg, v, irr in zip(df["role_group"], df["verdict"], df["irr_per_week"]):
        if has_focus:
            if rg in sel_set:
                colors.append("#EA580C" if irr >= 1.0 else "#2563EB")
                sizes.append(13)
            else:
                colors.append("#CBD5E1")
                sizes.append(8)
        else:
            colors.append(
                "#EA580C" if v == "Tín hiệu thăm dò (yếu)" and irr > 1 else
                ("#2563EB" if v == "Tín hiệu thăm dò (yếu)" and irr < 1 else "#94A3B8")
            )
            sizes.append(10)
    labels_y = [f"★ {vn}" if rg in sel_set else vn for rg, vn in zip(df["role_group"], df["role_vn"])]
    fig.add_trace(
        go.Scatter(
            x=df["irr_per_week"],
            y=labels_y,
            mode="markers",
            marker=dict(size=sizes, color=colors),
            error_x=dict(
                type="data",
                symmetric=False,
                array=(df["irr_ci_high"] - df["irr_per_week"]).clip(lower=0),
                arrayminus=(df["irr_per_week"] - df["irr_ci_low"]).clip(lower=0),
                color="#64748B",
                thickness=1.5,
            ),
            customdata=np.stack([df["pct_change_per_week"], df["q_bh_glm"], df["verdict"]], axis=1),
            hovertemplate="<b>%{y}</b><br>IRR/tuần: %{x:.3f} (%{customdata[0]:+.1f}%/tuần)<br>Đánh giá: %{customdata[2]}<extra></extra>",
            name="Tốc độ/tuần (KTC 95%)",
        )
    )
    fig.add_vline(x=1.0, line_dash="dash", line_color="#64748B")
    fig.update_xaxes(title_text="Tốc độ tăng trưởng tương đối mỗi tuần (IRR, KTC 95%)")
    return _apply_base_layout(fig, "Xu hướng tăng / giảm nhu cầu theo vị trí (7 tuần)", height=470)


def make_city_distribution_chart(city_df: pd.DataFrame) -> go.Figure:
    """Bar chart of job postings across cities preserving <5 suppression notes."""
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=city_df["city3"],
            y=city_df["public_jobs"],
            marker_color=["#2563EB", "#EA580C", "#059669", "#94A3B8"][: len(city_df)],
            text=[
                f"{int(j):,} tin"
                for j in city_df["public_jobs"]
            ],
            textposition="outside",
            cliponaxis=False,
            customdata=city_df["suppressed_cells"],
            hovertemplate="<b>%{x}</b><br>Tin công khai: %{y:,}<br>Số ô <5 đã ẩn: %{customdata}<extra></extra>",
        )
    )
    fig.update_layout(bargap=0.38)
    fig.update_yaxes(title_text="Số tin tuyển dụng công khai (ô ≥5)")
    return _apply_base_layout(fig, "Phân bố nhu cầu tuyển dụng theo Khu vực", height=420)


def make_demand_cube_heatmap(cube_df: pd.DataFrame) -> go.Figure:
    """Heatmap of role_vn x city3 demand with <5 masking."""
    if cube_df.empty:
        return _apply_base_layout(go.Figure(), "Chưa có dữ liệu khớp bộ lọc")

    piv = cube_df.pivot_table(index="role_vn", columns="city3", values="n_jobs_public", aggfunc="sum")
    order_idx = piv.sum(axis=1).sort_values(ascending=True).index.tolist()
    piv = piv.reindex(index=order_idx)

    z = piv.to_numpy(dtype=float)
    text_mat = [
        ["<5" if np.isnan(val) or val == 0 else f"{int(val)}" for val in row]
        for row in z
    ]
    fig = go.Figure(
        data=go.Heatmap(
            z=z,
            x=list(piv.columns),
            y=list(piv.index),
            text=text_mat,
            texttemplate="%{text}",
            colorscale="Blues",
            hoverongaps=False,
            hovertemplate="<b>%{y}</b> · %{x}<br>Số tin: <b>%{text}</b><extra></extra>",
        )
    )
    return _apply_base_layout(fig, "Bản đồ nhu cầu theo Vị trí × Khu vực (ẩn ô <5)", height=540)


def make_hot_skills_chart(hot_skills: pd.DataFrame, top_n: int = 20, sort_by: str = "mean_abs_shap_log") -> go.Figure:
    """Horizontal bar chart of top skills ranked by SHAP impact or Ridge salary lift."""
    df = hot_skills.copy()
    if sort_by == "ridge_pct_effect":
        df = df.sort_values("ridge_pct_effect", ascending=False).head(top_n).iloc[::-1]
        x_vals = df["ridge_pct_effect"]
        x_title = "Chênh lệch lương tham chiếu (%)"
        title = f"Top {top_n} kỹ năng gắn với mức lương cao hơn"
    else:
        df = df.sort_values("mean_abs_shap_log", ascending=False).head(top_n).iloc[::-1]
        x_vals = df["mean_abs_shap_log"]
        x_title = "Mức độ ảnh hưởng tới dự đoán lương (SHAP)"
        title = f"Top {top_n} kỹ năng ảnh hưởng mạnh nhất tới mức lương"

    colors = [
        "#059669" if v > 0 else "#EA580C"
        for v in df["ridge_pct_effect"]
    ]
    fig = go.Figure(
        go.Bar(
            x=x_vals,
            y=df["skill_name"],
            orientation="h",
            marker_color=colors,
            customdata=np.stack([df["category_vn"], df["ridge_pct_effect"], df["direction_label"]], axis=1),
            hovertemplate="<b>%{y}</b> (%{customdata[0]})<br>Chênh lệch tham chiếu: %{customdata[1]:+.2f}% — %{customdata[2]}<extra></extra>",
        )
    )
    fig.update_xaxes(title_text=x_title)
    return _apply_base_layout(fig, title, height=520)


def make_skill_network_chart(nodes_df: pd.DataFrame, edges_df: pd.DataFrame) -> go.Figure:
    """Interactive Plotly network graph of skill co-occurrence / role-stack connections."""
    fig = go.Figure()
    if nodes_df.empty:
        return _apply_base_layout(fig, "Mạng liên kết kỹ năng (không đủ dữ liệu)")

    pos_map = {r["skill_id"]: (r["x"], r["y"]) for _, r in nodes_df.iterrows()}
    if not edges_df.empty:
        ex: list[float | None] = []
        ey: list[float | None] = []
        for _, row in edges_df.iterrows():
            p1 = pos_map.get(row["source"])
            p2 = pos_map.get(row["target"])
            if p1 and p2:
                ex.extend([p1[0], p2[0], None])
                ey.extend([p1[1], p2[1], None])
        fig.add_trace(
            go.Scatter(
                x=ex,
                y=ey,
                mode="lines",
                line=dict(width=0.9, color="rgba(148, 163, 184, 0.38)"),
                hoverinfo="none",
                showlegend=False,
            )
        )

    cats = sorted(nodes_df["category_vn"].unique().tolist())
    for i, cat in enumerate(cats):
        sub = nodes_df[nodes_df["category_vn"] == cat]
        sizes = np.clip(11 + sub["degree"] * 1.4 + sub["weight"] * 0.4, 12, 34)
        fig.add_trace(
            go.Scatter(
                x=sub["x"],
                y=sub["y"],
                mode="markers+text",
                name=cat,
                text=sub["skill_name"],
                textposition="top center",
                textfont=dict(family=FONT_FAMILY, size=10.5, color="#0F172A"),
                marker=dict(
                    size=sizes,
                    color=CAT_COLORS[i % len(CAT_COLORS)],
                    line=dict(width=1.5, color="#FFFFFF"),
                ),
                customdata=np.stack([sub["category_vn"], sub["degree"], sub["ridge_pct"]], axis=1),
                hovertemplate="<b>%{text}</b> (%{customdata[0]})<br>Số kết nối: %{customdata[1]}<br>Tín hiệu lương: %{customdata[2]:+.2f}%<extra></extra>",
            )
        )

    fig.update_xaxes(showgrid=False, zeroline=False, showticklabels=False, showline=False)
    fig.update_yaxes(showgrid=False, zeroline=False, showticklabels=False, showline=False)
    return _apply_base_layout(fig, "Mạng liên kết kỹ năng theo nhóm công nghệ", height=560)


def make_salary_heatmap_chart(med_mat: pd.DataFrame, cnt_mat: pd.DataFrame) -> go.Figure:
    """Heatmap of median salary across role_group x level_norm with sample-size masking."""
    if med_mat.empty:
        return _apply_base_layout(go.Figure(), "Chưa có dữ liệu lương khớp bộ lọc")

    z = med_mat.to_numpy(dtype=float)
    c = cnt_mat.to_numpy(dtype=int)
    text_mat = [
        [
            f"{val:.1f} tr<br>(n={n})" if not np.isnan(val) else (f"<5" if n > 0 else "—")
            for val, n in zip(row_z, row_c)
        ]
        for row_z, row_c in zip(z, c)
    ]

    fig = go.Figure(
        data=go.Heatmap(
            z=z,
            x=list(med_mat.columns),
            y=list(med_mat.index),
            text=text_mat,
            texttemplate="%{text}",
            colorscale="YlGnBu",
            hoverongaps=False,
            hovertemplate="<b>%{y}</b> · %{x}<br>Lương trung vị: %{text}<extra></extra>",
        )
    )
    return _apply_base_layout(fig, "Lương trung vị (triệu VND/tháng) theo Vị trí × Cấp bậc", height=560)


def make_salary_boxplot_chart(salary_df: pd.DataFrame, group_col: str = "level_vn", title: str = "") -> go.Figure:
    """Interactive boxplot of actual salaries grouped by level, role, city, or portal."""
    if salary_df.empty:
        return _apply_base_layout(go.Figure(), "Không có dữ liệu lương khớp bộ lọc")

    order = (
        salary_df.groupby(group_col)["salary_mid_m"]
        .median()
        .sort_values(ascending=True)
        .index.tolist()
    )
    fig = go.Figure()
    for g in order:
        sub = salary_df[salary_df[group_col] == g]
        if len(sub) < 3:
            continue
        fig.add_trace(
            go.Box(
                x=sub["salary_mid_m"],
                name=f"{g} (n={len(sub)})",
                boxmean=True,
                marker_color="#2563EB",
                fillcolor="rgba(37, 99, 235, 0.16)",
                line=dict(color="#1D4ED8", width=1.5),
                orientation="h",
            )
        )
    fig.update_layout(showlegend=False)
    fig.update_xaxes(title_text="Lương thực tế công khai (triệu VND/tháng)")
    return _apply_base_layout(fig, title or "Phân phối mức lương", height=460)


def make_company_comparison_chart(comp_df: pd.DataFrame) -> go.Figure:
    """Grouped bar chart comparing company types on actual vs predicted median salary."""
    if comp_df.empty:
        return _apply_base_layout(go.Figure(), "Không có dữ liệu so sánh loại công ty")

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=comp_df["company_type_vn"],
            y=comp_df["median_actual_m"],
            name="Trung vị thực tế (tr VND)",
            marker_color="#2563EB",
            text=[f"{v:.1f} tr" for v in comp_df["median_actual_m"]],
            textposition="outside",
            cliponaxis=False,
            customdata=comp_df["n"],
            hovertemplate="<b>%{x}</b><br>Trung vị thực tế: %{y:.1f} tr VND (n=%{customdata})<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            x=comp_df["company_type_vn"],
            y=comp_df["median_pred_p50_m"],
            name="Trung vị dự đoán P50 (tr VND)",
            marker_color="#EA580C",
            text=[f"{v:.1f} tr" for v in comp_df["median_pred_p50_m"]],
            textposition="outside",
            cliponaxis=False,
            hovertemplate="<b>%{x}</b><br>Trung vị dự đoán P50: %{y:.1f} tr VND<extra></extra>",
        )
    )
    fig.update_layout(barmode="group", bargap=0.28, bargroupgap=0.1)
    fig.update_yaxes(title_text="Triệu VND / tháng")
    return _apply_base_layout(fig, "So sánh mặt bằng lương theo Loại công ty", height=440)


def make_task6b_interval_chart(
    p10_m: float,
    p50_m: float,
    p90_m: float,
    offered_salary_m: float | None = None,
    itviec_benchmark_m: float | None = None,
) -> go.Figure:
    """Horizontal range & benchmark plot for predicted salary interval."""
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=[p10_m, p90_m],
            y=["Khoảng lương"],
            mode="lines",
            line=dict(color="rgba(37, 99, 235, 0.28)", width=20),
            name="Khoảng tin cậy 80% [P10 – P90]",
            hoverinfo="skip",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[p10_m, p50_m, p90_m],
            y=["Khoảng lương"] * 3,
            mode="markers+text",
            marker=dict(size=[13, 18, 13], color=["#64748B", "#2563EB", "#64748B"], line=dict(width=2, color="#FFFFFF")),
            text=[f"P10: {p10_m:.1f} tr", f"P50: {p50_m:.1f} tr", f"P90: {p90_m:.1f} tr"],
            textposition=["bottom center", "top center", "bottom center"],
            textfont=dict(size=12, color="#0F172A"),
            name="Phân vị dự đoán",
        )
    )
    if itviec_benchmark_m is not None:
        fig.add_vline(
            x=itviec_benchmark_m,
            line_dash="dot",
            line_color="#059669",
            annotation_text=f"Tham chiếu ITviec: {itviec_benchmark_m:.1f} tr",
            annotation_position="top right",
            annotation_font=dict(color="#059669", size=11.5),
        )
    if offered_salary_m is not None and offered_salary_m > 0:
        fig.add_vline(
            x=offered_salary_m,
            line_dash="dash",
            line_color="#EA580C",
            annotation_text=f"Mức đề xuất: {offered_salary_m:.1f} tr",
            annotation_position="bottom left",
            annotation_font=dict(color="#EA580C", size=11.5),
        )

    hi_x = max(p90_m, offered_salary_m or 0, itviec_benchmark_m or 0) * 1.18
    fig.update_xaxes(range=[0, hi_x], title_text="Triệu VND / tháng")
    fig.update_yaxes(showgrid=False)
    return _apply_base_layout(fig, "Khoảng lương dự kiến [P10 – P50 – P90]", height=300)


def make_shap_drivers_chart(pos_drivers: list[dict[str, Any]], neg_drivers: list[dict[str, Any]]) -> go.Figure:
    """Diverging bar chart showing top positive & negative salary drivers."""
    rows = []
    for d in neg_drivers:
        rows.append({"label": d["label"], "pct": d["approx_pct"], "color": "#EA580C"})
    for d in pos_drivers:
        rows.append({"label": d["label"], "pct": d["approx_pct"], "color": "#059669"})

    if not rows:
        return _apply_base_layout(go.Figure(), "Chưa có yếu tố phân tách nổi bật", height=300)

    df = pd.DataFrame(rows).sort_values("pct", ascending=True)
    fig = go.Figure(
        go.Bar(
            x=df["pct"],
            y=df["label"],
            orientation="h",
            marker_color=df["color"],
            text=[f"{v:+.1f}%" for v in df["pct"]],
            textposition="outside",
            cliponaxis=False,
        )
    )
    fig.add_vline(x=0.0, line_color="#475569", line_width=1.2)
    fig.update_xaxes(title_text="Tác động xấp xỉ lên mức lương (%)")
    return _apply_base_layout(fig, "Các yếu tố kéo tăng / giảm lương mạnh nhất", height=300)


def make_skill_scarcity_matrix_chart(scarcity_df: pd.DataFrame) -> go.Figure:
    """4-quadrant HR Skill Scarcity Matrix (Demand Index x Scarcity Index)."""
    fig = go.Figure()
    if scarcity_df.empty:
        return _apply_base_layout(fig, "Ma trận Nhu cầu × Độ khan hiếm (không có dữ liệu)")

    quad_colors = {
        "bottleneck": "#C84B31",
        "niche_scarce": "#B87D14",
        "core_supply": "#1B365D",
        "auxiliary": "#94A3B8",
    }
    quad_labels = {
        "bottleneck": "Điểm nghẽn tuyển dụng",
        "niche_scarce": "Chuyên gia ngách",
        "core_supply": "Kỹ năng nền tảng",
        "auxiliary": "Kỹ năng bổ trợ",
    }
    plot_df = scarcity_df.head(75)
    for code in ("bottleneck", "niche_scarce", "core_supply", "auxiliary"):
        sub = plot_df[plot_df["quadrant_code"] == code]
        if sub.empty:
            continue
        show_text = [
            name if (in_r or sc >= 66) else ""
            for name, in_r, sc in zip(sub["skill_name"], sub["in_selected_role"], sub["scarcity_index"])
        ]
        sizes = [15 if in_r else max(9, min(18, 7 + imp / 12.0)) for in_r, imp in zip(sub["in_selected_role"], sub["importance_score"])]
        fig.add_trace(
            go.Scatter(
                x=sub["demand_index"],
                y=sub["scarcity_index"],
                mode="markers+text",
                name=quad_labels[code],
                text=show_text,
                textposition="top center",
                textfont=dict(size=10, color="#0F172A"),
                marker=dict(size=sizes, color=quad_colors[code], line=dict(width=1.2, color="#FFFFFF")),
                customdata=np.stack([sub["skill_name"], sub["category_vn"], sub["ridge_pct_effect"], sub["budget_pressure"]], axis=1),
                hovertemplate="<b>%{customdata[0]}</b> (%{customdata[1]})<br>Nhu cầu: %{x:.1f} · Khan hiếm: %{y:.1f}<br>Ridge: %{customdata[2]:+.2f}% · Ngân sách: %{customdata[3]}<extra></extra>",
            )
        )
    fig.add_vline(x=50.0, line_dash="dash", line_color="#94A3B8")
    fig.add_hline(y=55.0, line_dash="dash", line_color="#94A3B8")
    fig.update_xaxes(range=[0, 103], title_text="Chỉ số Nhu cầu thị trường (Demand Index, 0–100)")
    fig.update_yaxes(range=[0, 103], title_text="Chỉ số Khan hiếm HR (Scarcity Index, 0–100)")
    return _apply_base_layout(fig, "Ma trận Nhu cầu × Độ khan hiếm kỹ năng (Góc nhìn HR)", height=490)


def make_company_counterfactual_chart(cf_rows: list[dict[str, Any]], context: dict[str, Any]) -> go.Figure:
    """Horizontal P10-P50-P90 counterfactual salary comparison across 6 company types."""
    fig = go.Figure()
    if not cf_rows:
        return _apply_base_layout(fig, "Mô phỏng đối chứng theo Loại công ty (không khả dụng)")

    ordered = list(reversed(cf_rows))
    labels = [f"{r['company_type_vn']} *" if r.get("note_small_sample") else r["company_type_vn"] for r in ordered]
    for r, lbl in zip(ordered, labels):
        fig.add_trace(
            go.Scatter(
                x=[r["p10_m"], r["p90_m"]],
                y=[lbl, lbl],
                mode="lines",
                line=dict(color="rgba(200, 75, 49, 0.35)" if r.get("is_focused") else "rgba(27, 54, 93, 0.25)", width=14),
                showlegend=False,
                hoverinfo="skip",
            )
        )
    fig.add_trace(
        go.Scatter(
            x=[r["p50_m"] for r in ordered],
            y=labels,
            mode="markers+text",
            marker=dict(
                size=12,
                color=["#C84B31" if r.get("is_focused") else "#1B365D" for r in ordered],
                line=dict(width=1.5, color="#FFFFFF"),
            ),
            text=[f"{r['p50_m']:.1f} tr" for r in ordered],
            textposition="top center",
            name="P50 dự kiến",
            hovertemplate="<b>%{y}</b><br>P50 dự kiến: %{x:.1f} tr VND<extra></extra>",
        )
    )
    prof = f"{context.get('level_vn', '')} {context.get('role_vn', '')} · {context.get('city3', '')}"
    fig.update_xaxes(title_text="Khoảng lương dự kiến [P10 – P50 – P90] (tr VND/tháng)")
    return _apply_base_layout(fig, f"Đối chứng lương theo Loại công ty ({prof})", height=380)
