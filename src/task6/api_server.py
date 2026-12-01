"""FastAPI backend for the Vietnam IT Job Market Web App (Task 6 — Stateless RAM Inference)."""

from __future__ import annotations

import math
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Literal

import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from src.task5.config import CITY3_ORDER, COMPANY_TYPE_VN, LEVEL_ORDER, LEVEL_VN, PATHS, ROLE_VN, SITE_VN
from src.task6.data_service import (
    COMPANY_TYPES_ALL,
    COMPANY_TYPES_MAIN,
    Task6DataBundle,
    build_company_drilldown,
    build_forecast_df,
    build_role_trend_df,
    build_salary_heatmap_matrix,
    filter_demand_cube,
    filter_salary_oof,
    filter_time_series,
    load_task6_data,
    summarize_city_distribution,
)
from src.task6.insights import (
    takeaway_city_dist,
    takeaway_company_comparison,
    takeaway_company_drilldown,
    takeaway_demand_heatmap,
    takeaway_estimator_interval,
    takeaway_estimator_shap,
    takeaway_forecast,
    takeaway_hot_cold,
    takeaway_hot_skills,
    takeaway_salary_box,
    takeaway_salary_heatmap,
    takeaway_skill_network,
    takeaway_skill_scarcity,
    takeaway_weekly_source,
)
from src.task6.predictor_wrapper import (
    PredictorLoadStatus,
    get_selectable_skills,
    load_salary_predictor,
    run_task6b_jd_analysis,
    run_task6b_skills_analysis,
)
from src.task6.skill_analytics import (
    CATEGORY_VN,
    build_hot_skills_df,
    build_skill_network_data,
    build_skill_scarcity_df,
    skill_label,
)

ROOT = PATHS.root
WEB_DIR = ROOT / "web"

WORK_MODE_VN = {
    "onsite": "Tại văn phòng (Onsite)",
    "hybrid": "Kết hợp (Hybrid)",
    "remote": "Từ xa (Remote)",
    "unknown": "Chưa xác định",
}

SAMPLE_JDS = [
    {
        "id": "senior_java_hcm",
        "label": "Senior Backend Java (TP.HCM)",
        "title": "Senior Java Backend Engineer (Spring Boot, Microservices)",
        "jd": (
            "We are looking for a Senior Backend Engineer with 4 to 6 years of experience in Java, Spring Boot, "
            "REST API, SQL, Microservices, PostgreSQL, Redis, Kafka, Docker, Git, and AWS in Ho Chi Minh City. "
            "Net salary negotiable with strong system design skills."
        ),
        "city": "Hồ Chí Minh",
        "company_type": "product",
        "offered": 50.0,
    },
    {
        "id": "fresher_da_hn",
        "label": "Fresher Data Analyst (Hà Nội)",
        "title": "Fresher Data Analyst",
        "jd": (
            "Tuyển Fresher Data Analyst tại Hà Nội. Yêu cầu 0-1 năm kinh nghiệm, thành thạo SQL, Excel, Power BI. "
            "Biết Python hoặc Tableau là một lợi thế."
        ),
        "city": "Hà Nội",
        "company_type": "bank_fintech",
        "offered": 12.0,
    },
    {
        "id": "overdemanding_junior",
        "label": "JD 'Đòi hỏi cao' (Junior ôm đồm)",
        "title": "Junior Fullstack Developer",
        "jd": (
            "Tuyển Junior Developer tại TP.HCM yêu cầu 4 năm kinh nghiệm. Thành thạo React, Angular, Node.js, "
            "Java, Spring Boot, Python, Docker, Kubernetes, AWS, Terraform, PostgreSQL, MongoDB, Kafka, CI/CD, "
            "Microservices và chịu trách nhiệm kiến trúc hệ thống end-to-end, lead team kỹ thuật."
        ),
        "city": "Hồ Chí Minh",
        "company_type": "startup",
        "offered": 14.0,
    },
]


def _safe_num(val: Any, ndigits: int = 2) -> float | None:
    if val is None:
        return None
    try:
        f = float(val)
    except (TypeError, ValueError):
        return None
    if math.isnan(f) or math.isinf(f):
        return None
    return round(f, ndigits)


def _safe_int(val: Any) -> int | None:
    if val is None:
        return None
    try:
        f = float(val)
    except (TypeError, ValueError):
        return None
    if math.isnan(f) or math.isinf(f):
        return None
    return int(round(f))


def _compute_box_stats(sal_df: pd.DataFrame, group_col: str) -> list[dict[str, Any]]:
    if sal_df.empty:
        return []
    rows = []
    for g, sub in sal_df.groupby(group_col):
        vals = sub["salary_mid_m"].dropna().to_numpy(dtype=float)
        if len(vals) < 3:
            continue
        q1, med, q3 = np.percentile(vals, [25, 50, 75])
        iqr = q3 - q1
        low_whisker = float(np.min(vals[vals >= q1 - 1.5 * iqr])) if np.any(vals >= q1 - 1.5 * iqr) else float(np.min(vals))
        high_whisker = float(np.max(vals[vals <= q3 + 1.5 * iqr])) if np.any(vals <= q3 + 1.5 * iqr) else float(np.max(vals))
        outliers = [round(float(v), 1) for v in vals if v < low_whisker or v > high_whisker]
        rows.append({
            "group": str(g),
            "n": int(len(vals)),
            "min": round(low_whisker, 1),
            "q1": round(float(q1), 1),
            "median": round(float(med), 1),
            "q3": round(float(q3), 1),
            "max": round(high_whisker, 1),
            "mean": round(float(np.mean(vals)), 1),
            "outliers": outliers[:15],
        })
    return sorted(rows, key=lambda r: r["median"])


class DashboardFilterRequest(BaseModel):
    roles: list[str] = Field(default_factory=list)
    levels: list[str] = Field(default_factory=list)
    cities: list[str] = Field(default_factory=list)
    company_types: list[str] = Field(default_factory=list)
    sites: list[str] = Field(default_factory=lambda: ["itviec", "vietnamworks", "careerviet", "topdev"])
    only_core_7w: bool = True
    granularity: Literal["weekly", "daily"] = "weekly"
    panel_mode: Literal["7w", "10w"] = "7w"
    only_selected_roles_trend: bool = False
    forecast_scope: str = "Post_Wave1_4Portals"
    skill_sort: Literal["scarcity_index", "mean_abs_shap_log", "ridge_pct_effect"] = "scarcity_index"
    skill_top_n: int = Field(default=20, ge=8, le=40)
    skill_categories: list[str] = Field(default_factory=list)
    network_max_nodes: int = Field(default=36, ge=16, le=60)
    persona: Literal["hr", "candidate"] = "hr"


class EstimateJDRequest(BaseModel):
    title: str = ""
    jd_text: str = ""
    city: str = ""
    company_type: str = "unknown"
    site: str = "market_blend"
    work_mode: str = "unknown"
    is_net: bool = False
    offered_salary_m: float | None = Field(default=None, ge=0.0, le=500.0)
    persona: Literal["hr", "candidate"] = "hr"


class EstimateSkillsRequest(BaseModel):
    role_group: str = "backend"
    level_norm: str = "junior"
    exp_min_years: float | None = Field(default=2.0, ge=0.0, le=35.0)
    city: str = "Hồ Chí Minh"
    skills: list[str] = Field(default_factory=list)
    extra_skills_text: str = ""
    work_mode: str = "onsite"
    company_type: str = "unknown"
    site: str = "market_blend"
    is_net: bool = False
    offered_salary_m: float | None = Field(default=None, ge=0.0, le=500.0)
    persona: Literal["hr", "candidate"] = "hr"


def create_app(root: Path | None = None) -> FastAPI:
    base_root = Path(root) if root is not None else ROOT
    web_dir = base_root / "web"

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        bundle = load_task6_data(base_root)
        pred_status = load_salary_predictor(base_root / "outputs" / "task5" / "models" / "salary_model_bundle.joblib")
        hot_skills = build_hot_skills_df(bundle.feature_importance)
        app.state.bundle = bundle
        app.state.pred_status = pred_status
        app.state.hot_skills = hot_skills
        yield

    app = FastAPI(
        title="Vietnam IT Labor Market Monitor — Nhóm 10 (Task 6)",
        version="2.0.0",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    if web_dir.exists():
        app.mount("/static", StaticFiles(directory=str(web_dir)), name="static")

    def _get_state() -> tuple[Task6DataBundle, PredictorLoadStatus, pd.DataFrame]:
        if not hasattr(app.state, "bundle"):
            app.state.bundle = load_task6_data(base_root)
            app.state.pred_status = load_salary_predictor(base_root / "outputs" / "task5" / "models" / "salary_model_bundle.joblib")
            app.state.hot_skills = build_hot_skills_df(app.state.bundle.feature_importance)
        return app.state.bundle, app.state.pred_status, app.state.hot_skills

    @app.get("/", include_in_schema=False)
    def serve_index() -> FileResponse:
        idx = web_dir / "index.html"
        if not idx.exists():
            raise HTTPException(status_code=404, detail="Không tìm thấy giao diện web/index.html")
        return FileResponse(idx, headers={"Cache-Control": "no-cache"})

    @app.get("/api/health")
    def api_health() -> dict[str, Any]:
        bundle, pred_status, _ = _get_state()
        return {
            "status": "ok",
            "stateless_ram": True,
            "model_ready": pred_status.available,
            "model_error": pred_status.error_message if not pred_status.available else "",
            "model_name": bundle.model_card.get("model_name", "Tier 4b: Blended Ensemble + OOF-CQR"),
            "n_demand_valid_it": int(bundle.summary_json.get("data_integrity", {}).get("n_demand_valid_it", 2686)),
            "n_salary_oof": int(len(bundle.salary_oof)),
        }

    @app.get("/api/meta")
    def api_meta() -> dict[str, Any]:
        bundle, pred_status, hot_skills = _get_state()
        all_roles = sorted(
            [r for r in bundle.demand_cube["role_group"].dropna().unique().tolist() if r in ROLE_VN],
            key=lambda x: ROLE_VN.get(x, x),
        )
        all_levels = [lv for lv in LEVEL_ORDER if lv in bundle.demand_cube["level_norm"].unique()]
        sites_list = ["itviec", "vietnamworks", "careerviet", "topdev"]
        selectable_skills = [
            {"id": sid, "label": skill_label(sid), "display": disp}
            for sid, disp in get_selectable_skills(pred_status.predictor if pred_status.available else None)
        ]
        skill_cats = sorted(hot_skills["category_vn"].unique().tolist())

        return {
            "roles": [{"id": r, "label": ROLE_VN.get(r, r)} for r in all_roles],
            "levels": [{"id": lv, "label": LEVEL_VN.get(lv, lv)} for lv in all_levels],
            "cities": [{"id": c, "label": c} for c in CITY3_ORDER],
            "company_types": [
                {
                    "id": ct,
                    "label": COMPANY_TYPE_VN.get(ct, ct),
                    "is_main": ct in COMPANY_TYPES_MAIN,
                }
                for ct in COMPANY_TYPES_ALL
            ],
            "sites": [{"id": s, "label": SITE_VN.get(s, s)} for s in sites_list],
            "estimator_sites": [
                {"id": s, "label": SITE_VN.get(s, s)}
                for s in ["market_blend", "itviec", "vietnamworks", "careerviet", "topdev"]
            ],
            "work_modes": [{"id": k, "label": v} for k, v in WORK_MODE_VN.items()],
            "skill_categories": skill_cats,
            "selectable_skills": selectable_skills,
            "sample_jds": SAMPLE_JDS,
            "model_ready": pred_status.available,
            "model_card": bundle.model_card,
            "data_integrity": bundle.summary_json.get("data_integrity", {}),
        }

    @app.post("/api/dashboard")
    def api_dashboard(req: DashboardFilterRequest) -> dict[str, Any]:
        bundle, pred_status, hot_skills = _get_state()
        predictor = pred_status.predictor if pred_status.available else None
        active_sites = req.sites or ["itviec", "vietnamworks", "careerviet", "topdev"]

        # 1. Filtered core tables
        cube_f = filter_demand_cube(bundle.demand_cube, roles=req.roles, levels=req.levels, cities=req.cities)
        sal_f = filter_salary_oof(bundle.salary_oof, roles=req.roles, levels=req.levels, cities=req.cities, sites=active_sites)
        ts_df = filter_time_series(
            bundle.daily_weekly_series,
            granularity=req.granularity,
            selected_sites=active_sites,
            only_core_7w=req.only_core_7w,
        )

        # 2. Trends & Forecast synchronized with roles
        is_10w = req.panel_mode == "10w"
        trend_df = build_role_trend_df(
            bundle.panel_10w if is_10w else bundle.hot_cold_7w,
            is_10w=is_10w,
            selected_roles=req.roles,
            only_selected=req.only_selected_roles_trend,
        )
        forecast_df = build_forecast_df(
            bundle.forecast_next_week,
            panel_scope=req.forecast_scope,
            selected_roles=req.roles,
        )

        # 3. Geography
        city_df = summarize_city_distribution(cube_f)
        demand_piv = (
            cube_f.pivot_table(index="role_vn", columns="city3", values="n_jobs_public", aggfunc="sum")
            if not cube_f.empty
            else pd.DataFrame()
        )
        if not demand_piv.empty:
            cols_c = [c for c in CITY3_ORDER if c in demand_piv.columns]
            demand_piv = demand_piv.reindex(columns=cols_c)
            row_ord = demand_piv.sum(axis=1).sort_values(ascending=True).index.tolist()
            demand_piv = demand_piv.reindex(index=row_ord)

        # 4. Skills & HR Scarcity Index
        scarcity_all = build_skill_scarcity_df(
            hot_skills,
            demand_cube=bundle.demand_cube,
            hot_cold_7w=bundle.hot_cold_7w,
            selected_roles=req.roles,
            selected_levels=req.levels,
            selected_cities=req.cities,
            raw_job_skills=bundle.raw_job_skills,
        )
        scarcity_f = (
            scarcity_all[scarcity_all["category_vn"].isin(req.skill_categories)].copy()
            if req.skill_categories
            else scarcity_all.copy()
        )

        # Hot skills sorted according to skill_sort (prioritizing selected_roles when present)
        if req.skill_sort == "ridge_pct_effect":
            hot_ranked = scarcity_f.sort_values(
                (["in_selected_role", "ridge_pct_effect"] if req.roles else ["ridge_pct_effect"]),
                ascending=[False, False] if req.roles else [False],
            ).head(req.skill_top_n)
        elif req.skill_sort == "mean_abs_shap_log":
            hot_ranked = scarcity_f.sort_values(
                (["in_selected_role", "mean_abs_shap_log"] if req.roles else ["mean_abs_shap_log"]),
                ascending=[False, False] if req.roles else [False],
            ).head(req.skill_top_n)
        else:
            hot_ranked = scarcity_f.head(req.skill_top_n)

        nodes_df, edges_df, net_mode = build_skill_network_data(
            scarcity_f if req.skill_categories else hot_skills,
            raw_job_skills=bundle.raw_job_skills,
            max_nodes=req.network_max_nodes,
        )

        # 5. Salary
        med_mat, cnt_mat = build_salary_heatmap_matrix(sal_f, value_col="salary_mid_m", min_cell_count=5)
        box_level = _compute_box_stats(sal_f, "level_vn")
        box_city = _compute_box_stats(sal_f, "city3")

        # 6. Company Drill-down
        drilldown = build_company_drilldown(
            bundle=bundle,
            predictor=predictor,
            selected_company_types=req.company_types,
            selected_roles=req.roles,
            selected_levels=req.levels,
            selected_cities=req.cities,
        )
        comp_df = drilldown["summary_df"]

        # Reference lines for company_types on salary distribution charts
        company_ref_lines = []
        if req.company_types:
            for ct in req.company_types:
                sub_c = comp_df[comp_df["subgroup"] == ct]
                if not sub_c.empty and not bool(sub_c.iloc[0]["sample_suppressed"]):
                    company_ref_lines.append({
                        "company_type": ct,
                        "label": COMPANY_TYPE_VN.get(ct, ct),
                        "median_m": _safe_num(sub_c.iloc[0]["median_actual_m"], 1),
                        "source": "OOF thực tế",
                    })
                else:
                    cf_match = [r for r in drilldown["counterfactual_rows"] if r["company_type"] == ct]
                    if cf_match:
                        company_ref_lines.append({
                            "company_type": ct,
                            "label": f"{COMPANY_TYPE_VN.get(ct, ct)} (mô hình)",
                            "median_m": _safe_num(cf_match[0]["p50_m"], 1),
                            "source": "Ước lượng mô hình",
                        })

        # KPIs
        total_valid = int(bundle.summary_json.get("data_integrity", {}).get("n_demand_valid_it", 2686))
        visible_jobs = int(cube_f["n_jobs_public"].fillna(0).sum())
        suppressed_cells = int(cube_f["suppress_lt5"].astype(bool).sum())
        med_sal = _safe_num(sal_f["salary_mid_m"].median(), 1) if not sal_f.empty else None
        market_med = float(bundle.summary_json.get("task5a_target_stats", {}).get("raw_median_m", 35.0))
        bottleneck_count = int((scarcity_f["quadrant_code"] == "bottleneck").sum())

        # Active filter summary
        filter_tags = []
        if req.roles:
            filter_tags.append(f"Vị trí: {', '.join(ROLE_VN.get(r, r) for r in req.roles[:3])}{'…' if len(req.roles) > 3 else ''}")
        if req.levels:
            filter_tags.append(f"Cấp bậc: {', '.join(LEVEL_VN.get(lv, lv) for lv in req.levels[:3])}")
        if req.cities:
            filter_tags.append(f"Khu vực: {', '.join(req.cities[:2])}")
        if req.company_types:
            filter_tags.append(f"Loại công ty: {', '.join(COMPANY_TYPE_VN.get(c, c) for c in req.company_types[:2])}")
        if len(active_sites) < 4:
            filter_tags.append(f"Nền tảng: {', '.join(SITE_VN.get(s, s) for s in active_sites)}")

        # Build serializable payloads
        ts_payload = {
            "dates": ts_df["period_start"].astype(str).tolist(),
            "regimes": ts_df["regime"].astype(str).tolist() if "regime" in ts_df.columns else [],
            "sites": {
                s: [int(v) for v in ts_df[s].fillna(0).tolist()]
                for s in active_sites
                if s in ts_df.columns
            },
            "total": [int(v) for v in ts_df["total_selected"].fillna(0).tolist()],
            "n_periods": int(len(ts_df)),
            "takeaway": takeaway_weekly_source(ts_df, active_sites, req.only_core_7w, req.granularity, req.persona),
        }

        if is_10w:
            hc_rows = [
                {
                    "role_group": str(r["role_group"]),
                    "role_vn": str(r["role_vn"]),
                    "pct_change": _safe_num(r["w12_10w_pct_change_wk"], 2),
                    "irr": _safe_num(r["w12_10w_irr"], 3),
                    "q_bh": _safe_num(r["w12_10w_q_bh_glm"], 4),
                    "n_jobs": _safe_int(r["n_10w_2site"]),
                    "is_focused": bool(r["is_focused"]),
                    "significant": bool(float(r["w12_10w_q_bh_glm"]) < 0.05),
                }
                for _, r in trend_df.iterrows()
            ]
        else:
            hc_rows = [
                {
                    "role_group": str(r["role_group"]),
                    "role_vn": str(r["role_vn"]),
                    "irr": _safe_num(r["irr_per_week"], 3),
                    "ci_low": _safe_num(r["irr_ci_low"], 3),
                    "ci_high": _safe_num(r["irr_ci_high"], 3),
                    "pct_change": _safe_num(r["pct_change_per_week"], 2),
                    "q_bh": _safe_num(r["q_bh_glm"], 4),
                    "verdict": str(r["verdict"]),
                    "n_jobs": _safe_int(r["n_7w"]),
                    "is_focused": bool(r["is_focused"]),
                }
                for _, r in trend_df.iterrows()
            ]

        forecast_rows = [
            {
                "series": str(r["series"]),
                "series_vn": str(r["series_vn"]),
                "forecast_week": str(r["forecast_week"]),
                "last_observed": _safe_num(r["last_observed_week_jobs"], 1),
                "point": _safe_num(r["forecast_point_jobs"], 1),
                "pi80_low": _safe_num(r["pi80_low"], 1),
                "pi80_high": _safe_num(r["pi80_high"], 1),
                "delta_pct": _safe_num(r["delta_pct"], 1),
                "model": str(r["selected_model"]),
                "is_total": bool(r["is_total"]),
                "is_focused": bool(r["is_focused"]),
            }
            for _, r in forecast_df.iterrows()
        ]

        # Demand heatmap matrix
        demand_hm_rows = demand_piv.index.tolist() if not demand_piv.empty else []
        demand_hm_cols = demand_piv.columns.tolist() if not demand_piv.empty else []
        demand_hm_cells = []
        for yi, rname in enumerate(demand_hm_rows):
            for xi, cname in enumerate(demand_hm_cols):
                v = demand_piv.iloc[yi, xi]
                demand_hm_cells.append([xi, yi, None if pd.isna(v) or float(v) == 0 else int(v)])

        # Salary heatmap matrix
        sal_hm_rows = med_mat.index.tolist() if not med_mat.empty else []
        sal_hm_cols = med_mat.columns.tolist() if not med_mat.empty else []
        sal_hm_cells = []
        for yi in range(len(sal_hm_rows)):
            for xi in range(len(sal_hm_cols)):
                v = med_mat.iloc[yi, xi]
                n = int(cnt_mat.iloc[yi, xi])
                sal_hm_cells.append([xi, yi, None if pd.isna(v) else round(float(v), 1), n])

        # Role x Company TE matrix
        te_df = drilldown["role_company_te_df"]
        te_roles = sorted(te_df["role_vn"].unique().tolist()) if not te_df.empty else []
        te_cts_present = [ct for ct in COMPANY_TYPES_MAIN if not te_df.empty and ct in set(te_df["company_type"])]
        te_ct_labels = [COMPANY_TYPE_VN.get(ct, ct) for ct in te_cts_present]
        te_cells = []
        if not te_df.empty:
            piv_te = te_df.pivot_table(index="role_vn", columns="company_type", values="te_salary_m", aggfunc="mean")
            for yi, rname in enumerate(te_roles):
                for xi, ct in enumerate(te_cts_present):
                    val = piv_te.loc[rname, ct] if (rname in piv_te.index and ct in piv_te.columns) else np.nan
                    te_cells.append([xi, yi, None if pd.isna(val) else round(float(val), 1)])

        # Scarcity scatter points (top 75 skills by scarcity/demand + all in_selected_role so chart is crisp)
        sc_plot = scarcity_f.copy()
        if len(sc_plot) > 70:
            keep_mask = sc_plot["in_selected_role"] | sc_plot.index.isin(sc_plot.head(55).index) | sc_plot.index.isin(
                sc_plot.sort_values("demand_index", ascending=False).head(25).index
            )
            sc_plot = sc_plot[keep_mask]

        scarcity_points = [
            {
                "skill_id": str(r["skill_id"]),
                "skill_name": str(r["skill_name"]),
                "category_vn": str(r["category_vn"]),
                "demand_index": _safe_num(r["demand_index"], 1),
                "scarcity_index": _safe_num(r["scarcity_index"], 1),
                "salary_premium_score": _safe_num(r["salary_premium_score"], 1),
                "importance_score": _safe_num(r["importance_score"], 1),
                "ridge_pct_effect": _safe_num(r["ridge_pct_effect"], 2),
                "mean_abs_shap_log": _safe_num(r["mean_abs_shap_log"], 5),
                "quadrant_code": str(r["quadrant_code"]),
                "quadrant_vn": str(r["quadrant_vn"]),
                "budget_pressure": str(r["budget_pressure"]),
                "hr_action_hint": str(r["hr_action_hint"]),
                "related_roles_vn": str(r["related_roles_vn"]),
                "in_selected_role": bool(r["in_selected_role"]),
            }
            for _, r in sc_plot.iterrows()
        ]

        scarcity_top_table = [
            {
                "skill_id": str(r["skill_id"]),
                "skill_name": str(r["skill_name"]),
                "category_vn": str(r["category_vn"]),
                "scarcity_index": _safe_num(r["scarcity_index"], 1),
                "demand_index": _safe_num(r["demand_index"], 1),
                "ridge_pct_effect": _safe_num(r["ridge_pct_effect"], 2),
                "mean_abs_shap_log": _safe_num(r["mean_abs_shap_log"], 5),
                "quadrant_vn": str(r["quadrant_vn"]),
                "quadrant_code": str(r["quadrant_code"]),
                "budget_pressure": str(r["budget_pressure"]),
                "related_roles_vn": str(r["related_roles_vn"]),
                "hr_action_hint": str(r["hr_action_hint"]),
                "in_selected_role": bool(r["in_selected_role"]),
            }
            for _, r in scarcity_f.head(18).iterrows()
        ]

        comp_summary_rows = [
            {
                "company_type": str(r["subgroup"]),
                "company_type_vn": str(r["company_type_vn"]),
                "n": _safe_int(r["n"]),
                "sample_suppressed": bool(r["sample_suppressed"]),
                "median_actual_m": _safe_num(r["median_actual_m"], 1),
                "median_pred_p50_m": _safe_num(r["median_pred_p50_m"], 1),
                "delta_vs_market_m": _safe_num(r["delta_vs_market_m"], 1),
                "mae_m": _safe_num(r["mae_m"], 2),
                "mdae_m": _safe_num(r["mdae_m"], 2),
                "mape_pct": _safe_num(r["mape_pct"], 1),
                "coverage_80_pct": _safe_num(r["coverage_80_pct"], 1),
                "mean_width_m": _safe_num(r["mean_width_m"], 1),
                "ridge_pct_effect": _safe_num(r["ridge_pct_effect"], 2),
                "mean_abs_shap_log": _safe_num(r["mean_abs_shap_log"], 5),
                "is_focused": bool(r["is_focused"]),
                "profile_note": str(r["profile_note"]),
            }
            for _, r in comp_df.iterrows()
        ]

        return {
            "persona": req.persona,
            "kpis": {
                "total_valid_it": total_valid,
                "visible_jobs": visible_jobs,
                "suppressed_cells": suppressed_cells,
                "salary_count": int(len(sal_f)),
                "median_salary_m": med_sal,
                "market_median_m": market_med,
                "bottleneck_skills_count": bottleneck_count,
                "company_ref_lines": company_ref_lines,
                "active_filters": filter_tags,
            },
            "trends": {
                "weekly_source": ts_payload,
                "hot_cold": {
                    "panel_mode": req.panel_mode,
                    "has_role_focus": bool(req.roles),
                    "rows": hc_rows,
                    "takeaway": takeaway_hot_cold(trend_df, is_10w, req.roles, req.persona),
                },
                "forecast": {
                    "panel_scope": req.forecast_scope,
                    "rows": forecast_rows,
                    "takeaway": takeaway_forecast(forecast_df, req.forecast_scope, req.roles, req.persona),
                },
            },
            "geography": {
                "city_distribution": {
                    "rows": [
                        {
                            "city3": str(r["city3"]),
                            "public_jobs": int(r["public_jobs"]),
                            "visible_cells": int(r["visible_cells"]),
                            "suppressed_cells": int(r["suppressed_cells"]),
                        }
                        for _, r in city_df.iterrows()
                    ],
                    "takeaway": takeaway_city_dist(city_df, req.cities, req.persona),
                },
                "demand_heatmap": {
                    "rows": demand_hm_rows,
                    "cols": demand_hm_cols,
                    "cells": demand_hm_cells,
                    "takeaway": takeaway_demand_heatmap(cube_f, req.roles, req.cities, req.persona),
                },
                "cube_table": [
                    {
                        "role_vn": str(r["role_vn"]),
                        "level_vn": str(r["level_vn"]),
                        "city3": str(r["city3"]),
                        "n_jobs_display": str(r["n_jobs_display"]),
                        "share_pct": str(r["share_total_pct_display"]),
                        "lq_hanoi": _safe_num(r["lq_hanoi"], 2),
                        "lq_hcm": _safe_num(r["lq_hcm"], 2),
                        "lq_danang": _safe_num(r["lq_danang"], 2),
                    }
                    for _, r in cube_f.head(80).iterrows()
                ],
            },
            "skills": {
                "hot_skills": {
                    "sort_by": req.skill_sort,
                    "rows": [
                        {
                            "skill_id": str(r["skill_id"]),
                            "skill_name": str(r["skill_name"]),
                            "category_vn": str(r["category_vn"]),
                            "mean_abs_shap_log": _safe_num(r["mean_abs_shap_log"], 5),
                            "ridge_pct_effect": _safe_num(r["ridge_pct_effect"], 2),
                            "scarcity_index": _safe_num(r["scarcity_index"], 1),
                            "direction_label": str(r["direction_label"]),
                            "in_selected_role": bool(r["in_selected_role"]),
                        }
                        for _, r in hot_ranked.iterrows()
                    ],
                    "takeaway": takeaway_hot_skills(hot_ranked, req.skill_sort, req.roles, req.persona),
                },
                "scarcity": {
                    "points": scarcity_points,
                    "top_table": scarcity_top_table,
                    "quadrant_counts": {
                        "bottleneck": int((scarcity_f["quadrant_code"] == "bottleneck").sum()),
                        "niche_scarce": int((scarcity_f["quadrant_code"] == "niche_scarce").sum()),
                        "core_supply": int((scarcity_f["quadrant_code"] == "core_supply").sum()),
                        "auxiliary": int((scarcity_f["quadrant_code"] == "auxiliary").sum()),
                    },
                    "takeaway": takeaway_skill_scarcity(scarcity_f, req.roles, req.persona),
                },
                "network": {
                    "source_mode": net_mode,
                    "nodes": [
                        {
                            "id": str(r["skill_id"]),
                            "name": str(r["skill_name"]),
                            "category": str(r["category_vn"]),
                            "x": _safe_num(r["x"], 4),
                            "y": _safe_num(r["y"], 4),
                            "degree": int(r["degree"]),
                            "weight": _safe_num(r["weight"], 2),
                            "ridge_pct": _safe_num(r["ridge_pct"], 2),
                        }
                        for _, r in nodes_df.iterrows()
                    ],
                    "edges": [
                        {
                            "source": str(r["source"]),
                            "target": str(r["target"]),
                            "weight": _safe_num(r["weight"], 3),
                        }
                        for _, r in edges_df.iterrows()
                    ],
                    "takeaway": takeaway_skill_network(nodes_df, edges_df, req.persona),
                },
            },
            "salary": {
                "heatmap": {
                    "rows": sal_hm_rows,
                    "cols": sal_hm_cols,
                    "cells": sal_hm_cells,
                    "takeaway": takeaway_salary_heatmap(med_mat, cnt_mat, sal_f, req.roles, req.persona),
                },
                "box_level": {
                    "rows": box_level,
                    "takeaway": takeaway_salary_box(sal_f, "level_vn", req.persona),
                },
                "box_city": {
                    "rows": box_city,
                    "takeaway": takeaway_salary_box(sal_f, "city3", req.persona),
                },
                "company_ref_lines": company_ref_lines,
                "sample_rows": [
                    {
                        "site_vn": str(r["site_vn"]),
                        "role_vn": str(r["role_vn"]),
                        "level_vn": str(r["level_vn"]),
                        "city3": str(r["city3"]),
                        "salary_mid_m": _safe_num(r["salary_mid_m"], 1),
                        "pred_p10_m": _safe_num(r["pred_p10_m"], 1),
                        "pred_p50_m": _safe_num(r["pred_p50_m"], 1),
                        "pred_p90_m": _safe_num(r["pred_p90_m"], 1),
                    }
                    for _, r in sal_f.head(60).iterrows()
                ],
            },
            "company": {
                "market_median_m": market_med,
                "summary": comp_summary_rows,
                "comparison_takeaway": takeaway_company_comparison(comp_df, req.company_types, req.persona),
                "role_company_matrix": {
                    "roles": te_roles,
                    "company_types": te_cts_present,
                    "company_type_labels": te_ct_labels,
                    "cells": te_cells,
                },
                "counterfactual": {
                    "context": drilldown["counterfactual_context"],
                    "rows": drilldown["counterfactual_rows"],
                    "takeaway": takeaway_company_drilldown(drilldown, req.company_types, req.persona),
                },
            },
        }

    @app.post("/api/estimate/jd")
    def api_estimate_jd(req: EstimateJDRequest) -> dict[str, Any]:
        _, pred_status, hot_skills = _get_state()
        if not pred_status.available:
            raise HTTPException(status_code=503, detail=pred_status.error_message)
        if not (req.jd_text.strip() or req.title.strip()):
            raise HTTPException(status_code=422, detail="Vui lòng nhập tiêu đề hoặc nội dung JD.")

        offered = req.offered_salary_m if (req.offered_salary_m is not None and req.offered_salary_m > 0) else None
        res = run_task6b_jd_analysis(
            predictor=pred_status.predictor,
            jd_text=req.jd_text,
            title=req.title,
            city=req.city,
            work_mode=req.work_mode,
            company_type=req.company_type,
            site=req.site,
            is_net=req.is_net,
            offered_salary_m=offered,
            hot_skills_df=hot_skills,
        )
        res["offered_salary_m"] = offered
        res["inferred_display"] = {
            "role_vn": ROLE_VN.get(res["prediction"]["inferred_inputs"]["role_group"], res["prediction"]["inferred_inputs"]["role_group"]),
            "level_vn": LEVEL_VN.get(res["prediction"]["inferred_inputs"]["level_norm"], res["prediction"]["inferred_inputs"]["level_norm"]),
            "work_mode_vn": WORK_MODE_VN.get(res["prediction"]["inferred_inputs"]["work_mode_clean"], res["prediction"]["inferred_inputs"]["work_mode_clean"]),
            "company_type_vn": COMPANY_TYPE_VN.get(req.company_type, req.company_type),
        }
        res["takeaways"] = {
            "interval": takeaway_estimator_interval(res["prediction"], res["over_demanding"], offered, req.persona),
            "shap": takeaway_estimator_shap(res["prediction"], res["skill_gap"], req.persona),
        }
        return res

    @app.post("/api/estimate/skills")
    def api_estimate_skills(req: EstimateSkillsRequest) -> dict[str, Any]:
        _, pred_status, hot_skills = _get_state()
        if not pred_status.available:
            raise HTTPException(status_code=503, detail=pred_status.error_message)

        combined = list(req.skills) + [x.strip() for x in req.extra_skills_text.split(",") if x.strip()]
        offered = req.offered_salary_m if (req.offered_salary_m is not None and req.offered_salary_m > 0) else None
        res = run_task6b_skills_analysis(
            predictor=pred_status.predictor,
            role_group=req.role_group,
            level_norm=req.level_norm,
            exp_min_years=req.exp_min_years,
            city=req.city,
            skills=combined,
            work_mode=req.work_mode,
            company_type=req.company_type,
            site=req.site,
            is_net=req.is_net,
            offered_salary_m=offered,
            hot_skills_df=hot_skills,
        )
        res["offered_salary_m"] = offered
        res["inferred_display"] = {
            "role_vn": ROLE_VN.get(res["prediction"]["inferred_inputs"]["role_group"], res["prediction"]["inferred_inputs"]["role_group"]),
            "level_vn": LEVEL_VN.get(res["prediction"]["inferred_inputs"]["level_norm"], res["prediction"]["inferred_inputs"]["level_norm"]),
            "work_mode_vn": WORK_MODE_VN.get(res["prediction"]["inferred_inputs"]["work_mode_clean"], res["prediction"]["inferred_inputs"]["work_mode_clean"]),
            "company_type_vn": COMPANY_TYPE_VN.get(req.company_type, req.company_type),
        }
        res["takeaways"] = {
            "interval": takeaway_estimator_interval(res["prediction"], res["over_demanding"], offered, req.persona),
            "shap": takeaway_estimator_shap(res["prediction"], res["skill_gap"], req.persona),
        }
        return res

    return app


app = create_app()
