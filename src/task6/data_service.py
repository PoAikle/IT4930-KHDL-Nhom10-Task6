"""Data loading, global filter synchronization, and company drill-down helpers for Task 6."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.task5.config import (
    CITY3_ORDER,
    COMPANY_TYPE_VN,
    LEVEL_ORDER,
    LEVEL_VN,
    PATHS,
    ROLE_VN,
    SITE_VN,
)

# Synchronized 7-week regime labels in 5b_2_daily_and_weekly_series.csv
CORE_7W_REGIMES: frozenset[str] = frozenset({"core_7w_sync", "core_7w"})

COMPANY_TYPES_MAIN: list[str] = [
    "product",
    "outsourcing",
    "startup",
    "bank_fintech",
    "headhunt",
    "non_it",
]

COMPANY_TYPES_ALL: list[str] = COMPANY_TYPES_MAIN + ["unknown"]

COMPANY_TYPE_PROFILES: dict[str, str] = {
    "product": "Ưu tiên kỹ sư chiều sâu hệ thống, sản phẩm dài hạn; mặt bằng lương cao nhưng dải phân tán rộng (width ~45 tr).",
    "outsourcing": "Tuyển đều đa vị trí và dự án khách hàng; mức lương tiệm cận nhóm Product, đề cao ngoại ngữ và khả năng bàn giao nhanh.",
    "startup": "Mẫu công khai lương Wave 1 <5 tin nên ẩn thống kê OOF theo quy ước bảo mật; dùng ước lượng mô hình & mục tiêu vai trò để tham chiếu.",
    "bank_fintech": "Mặt bằng lương ổn định cao (~37.5 tr), sai số dự báo thấp hơn Product/Outsourcing nhờ khung bậc lương chuẩn hóa và yêu cầu nghiệp vụ tài chính/bảo mật.",
    "headhunt": "Tập trung các vị trí senior/đặc thù khó tuyển nên trung vị thực tế cao nhất (~42.5 tr) nhưng sai số & biên độ rộng nhất thị trường.",
    "non_it": "Doanh nghiệp ngoài ngành IT tuyển đội công nghệ nội bộ; mặt bằng lương thấp hơn (~28.8 tr) nhưng độ ổn định và khả năng dự báo cao nhất.",
    "unknown": "Nhóm tin ẩn danh hoặc chưa đủ thông tin phân loại doanh nghiệp; tập trung nhiều ở phân khúc phổ thông (~20.0 tr).",
}


@dataclass(frozen=True)
class Task6DataBundle:
    """Container for precomputed Task 5 public outputs and optional Task 3/4 files."""

    demand_cube: pd.DataFrame
    daily_weekly_series: pd.DataFrame
    hot_cold_7w: pd.DataFrame
    panel_10w: pd.DataFrame
    forecast_backtest: pd.DataFrame
    forecast_next_week: pd.DataFrame
    salary_oof: pd.DataFrame
    subgroup_audit: pd.DataFrame
    feature_importance: pd.DataFrame
    model_comparison: pd.DataFrame
    case_studies: pd.DataFrame
    summary_json: dict[str, Any]
    model_card: dict[str, Any]
    has_raw_task3_skills: bool
    has_raw_task4a_company: bool
    raw_job_skills: pd.DataFrame | None = None
    raw_skill_dict: pd.DataFrame | None = None
    raw_company_table: pd.DataFrame | None = None


def _read_csv_safe(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Không tìm thấy bảng dữ liệu bắt buộc: {path}")
    return pd.read_csv(path)


def _read_json_safe(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def load_task6_data(root: Path | None = None) -> Task6DataBundle:
    """Load all non-PII Task 5 tables and auto-detect optional Task 3/4 files."""
    base_root = Path(root) if root is not None else PATHS.root
    tables_dir = base_root / "outputs" / "task5" / "tables"
    out_dir = base_root / "outputs" / "task5"
    models_dir = out_dir / "models"

    demand_cube = _read_csv_safe(tables_dir / "5b_1_demand_cube_role_level_city.csv")
    if "level_vn" not in demand_cube.columns:
        demand_cube["level_vn"] = demand_cube["level_norm"].map(lambda x: LEVEL_VN.get(str(x), str(x)))

    daily_weekly_series = _read_csv_safe(tables_dir / "5b_2_daily_and_weekly_series.csv")
    daily_weekly_series["period_start_dt"] = pd.to_datetime(daily_weekly_series["period_start"], errors="coerce")

    hot_cold_7w = _read_csv_safe(tables_dir / "5b_3_hot_cold_signals_weekly.csv")
    panel_10w = _read_csv_safe(tables_dir / "5b_4_wave12_10week_sensitivity.csv")
    forecast_backtest = _read_csv_safe(tables_dir / "5b_5_forecast_1week_backtest.csv")
    forecast_next_week = _read_csv_safe(tables_dir / "5b_6_forecast_next_week.csv")

    salary_oof = _read_csv_safe(tables_dir / "5a_7_oof_predictions_public.csv")
    salary_oof["role_vn"] = salary_oof["role_group"].map(lambda x: ROLE_VN.get(str(x), str(x)))
    salary_oof["level_vn"] = salary_oof["level_norm"].map(lambda x: LEVEL_VN.get(str(x), str(x)))
    salary_oof["site_vn"] = salary_oof["site"].map(lambda x: SITE_VN.get(str(x), str(x)))

    subgroup_audit = _read_csv_safe(tables_dir / "5a_3_subgroup_error_audit.csv")
    feature_importance = _read_csv_safe(tables_dir / "5a_6_feature_importance_and_linear_coefs.csv")
    model_comparison = _read_csv_safe(tables_dir / "5a_1_model_comparison_cv.csv")
    case_studies = _read_csv_safe(tables_dir / "5a_8_case_studies_explainability.csv")

    summary_json = _read_json_safe(out_dir / "summary_task5.json")
    model_card = _read_json_safe(models_dir / "model_card.json")

    raw_skills_path = base_root / "data" / "raw_group" / "task4b_cross_analysis" / "skills_rerun_job_skills.csv"
    raw_skill_dict_path = base_root / "data" / "raw_group" / "task4b_cross_analysis" / "skills_rerun_skill_dict.csv"
    raw_company_path = base_root / "data" / "raw_group" / "task4a_eda_company" / "4_company_type_chot.csv"

    raw_job_skills = pd.read_csv(raw_skills_path) if raw_skills_path.exists() else None
    raw_skill_dict = pd.read_csv(raw_skill_dict_path) if raw_skill_dict_path.exists() else None
    raw_company_table = pd.read_csv(raw_company_path) if raw_company_path.exists() else None

    return Task6DataBundle(
        demand_cube=demand_cube,
        daily_weekly_series=daily_weekly_series,
        hot_cold_7w=hot_cold_7w,
        panel_10w=panel_10w,
        forecast_backtest=forecast_backtest,
        forecast_next_week=forecast_next_week,
        salary_oof=salary_oof,
        subgroup_audit=subgroup_audit,
        feature_importance=feature_importance,
        model_comparison=model_comparison,
        case_studies=case_studies,
        summary_json=summary_json,
        model_card=model_card,
        has_raw_task3_skills=raw_job_skills is not None,
        has_raw_task4a_company=raw_company_table is not None,
        raw_job_skills=raw_job_skills,
        raw_skill_dict=raw_skill_dict,
        raw_company_table=raw_company_table,
    )


def filter_time_series(
    series_df: pd.DataFrame,
    granularity: str = "weekly",
    selected_sites: list[str] | None = None,
    only_core_7w: bool = True,
) -> pd.DataFrame:
    """Filter daily/weekly posting series across portals and the synchronized 7-week window."""
    df = series_df[series_df["granularity"] == granularity].copy()
    if only_core_7w and "regime" in df.columns:
        df = df[df["regime"].astype(str).isin(CORE_7W_REGIMES)]
    if "period_start_dt" in df.columns:
        df = df.sort_values("period_start_dt")
    else:
        df = df.sort_values("period_start")

    sites = [s for s in (selected_sites or ["itviec", "vietnamworks", "careerviet", "topdev"]) if s in df.columns]
    if sites:
        df["total_selected"] = df[sites].sum(axis=1)
    else:
        df["total_selected"] = 0
    return df.reset_index(drop=True)


def filter_demand_cube(
    cube: pd.DataFrame,
    roles: list[str] | None = None,
    levels: list[str] | None = None,
    cities: list[str] | None = None,
) -> pd.DataFrame:
    """Filter the 3D demand cube without exposing suppressed <5 raw counts."""
    df = cube.copy()
    if roles:
        df = df[df["role_group"].isin(roles)]
    if levels:
        df = df[df["level_norm"].isin(levels)]
    if cities:
        df = df[df["city3"].isin(cities)]
    return df


def filter_salary_oof(
    salary_oof: pd.DataFrame,
    roles: list[str] | None = None,
    levels: list[str] | None = None,
    cities: list[str] | None = None,
    sites: list[str] | None = None,
) -> pd.DataFrame:
    """Filter public OOF salary predictions across all directly available dimensions."""
    df = salary_oof.copy()
    if roles:
        df = df[df["role_group"].isin(roles)]
    if levels:
        df = df[df["level_norm"].isin(levels)]
    if cities:
        df = df[df["city3"].isin(cities)]
    if sites:
        df = df[df["site"].isin(sites)]
    return df


def build_role_trend_df(
    signals_df: pd.DataFrame,
    is_10w: bool = False,
    selected_roles: list[str] | None = None,
    only_selected: bool = False,
) -> pd.DataFrame:
    """Prepare 7w/10w role trend series with global-filter focus flags."""
    df = signals_df[signals_df["in_fdr_family"] == True].copy()  # noqa: E712
    sel_set = set(selected_roles or [])
    df["is_focused"] = df["role_group"].isin(sel_set) if sel_set else False
    if only_selected and sel_set:
        sub = df[df["is_focused"]]
        if not sub.empty:
            df = sub.copy()

    sort_col = "w12_10w_irr" if is_10w else "irr_per_week"
    return df.sort_values(sort_col, ascending=True).reset_index(drop=True)


def build_forecast_df(
    forecast_df: pd.DataFrame,
    panel_scope: str = "Post_Wave1_4Portals",
    selected_roles: list[str] | None = None,
) -> pd.DataFrame:
    """Prepare next-week forecast table with focus highlighting synchronized to selected_roles."""
    df = forecast_df[forecast_df["panel_scope"] == panel_scope].copy()
    if df.empty:
        return df

    sel_set = set(selected_roles or [])
    df["is_total"] = df["series"] == "TOTAL_MARKET"
    df["is_focused"] = df["series"].isin(sel_set) if sel_set else False
    df["delta_jobs"] = df["forecast_point_jobs"] - df["last_observed_week_jobs"]
    df["delta_pct"] = np.where(
        df["last_observed_week_jobs"] > 0,
        (df["delta_jobs"] / df["last_observed_week_jobs"]) * 100.0,
        0.0,
    )
    df["pi80_width"] = df["pi80_high"] - df["pi80_low"]

    # Keep TOTAL_MARKET at top, then focused roles, then sorted by point forecast descending
    df["_sort_rank"] = np.where(df["is_total"], 0, np.where(df["is_focused"], 1, 2))
    df = df.sort_values(["_sort_rank", "forecast_point_jobs"], ascending=[True, False]).drop(columns=["_sort_rank"])
    return df.reset_index(drop=True)


def summarize_city_distribution(cube_filtered: pd.DataFrame) -> pd.DataFrame:
    """Aggregate public job counts by city3 while tracking suppressed <5 cells."""
    if cube_filtered.empty:
        return pd.DataFrame(columns=["city3", "public_jobs", "visible_cells", "suppressed_cells"])
    grp = (
        cube_filtered.groupby("city3", as_index=False)
        .agg(
            public_jobs=("n_jobs_public", "sum"),
            visible_cells=("suppress_lt5", lambda s: int((~s.astype(bool)).sum())),
            suppressed_cells=("suppress_lt5", lambda s: int(s.astype(bool).sum())),
        )
    )
    order_map = {c: i for i, c in enumerate(CITY3_ORDER)}
    grp["_ord"] = grp["city3"].map(lambda c: order_map.get(c, 99))
    return grp.sort_values("_ord").drop(columns=["_ord"]).reset_index(drop=True)


def build_salary_heatmap_matrix(
    salary_df: pd.DataFrame,
    value_col: str = "salary_mid_m",
    min_cell_count: int = 5,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (median_matrix, count_matrix) for role_group x level_norm with <5 masking."""
    if salary_df.empty:
        return pd.DataFrame(), pd.DataFrame()

    piv_med = salary_df.pivot_table(
        index="role_vn",
        columns="level_norm",
        values=value_col,
        aggfunc="median",
    )
    piv_cnt = salary_df.pivot_table(
        index="role_vn",
        columns="level_norm",
        values=value_col,
        aggfunc="count",
    ).fillna(0).astype(int)

    cols = [lv for lv in LEVEL_ORDER if lv in piv_med.columns]
    piv_med = piv_med.reindex(columns=cols)
    piv_cnt = piv_cnt.reindex(columns=cols, fill_value=0)

    role_order = piv_cnt.sum(axis=1).sort_values(ascending=False).index.tolist()
    piv_med = piv_med.reindex(index=role_order)
    piv_cnt = piv_cnt.reindex(index=role_order)

    piv_med_masked = piv_med.where(piv_cnt >= min_cell_count, np.nan)
    piv_med_masked.columns = [LEVEL_VN.get(c, c) for c in piv_med_masked.columns]
    piv_cnt.columns = [LEVEL_VN.get(c, c) for c in piv_cnt.columns]
    return piv_med_masked, piv_cnt


def build_company_comparison_df(
    bundle: Task6DataBundle,
    include_startup_placeholder: bool = False,
    selected_company_types: list[str] | None = None,
) -> pd.DataFrame:
    """Combine Task 5a subgroup audit and linear/SHAP effects by company_type."""
    audit = bundle.subgroup_audit
    comp = audit[audit["dimension"] == "company_type"].copy()
    if comp.empty:
        return comp

    market_med = float(bundle.summary_json.get("task5a_target_stats", {}).get("raw_median_m", 35.0))
    comp["sample_suppressed"] = False

    if include_startup_placeholder and "startup" not in set(comp["subgroup"].astype(str)):
        startup_row = pd.DataFrame([{
            "subgroup": "startup",
            "dimension": "company_type",
            "n": np.nan,
            "median_actual_m": np.nan,
            "median_pred_p50_m": np.nan,
            "mae_m": np.nan,
            "mdae_m": np.nan,
            "mape_pct": np.nan,
            "coverage_80_pct": np.nan,
            "mean_width_m": np.nan,
            "sample_suppressed": True,
        }])
        comp = pd.concat([comp, startup_row], ignore_index=True)

    comp["company_type_vn"] = comp["subgroup"].map(lambda x: COMPANY_TYPE_VN.get(str(x), str(x)))

    fi = bundle.feature_importance
    comp_fi = fi[fi["feature"].str.startswith("company_type_")].copy()
    if not comp_fi.empty:
        comp_fi["subgroup"] = comp_fi["feature"].str.replace("company_type_", "", regex=False)
        comp = comp.merge(
            comp_fi[["subgroup", "mean_abs_shap_log", "shap_direction_corr", "ridge_std_coef_log"]],
            on="subgroup",
            how="left",
        )
    else:
        comp["mean_abs_shap_log"] = np.nan
        comp["shap_direction_corr"] = np.nan
        comp["ridge_std_coef_log"] = np.nan

    comp["ridge_pct_effect"] = (np.exp(comp["ridge_std_coef_log"].fillna(0.0)) - 1.0) * 100.0
    comp["delta_vs_market_m"] = comp["median_actual_m"] - market_med
    comp["profile_note"] = comp["subgroup"].map(lambda x: COMPANY_TYPE_PROFILES.get(str(x), ""))

    sel_set = set(selected_company_types or [])
    comp["is_focused"] = comp["subgroup"].isin(sel_set) if sel_set else False

    return comp.sort_values(
        ["sample_suppressed", "median_actual_m"],
        ascending=[True, False],
        na_position="last",
    ).reset_index(drop=True)


def extract_role_company_te_df(predictor: Any | None = None) -> pd.DataFrame:
    """Extract learned (role_group, company_type) smoothed salary encodings from Task 5 model bundle."""
    cols = ["role_group", "role_vn", "company_type", "company_type_vn", "te_log", "te_salary_m"]
    if predictor is None or not hasattr(predictor, "pipeline"):
        return pd.DataFrame(columns=cols)
    te_maps = getattr(predictor.pipeline, "te_maps_", {}) or {}
    pair_map = te_maps.get(("role_group", "company_type"), {})
    if not pair_map:
        return pd.DataFrame(columns=cols)

    rows = []
    for (rg, ct), log_val in pair_map.items():
        rows.append({
            "role_group": str(rg),
            "role_vn": ROLE_VN.get(str(rg), str(rg)),
            "company_type": str(ct),
            "company_type_vn": COMPANY_TYPE_VN.get(str(ct), str(ct)),
            "te_log": float(log_val),
            "te_salary_m": round(float(np.exp(float(log_val))), 2),
        })
    return pd.DataFrame(rows)


def build_company_drilldown(
    bundle: Task6DataBundle,
    predictor: Any | None = None,
    selected_company_types: list[str] | None = None,
    selected_roles: list[str] | None = None,
    selected_levels: list[str] | None = None,
    selected_cities: list[str] | None = None,
) -> dict[str, Any]:
    """Build full company-type drill-down: OOF audit, error/dispersion, role×company TE, and model counterfactual."""
    from src.task6.skill_analytics import ROLE_SKILL_BLUEPRINT

    comp_df = build_company_comparison_df(
        bundle,
        include_startup_placeholder=True,
        selected_company_types=selected_company_types,
    )
    market_med = float(bundle.summary_json.get("task5a_target_stats", {}).get("raw_median_m", 35.0))

    # Role x company_type learned encodings from Task 5 bundle
    te_df = extract_role_company_te_df(predictor)
    if not te_df.empty:
        if selected_roles:
            sub_te = te_df[te_df["role_group"].isin(selected_roles)]
            if not sub_te.empty:
                te_df = sub_te.copy()
        else:
            # Show top 10 most active roles for clean readability
            top_roles = (
                bundle.salary_oof["role_group"]
                .value_counts()
                .drop(labels=["other"], errors="ignore")
                .head(10)
                .index.tolist()
            )
            te_df = te_df[te_df["role_group"].isin(top_roles)].copy()

    # Counterfactual prediction across all 6 named company types for active filter profile
    rep_role = (selected_roles[0] if selected_roles else "backend")
    rep_level = (selected_levels[0] if selected_levels else "middle")
    rep_city = (selected_cities[0] if selected_cities else "Hồ Chí Minh")
    exp_map = {
        "intern": 0.0,
        "fresher": 0.5,
        "junior": 1.5,
        "middle": 3.0,
        "senior": 5.0,
        "lead": 7.0,
        "manager": 8.0,
        "director": 10.0,
        "unknown": 3.0,
    }
    rep_exp = exp_map.get(rep_level, 3.0)
    bp = ROLE_SKILL_BLUEPRINT.get(rep_role, ROLE_SKILL_BLUEPRINT["other"])
    rep_skills = list(bp["core"][:5]) + (list(bp["advanced"][:2]) if rep_level in ("senior", "lead", "manager", "director") else [])

    counterfactual_rows: list[dict[str, Any]] = []
    sel_ct_set = set(selected_company_types or [])
    if predictor is not None:
        raw_cf: list[dict[str, Any]] = []
        for ct in COMPANY_TYPES_MAIN:
            pred = predictor.predict_from_structured(
                role_group=rep_role,
                level_norm=rep_level,
                exp_min_years=rep_exp,
                city=rep_city,
                skills=rep_skills,
                work_mode="onsite",
                company_type=ct,
                site="market_blend",
            )
            raw_cf.append({
                "company_type": ct,
                "company_type_vn": COMPANY_TYPE_VN.get(ct, ct),
                "p10_m": round(float(pred["p10_m"]), 1),
                "p50_m": round(float(pred["p50_m"]), 1),
                "p90_m": round(float(pred["p90_m"]), 1),
                "width_m": round(float(pred["p90_m"] - pred["p10_m"]), 1),
                "is_focused": ct in sel_ct_set,
                "note_small_sample": ct == "startup",
            })
        mean_p50 = float(np.mean([r["p50_m"] for r in raw_cf])) if raw_cf else market_med
        for r in raw_cf:
            r["delta_vs_avg_m"] = round(r["p50_m"] - mean_p50, 1)
        counterfactual_rows = sorted(raw_cf, key=lambda x: x["p50_m"], reverse=True)

    return {
        "market_median_m": market_med,
        "summary_df": comp_df,
        "role_company_te_df": te_df.reset_index(drop=True),
        "counterfactual_rows": counterfactual_rows,
        "counterfactual_context": {
            "role_group": rep_role,
            "role_vn": ROLE_VN.get(rep_role, rep_role),
            "level_norm": rep_level,
            "level_vn": LEVEL_VN.get(rep_level, rep_level),
            "city3": rep_city,
            "exp_years": rep_exp,
            "skills": rep_skills,
        },
    }
