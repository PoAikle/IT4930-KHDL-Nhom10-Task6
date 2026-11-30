"""Data loading and aggregation helpers for Task 6 Dashboard (6a) & App (6b)."""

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

    # Optional enrichment if Task 3/4 files exist locally under data/raw_group/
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

    # Sort roles by overall job count descending
    role_order = piv_cnt.sum(axis=1).sort_values(ascending=False).index.tolist()
    piv_med = piv_med.reindex(index=role_order)
    piv_cnt = piv_cnt.reindex(index=role_order)

    # Mask cells with count < min_cell_count for privacy & statistical reliability
    piv_med_masked = piv_med.where(piv_cnt >= min_cell_count, np.nan)
    piv_med_masked.columns = [LEVEL_VN.get(c, c) for c in piv_med_masked.columns]
    piv_cnt.columns = [LEVEL_VN.get(c, c) for c in piv_cnt.columns]
    return piv_med_masked, piv_cnt


def build_company_comparison_df(bundle: Task6DataBundle) -> pd.DataFrame:
    """Combine Task 5a subgroup audit and linear/SHAP effects by company_type."""
    audit = bundle.subgroup_audit
    comp = audit[audit["dimension"] == "company_type"].copy()
    if comp.empty:
        return comp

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

    return comp.sort_values("median_actual_m", ascending=False).reset_index(drop=True)
