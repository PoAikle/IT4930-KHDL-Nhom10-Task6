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
    build_company_drilldown,
    build_forecast_df,
    build_role_trend_df,
    build_salary_heatmap_matrix,
    filter_demand_cube,
    filter_time_series,
    load_task6_data,
    summarize_city_distribution,
)
from src.task6.insights import (
    takeaway_company_comparison,
    takeaway_company_drilldown,
    takeaway_hot_cold,
    takeaway_skill_scarcity,
    takeaway_weekly_source,
)
from src.task6.predictor_wrapper import load_salary_predictor, run_task6b_jd_analysis, run_task6b_skills_analysis
from src.task6.skill_analytics import (
    analyze_skill_gap,
    build_hot_skills_df,
    build_skill_network_data,
    build_skill_scarcity_df,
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


def test_core_7w_sync_time_series_not_empty():
    bundle = load_task6_data(ROOT)
    wk = filter_time_series(bundle.daily_weekly_series, granularity="weekly", only_core_7w=True)
    dy = filter_time_series(bundle.daily_weekly_series, granularity="daily", only_core_7w=True)
    assert len(wk) == 7
    assert len(dy) == 49
    assert (wk["total_selected"] > 0).all()

    if importlib.util.find_spec("plotly") is not None:
        from src.task6.charts import make_weekly_source_chart

        fig = make_weekly_source_chart(bundle.daily_weekly_series, granularity="weekly", only_core_7w=True)
        assert len(fig.data) >= 5
        assert len(fig.data[0].x) == 7


def test_skill_scarcity_index_and_global_sync_insights():
    bundle = load_task6_data(ROOT)
    hot = build_hot_skills_df(bundle.feature_importance)
    sc = build_skill_scarcity_df(
        hot,
        demand_cube=bundle.demand_cube,
        hot_cold_7w=bundle.hot_cold_7w,
        selected_roles=["backend", "devops_cloud"],
        selected_cities=["Hồ Chí Minh"],
    )
    assert len(sc) == 169
    assert sc["scarcity_index"].between(0, 100).all()
    assert sc["demand_index"].between(0, 100).all()
    assert set(sc["quadrant_code"].unique()).issuperset({"bottleneck", "core_supply"})
    assert sc["in_selected_role"].any()

    # Check global sync on trend & forecast
    trend = build_role_trend_df(bundle.hot_cold_7w, is_10w=False, selected_roles=["backend"])
    assert trend.loc[trend["role_group"] == "backend", "is_focused"].all()
    fc = build_forecast_df(bundle.forecast_next_week, panel_scope="Post_Wave1_4Portals", selected_roles=["backend"])
    assert bool(fc.iloc[0]["is_total"]) is True
    assert fc.loc[fc["series"] == "backend", "is_focused"].all()

    # Actionable takeaways differ cleanly by persona and are non-empty
    wk = filter_time_series(bundle.daily_weekly_series, granularity="weekly", only_core_7w=True)
    t_hr = takeaway_weekly_source(wk, None, True, "weekly", "hr")
    t_cand = takeaway_weekly_source(wk, None, True, "weekly", "candidate")
    assert len(t_hr) > 30 and len(t_cand) > 30 and t_hr != t_cand
    assert len(takeaway_hot_cold(trend, False, ["backend"], "hr")) > 25
    assert len(takeaway_skill_scarcity(sc, ["backend"], "hr")) > 25


def test_company_drilldown_and_startup_suppression():
    bundle = load_task6_data(ROOT)
    status = load_salary_predictor()
    predictor = status.predictor if status.available else None
    dd = build_company_drilldown(
        bundle=bundle,
        predictor=predictor,
        selected_company_types=["product", "startup"],
        selected_roles=["backend"],
        selected_levels=["senior"],
        selected_cities=["Hồ Chí Minh"],
    )
    comp = dd["summary_df"]
    assert {"product", "outsourcing", "startup", "bank_fintech", "headhunt", "non_it"}.issubset(set(comp["subgroup"]))
    startup_row = comp[comp["subgroup"] == "startup"].iloc[0]
    assert bool(startup_row["sample_suppressed"]) is True
    assert np.isnan(startup_row["median_actual_m"])
    assert len(takeaway_company_comparison(comp, ["product"], "hr")) > 25

    if predictor is not None:
        assert len(dd["counterfactual_rows"]) == 6
        assert any(r["company_type"] == "startup" for r in dd["counterfactual_rows"])
        assert len(takeaway_company_drilldown(dd, ["startup"], "candidate")) > 25


def test_fastapi_web_demo_endpoints_and_statelessness():
    if importlib.util.find_spec("fastapi") is None or importlib.util.find_spec("httpx") is None:
        return
    from fastapi.testclient import TestClient
    from src.task6.api_server import create_app

    before = {p: p.stat().st_mtime for p in (ROOT / "outputs").rglob("*")}
    app = create_app(ROOT)
    with TestClient(app) as client:
        r_idx = client.get("/")
        assert r_idx.status_code == 200
        assert "echarts" in r_idx.text.lower()

        r_h = client.get("/api/health")
        assert r_h.status_code == 200
        assert r_h.json()["stateless_ram"] is True

        r_m = client.get("/api/meta")
        assert r_m.status_code == 200
        meta = r_m.json()
        assert len(meta["company_types"]) >= 6
        assert len(meta["selectable_skills"]) >= 169

        # Synchronized 7-week window should return 7 weekly observations
        r_d = client.post("/api/dashboard", json={"only_core_7w": True, "persona": "hr"})
        assert r_d.status_code == 200
        dash = r_d.json()
        assert dash["trends"]["weekly_source"]["n_periods"] == 7
        assert len(dash["trends"]["weekly_source"]["takeaway"]) > 20
        assert len(dash["skills"]["scarcity"]["points"]) >= 20
        assert len(dash["skills"]["scarcity"]["takeaway"]) > 20
        assert len(dash["company"]["summary"]) >= 6

        # Filtered dashboard sync
        r_df = client.post(
            "/api/dashboard",
            json={
                "roles": ["backend"],
                "levels": ["senior"],
                "cities": ["Hồ Chí Minh"],
                "company_types": ["product", "startup"],
                "persona": "candidate",
            },
        )
        assert r_df.status_code == 200
        df_json = r_df.json()
        assert df_json["trends"]["hot_cold"]["has_role_focus"] is True
        assert any(r["is_focused"] for r in df_json["trends"]["hot_cold"]["rows"])
        assert len(df_json["salary"]["company_ref_lines"]) >= 1

        if r_h.json()["model_ready"]:
            r_jd = client.post(
                "/api/estimate/jd",
                json={
                    "title": "Senior Java Backend Engineer",
                    "jd_text": "4 years Java, Spring Boot, Docker, Kubernetes, AWS in Ho Chi Minh City.",
                    "company_type": "product",
                    "offered_salary_m": 45.0,
                    "persona": "hr",
                },
            )
            assert r_jd.status_code == 200
            jres = r_jd.json()
            assert jres["prediction"]["p10_m"] <= jres["prediction"]["p50_m"] <= jres["prediction"]["p90_m"]
            assert len(jres["takeaways"]["interval"]) > 20

            r_sk = client.post(
                "/api/estimate/skills",
                json={
                    "role_group": "data_engineer",
                    "level_norm": "middle",
                    "exp_min_years": 3.0,
                    "city": "Hà Nội",
                    "skills": ["python", "sql", "spark", "airflow"],
                    "company_type": "bank_fintech",
                    "persona": "candidate",
                },
            )
            assert r_sk.status_code == 200
            sres = r_sk.json()
            assert sres["prediction"]["p10_m"] <= sres["prediction"]["p50_m"] <= sres["prediction"]["p90_m"]

    after = {p: p.stat().st_mtime for p in (ROOT / "outputs").rglob("*")}
    assert before == after


def test_jd_role_and_entry_level_disambiguation():
    status = load_salary_predictor()
    if not status.available:
        return
    bundle = load_task6_data(ROOT)
    hot = build_hot_skills_df(bundle.feature_importance)

    # Even with "(Spring Boot, AWS)" in title, Backend Engineer must resolve to backend, not devops_cloud
    r_be = run_task6b_jd_analysis(
        predictor=status.predictor,
        title="Senior Java Backend Engineer (Spring Boot, AWS)",
        jd_text="4 to 6 years Java, Spring Boot, REST API, SQL, Microservices, Docker, Git in Ho Chi Minh City.",
        offered_salary_m=50.0,
        hot_skills_df=hot,
    )
    assert r_be["prediction"]["inferred_inputs"]["role_group"] == "backend"
    assert r_be["prediction"]["inferred_inputs"]["level_norm"] == "senior"
    assert r_be["skill_gap"]["core_match_pct"] >= 50.0

    # Explicit "Junior ..." prefix must keep level_norm == "junior" and trigger full over-demanding rules
    r_jr = run_task6b_jd_analysis(
        predictor=status.predictor,
        title="Junior Fullstack & DevOps Lead",
        jd_text="4 năm kinh nghiệm React, Angular, Node.js, Java, Spring Boot, Python, Docker, Kubernetes, AWS, Terraform, PostgreSQL, MongoDB, Kafka, CI/CD, Microservices và chịu trách nhiệm kiến trúc hệ thống end-to-end.",
        city="Hồ Chí Minh",
        offered_salary_m=14.0,
        hot_skills_df=hot,
    )
    assert r_jr["prediction"]["inferred_inputs"]["level_norm"] == "junior"
    assert r_jr["over_demanding"]["flag_level"] == "Đòi hỏi cao"
    assert r_jr["over_demanding"]["score"] >= 80
