"""Streamlit + Plotly UI for the Vietnam IT Job Market Dashboard."""

from __future__ import annotations

import streamlit as st

from src.task5.config import CITY3_ORDER, LEVEL_ORDER, LEVEL_VN, ROLE_VN, SITE_VN
from src.task6.charts import (
    make_city_distribution_chart,
    make_company_comparison_chart,
    make_demand_cube_heatmap,
    make_hot_cold_forest_chart,
    make_hot_skills_chart,
    make_salary_boxplot_chart,
    make_salary_heatmap_chart,
    make_skill_network_chart,
    make_weekly_source_chart,
)
from src.task6.data_service import (
    Task6DataBundle,
    build_company_comparison_df,
    build_salary_heatmap_matrix,
    filter_demand_cube,
    summarize_city_distribution,
)
from src.task6.skill_analytics import build_hot_skills_df, build_skill_network_data
from src.task6.styles import render_page_hero


def render_dashboard_6a(bundle: Task6DataBundle) -> None:
    """Render interactive Vietnam IT Job Market dashboard."""
    render_page_hero(
        "Bản đồ Thị trường Tuyển dụng IT Việt Nam",
        "Tổng hợp từ 4 nền tảng tuyển dụng IT hàng đầu (ITviec, VietnamWorks, CareerViet, TopDev) "
        "— tự động ẩn các ô dưới 5 tin để đảm bảo độ tin cậy thống kê.",
    )

    # --- Sidebar Filters ---
    with st.sidebar:
        st.markdown('<div class="sidebar-section-title">Bộ lọc thị trường</div>', unsafe_allow_html=True)

        all_roles = sorted(
            [r for r in bundle.demand_cube["role_group"].dropna().unique().tolist() if r in ROLE_VN],
            key=lambda x: ROLE_VN.get(x, x),
        )
        sel_roles = st.multiselect(
            "Nhóm vị trí",
            options=all_roles,
            default=[],
            format_func=lambda r: ROLE_VN.get(r, r),
            placeholder="Tất cả nhóm vị trí",
        )

        all_levels = [lv for lv in LEVEL_ORDER if lv in bundle.demand_cube["level_norm"].unique()]
        sel_levels = st.multiselect(
            "Cấp bậc",
            options=all_levels,
            default=[],
            format_func=lambda lv: LEVEL_VN.get(lv, lv),
            placeholder="Tất cả cấp bậc",
        )

        sel_cities = st.multiselect(
            "Thành phố / Khu vực",
            options=CITY3_ORDER,
            default=[],
            placeholder="Tất cả khu vực",
        )

        all_sites = ["itviec", "vietnamworks", "careerviet", "topdev"]
        sel_sites = st.multiselect(
            "Nền tảng tuyển dụng",
            options=all_sites,
            default=all_sites,
            format_func=lambda s: SITE_VN.get(s, s),
        )

        only_core_7w = st.toggle(
            "Khung thời gian đồng bộ (7 tuần)",
            value=True,
            help="Chỉ hiển thị giai đoạn cả 4 nền tảng thu thập đồng bộ (07/09–25/10).",
        )

        st.divider()
        st.caption("Dữ liệu: 2.686 tin IT hợp lệ · 1.198 tin công khai lương · Nhóm 10 (IT4930)")

    # Filter datasets
    cube_f = filter_demand_cube(bundle.demand_cube, roles=sel_roles, levels=sel_levels, cities=sel_cities)
    sal_f = bundle.salary_oof.copy()
    if sel_roles:
        sal_f = sal_f[sal_f["role_group"].isin(sel_roles)]
    if sel_levels:
        sal_f = sal_f[sal_f["level_norm"].isin(sel_levels)]
    if sel_cities:
        sal_f = sal_f[sal_f["city3"].isin(sel_cities)]
    if sel_sites:
        sal_f = sal_f[sal_f["site"].isin(sel_sites)]

    _fkey = f"r{'_'.join(sorted(sel_roles))}_l{'_'.join(sorted(sel_levels))}_c{'_'.join(sorted(sel_cities))}_s{'_'.join(sorted(sel_sites))}"

    # Top KPI strip
    c1, c2, c3, c4 = st.columns(4)
    total_valid = int(bundle.summary_json.get("data_integrity", {}).get("n_demand_valid_it", 2686))
    visible_jobs = int(cube_f["n_jobs_public"].fillna(0).sum())
    suppressed_cells = int(cube_f["suppress_lt5"].astype(bool).sum())
    med_sal = f"{sal_f['salary_mid_m'].median():.1f} tr" if not sal_f.empty else "—"
    c1.metric("Tổng tin IT hợp lệ", f"{total_valid:,}")
    c2.metric("Tin khớp bộ lọc (ô ≥5)", f"{visible_jobs:,}", f"Ẩn {suppressed_cells} ô <5")
    c3.metric("Tin có mức lương", f"{len(sal_f):,}")
    c4.metric("Lương trung vị", med_sal)

    st.markdown("<div style='height: 0.45rem'></div>", unsafe_allow_html=True)

    # 5 focused domain tabs
    t_trend, t_geo, t_skill, t_sal, t_comp = st.tabs([
        "📈 Xu hướng tuyển dụng",
        "🏙️ Khu vực & Nhu cầu",
        "🔥 Kỹ năng nổi bật",
        "💰 Mặt bằng lương",
        "🏢 Loại công ty",
    ])

    with t_trend:
        gran = st.radio(
            "Độ chi tiết thời gian",
            options=["weekly", "daily"],
            format_func=lambda g: "Theo tuần" if g == "weekly" else "Theo ngày",
            horizontal=True,
            label_visibility="collapsed",
        )
        fig_ts = make_weekly_source_chart(
            bundle.daily_weekly_series,
            granularity=gran,
            selected_sites=sel_sites or all_sites,
            only_core_7w=only_core_7w,
        )
        st.plotly_chart(fig_ts, use_container_width=True, key=f"chart_6a_weekly_source_{gran}_{only_core_7w}_{_fkey}")

        col_l, col_r = st.columns([1.25, 1.0], gap="large")
        with col_l:
            panel_mode = st.radio(
                "Khung phân tích xu hướng vị trí",
                options=["7w", "10w"],
                format_func=lambda m: (
                    "7 tuần đồng bộ (4 nền tảng)"
                    if m == "7w"
                    else "10 tuần mở rộng (ITviec & VietnamWorks)"
                ),
                horizontal=True,
            )
            if panel_mode == "7w":
                st.plotly_chart(
                    make_hot_cold_forest_chart(bundle.hot_cold_7w, is_10w=False),
                    use_container_width=True,
                    key="chart_6a_hot_cold_7w",
                )
            else:
                st.plotly_chart(
                    make_hot_cold_forest_chart(bundle.panel_10w, is_10w=True),
                    use_container_width=True,
                    key="chart_6a_hot_cold_10w",
                )

        with col_r:
            st.markdown("#### Dự báo nhu cầu tuần tới")
            scope_opts = bundle.forecast_next_week["panel_scope"].unique().tolist()
            sel_scope = st.selectbox(
                "Phạm vi dự báo",
                options=scope_opts,
                format_func=lambda s: (
                    "Toàn thị trường (4 nền tảng)"
                    if s == "Post_Wave1_4Portals"
                    else "Chuỗi mở rộng (ITviec & VietnamWorks)"
                ),
            )
            f_sub = bundle.forecast_next_week[bundle.forecast_next_week["panel_scope"] == sel_scope].copy()
            st.dataframe(
                f_sub[["series_vn", "last_observed_week_jobs", "forecast_point_jobs", "pi80_low", "pi80_high"]].rename(
                    columns={
                        "series_vn": "Nhóm",
                        "last_observed_week_jobs": "Tuần gần nhất",
                        "forecast_point_jobs": "Dự báo",
                        "pi80_low": "Cận dưới (80%)",
                        "pi80_high": "Cận trên (80%)",
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )

    with t_geo:
        city_sum = summarize_city_distribution(cube_f)
        c_left, c_right = st.columns([1.0, 1.25], gap="large")
        with c_left:
            st.plotly_chart(
                make_city_distribution_chart(city_sum),
                use_container_width=True,
                key=f"chart_6a_city_dist_{_fkey}",
            )
            st.caption("Các ô tổ hợp Vị trí × Cấp bậc × Khu vực có dưới 5 tin được tự động ẩn để tránh nhiễu mẫu nhỏ.")
        with c_right:
            st.plotly_chart(
                make_demand_cube_heatmap(cube_f),
                use_container_width=True,
                key=f"chart_6a_demand_heatmap_{_fkey}",
            )

        with st.expander("Xem bảng chi tiết nhu cầu theo Vị trí × Cấp bậc × Khu vực"):
            show_cols = ["role_vn", "level_vn", "city3", "n_jobs_display", "share_total_pct_display", "lq_hanoi", "lq_hcm", "lq_danang"]
            st.dataframe(
                cube_f[show_cols].rename(
                    columns={
                        "role_vn": "Nhóm vị trí",
                        "level_vn": "Cấp bậc",
                        "city3": "Khu vực",
                        "n_jobs_display": "Số tin",
                        "share_total_pct_display": "Tỷ trọng (%)",
                        "lq_hanoi": "LQ Hà Nội",
                        "lq_hcm": "LQ TP.HCM",
                        "lq_danang": "LQ Đà Nẵng",
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )

    with t_skill:
        hot_skills = build_hot_skills_df(bundle.feature_importance)
        col_f1, col_f2, col_f3 = st.columns(3)
        with col_f1:
            top_n = st.slider("Số kỹ năng hiển thị", min_value=10, max_value=35, value=20, step=5)
        with col_f2:
            sort_metric = st.selectbox(
                "Xếp hạng theo",
                options=["mean_abs_shap_log", "ridge_pct_effect"],
                format_func=lambda k: (
                    "Tầm quan trọng tới mức lương (SHAP)"
                    if k == "mean_abs_shap_log"
                    else "Mức chênh lệch lương tham chiếu (%)"
                ),
            )
        with col_f3:
            cats_avail = sorted(hot_skills["category_vn"].unique().tolist())
            sel_cats = st.multiselect("Lọc nhóm kỹ năng", options=cats_avail, default=[], placeholder="Tất cả nhóm kỹ năng")

        _skkey = f"cats{'_'.join(sorted(sel_cats))}_top{top_n}_sort{sort_metric}"
        sk_filtered = hot_skills[hot_skills["category_vn"].isin(sel_cats)] if sel_cats else hot_skills
        st.plotly_chart(
            make_hot_skills_chart(sk_filtered, top_n=top_n, sort_by=sort_metric),
            use_container_width=True,
            key=f"chart_6a_hot_skills_{_skkey}",
        )

        st.markdown("#### Mạng liên kết kỹ năng")
        max_nodes = st.slider("Số kỹ năng trên mạng liên kết", min_value=20, max_value=60, value=36, step=6)
        nodes_df, edges_df, _ = build_skill_network_data(
            sk_filtered if sel_cats else hot_skills,
            raw_job_skills=bundle.raw_job_skills,
            max_nodes=max_nodes,
        )
        st.caption(f"Đang hiển thị {len(nodes_df)} kỹ năng nổi bật và {len(edges_df)} liên kết đồng xuất hiện theo nhóm công nghệ.")
        st.plotly_chart(
            make_skill_network_chart(nodes_df, edges_df),
            use_container_width=True,
            key=f"chart_6a_skill_network_{_skkey}_n{max_nodes}",
        )

    with t_sal:
        if sal_f.empty:
            st.info("Không có tin tuyển dụng công khai lương nào khớp bộ lọc hiện tại. Hãy nới rộng điều kiện lọc ở thanh bên trái.")
        else:
            med_mat, cnt_mat = build_salary_heatmap_matrix(sal_f, value_col="salary_mid_m", min_cell_count=5)
            st.plotly_chart(
                make_salary_heatmap_chart(med_mat, cnt_mat),
                use_container_width=True,
                key=f"chart_6a_salary_heatmap_{_fkey}",
            )

            col_b1, col_b2 = st.columns(2, gap="large")
            with col_b1:
                st.plotly_chart(
                    make_salary_boxplot_chart(sal_f, group_col="level_vn", title="Phân phối lương thực tế theo Cấp bậc"),
                    use_container_width=True,
                    key=f"chart_6a_salary_box_level_{_fkey}",
                )
            with col_b2:
                st.plotly_chart(
                    make_salary_boxplot_chart(sal_f, group_col="city3", title="Phân phối lương thực tế theo Khu vực"),
                    use_container_width=True,
                    key=f"chart_6a_salary_box_city_{_fkey}",
                )

            with st.expander("Xem bảng chi tiết mức lương & khoảng dự đoán [P10 – P50 – P90]"):
                st.dataframe(
                    sal_f[["site_vn", "role_vn", "level_vn", "city3", "salary_mid_m", "pred_p10_m", "pred_p50_m", "pred_p90_m"]]
                    .head(100)
                    .rename(
                        columns={
                            "site_vn": "Nền tảng",
                            "role_vn": "Nhóm vị trí",
                            "level_vn": "Cấp bậc",
                            "city3": "Khu vực",
                            "salary_mid_m": "Lương thực tế (tr)",
                            "pred_p10_m": "P10 (tr)",
                            "pred_p50_m": "P50 (tr)",
                            "pred_p90_m": "P90 (tr)",
                        }
                    ),
                    use_container_width=True,
                    hide_index=True,
                )

    with t_comp:
        comp_df = build_company_comparison_df(bundle)
        st.plotly_chart(
            make_company_comparison_chart(comp_df),
            use_container_width=True,
            key="chart_6a_company_comp",
        )
        show_c = [
            "company_type_vn",
            "n",
            "median_actual_m",
            "median_pred_p50_m",
            "mae_m",
            "coverage_80_pct",
        ]
        st.dataframe(
            comp_df[show_c].rename(
                columns={
                    "company_type_vn": "Loại công ty",
                    "n": "Số tin có lương",
                    "median_actual_m": "Trung vị thực tế (tr)",
                    "median_pred_p50_m": "Trung vị dự đoán P50 (tr)",
                    "mae_m": "Sai số MAE (tr)",
                    "coverage_80_pct": "Độ phủ khoảng 80% (%)",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )
