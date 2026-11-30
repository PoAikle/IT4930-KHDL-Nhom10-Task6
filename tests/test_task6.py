"""Automated tests for Task 6 data service, skill analytics, over-demanding flag, charts & predictor."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.task6.data_service import (
    build_company_comparison_df,
    build_salary_heatmap_matrix,
    filter_demand_cube,
    load_task6_data,
    summarize_city_distribution,
)
from src.task6.predictor_wrapper import load_salary_predictor, run_task6b_jd_analysis, run_task6b_skills_analysis
from src.task6.skill_analytics import (
    analyze_skill_gap,
    build_hot_skills_df,
    build_skill_network_data,
    evaluate_over_demanding_flag,
)


def test_load_task6_data_and_privacy_masking():
    bundle = load_task6_data(ROOT)
    assert len(bundle.demand_cube) == 234
    assert len(bundle.salary_oof) == 1198
    assert len(bundle.hot_cold_7w) >= 14
    sup = bundle.demand_cube[bundle.demand_cube["suppress_lt5"] == True]  # noqa: E712
    assert len(sup) == 148
    assert sup["n_jobs_public"].isna().all()


def test_demand_cube_filtering_and_city_summary():
    bundle = load_task6_data(ROOT)
    sub = filter_demand_cube(bundle.demand_cube, roles=["backend"], cities=["Hồ Chí Minh"])
    assert set(sub["role_group"].unique()) == {"backend"}
    assert set(sub["city3"].unique()) == {"Hồ Chí Minh"}
    city_sum = summarize_city_distribution(sub)
    assert len(city_sum) == 1
    assert city_sum.iloc[0]["public_jobs"] > 0


def test_salary_heatmap_masks_small_cells_and_company_comparison():
    bundle = load_task6_data(ROOT)
    med_mat, cnt_mat = build_salary_heatmap_matrix(bundle.salary_oof, min_cell_count=5)
    assert not med_mat.empty
    small_mask = cnt_mat < 5
    assert np.isnan(med_mat.where(small_mask).to_numpy()).all()

    comp = build_company_comparison_df(bundle)
    assert len(comp) >= 5
    assert {"company_type_vn", "median_actual_m", "median_pred_p50_m"}.issubset(comp.columns)


def test_hot_skills_and_skill_network():
    bundle = load_task6_data(ROOT)
    hot = build_hot_skills_df(bundle.feature_importance)
    assert len(hot) == 169
    nodes, edges, src_mode = build_skill_network_data(hot, raw_job_skills=bundle.raw_job_skills, max_nodes=30)
    assert len(nodes) == 30
    assert len(edges) > 0
    assert {"x", "y", "skill_name", "category_vn"}.issubset(nodes.columns)
    assert isinstance(src_mode, str) and len(src_mode) > 0


def test_skill_gap_analysis_and_over_demanding_flag():
    bundle = load_task6_data(ROOT)
    hot = build_hot_skills_df(bundle.feature_importance)
    gap = analyze_skill_gap("backend", "senior", ["java", "sql", "git"], hot_skills_df=hot)
    missing_ids = {x["skill_id"] for x in gap["missing_core_skills"]}
    assert "docker" in missing_ids
    assert 0.0 <= gap["core_match_pct"] <= 100.0

    # Over-demanding junior JD with excessive experience + offered salary below P10
    flag = evaluate_over_demanding_flag(
        inferred_inputs={"level_norm": "junior", "exp_min_years": 4.0},
        extracted_skills=[
            "react", "angular", "nodejs", "java", "spring", "python",
            "docker", "kubernetes", "aws", "terraform", "postgresql", "kafka",
        ],
        p10_m=22.0,
        p50_m=32.0,
        p90_m=48.0,
        title="Junior Fullstack Lead",
        jd_text="Chịu trách nhiệm kiến trúc hệ thống end-to-end",
        offered_salary_m=14.0,
    )
    assert flag["flag_triggered"] is True
    assert flag["flag_level"] == "Đòi hỏi cao"
    assert len(flag["reasons"]) >= 3

    # Normal balanced junior profile
    flag_ok = evaluate_over_demanding_flag(
        inferred_inputs={"level_norm": "junior", "exp_min_years": 1.5},
        extracted_skills=["python", "sql", "git", "docker"],
        p10_m=15.0,
        p50_m=22.0,
        p90_m=32.0,
        offered_salary_m=21.0,
    )
    assert flag_ok["flag_triggered"] is False
    assert flag_ok["flag_level"] == "Hợp lý"


def test_plotly_charts_if_plotly_installed():
    if importlib.util.find_spec("plotly") is None:
        return
    from src.task6.charts import (
        make_city_distribution_chart,
        make_company_comparison_chart,
        make_hot_skills_chart,
        make_salary_heatmap_chart,
        make_skill_network_chart,
        make_task6b_interval_chart,
        make_weekly_source_chart,
    )

    bundle = load_task6_data(ROOT)
    assert len(make_weekly_source_chart(bundle.daily_weekly_series).data) >= 4
    assert len(make_city_distribution_chart(summarize_city_distribution(bundle.demand_cube)).data) == 1
    med, cnt = build_salary_heatmap_matrix(bundle.salary_oof)
    assert len(make_salary_heatmap_chart(med, cnt).data) == 1
    hot = build_hot_skills_df(bundle.feature_importance)
    assert len(make_hot_skills_chart(hot).data) == 1
    nodes, edges, _ = build_skill_network_data(hot, max_nodes=25)
    assert len(make_skill_network_chart(nodes, edges).data) >= 2
    assert len(make_company_comparison_chart(build_company_comparison_df(bundle)).data) == 2
    assert len(make_task6b_interval_chart(20.0, 32.0, 48.0, offered_salary_m=18.0, itviec_benchmark_m=35.0).data) == 2


def test_predictor_integration_and_statelessness():
    status = load_salary_predictor()
    if not status.available:
        assert "lightgbm" in status.error_message or len(status.error_message) > 0
        return

    bundle = load_task6_data(ROOT)
    hot = build_hot_skills_df(bundle.feature_importance)
    before = {p: p.stat().st_mtime for p in (ROOT / "outputs").rglob("*")}

    r_jd = run_task6b_jd_analysis(
        predictor=status.predictor,
        jd_text="Tuyển Senior Backend Python, Docker, Kubernetes, PostgreSQL. 4 năm kinh nghiệm tại TP.HCM.",
        title="Senior Backend Engineer",
        offered_salary_m=45.0,
        hot_skills_df=hot,
    )
    assert r_jd["prediction"]["p10_m"] <= r_jd["prediction"]["p50_m"] <= r_jd["prediction"]["p90_m"]
    assert r_jd["total_latency_ms"] < 200.0

    r_sk = run_task6b_skills_analysis(
        predictor=status.predictor,
        role_group="data_analyst_bi",
        level_norm="fresher",
        exp_min_years=0.5,
        city="Hà Nội",
        skills=["sql", "excel", "power_bi"],
        hot_skills_df=hot,
    )
    assert r_sk["prediction"]["p10_m"] <= r_sk["prediction"]["p50_m"] <= r_sk["prediction"]["p90_m"]
    assert len(r_sk["skill_gap"]["missing_core_skills"]) >= 1

    after = {p: p.stat().st_mtime for p in (ROOT / "outputs").rglob("*")}
    assert before == after
