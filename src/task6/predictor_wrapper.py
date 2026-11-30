"""Stateless inference wrapper combining Task 5 SalaryIntervalPredictor with Task 6b analytics."""

from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

from src.task5.config import PATHS
from src.task6.skill_analytics import (
    SKILL_CATALOG,
    analyze_skill_gap,
    evaluate_over_demanding_flag,
    skill_label,
)


@dataclass
class PredictorLoadStatus:
    available: bool
    error_message: str = ""
    predictor: Any = None


def load_salary_predictor(bundle_path: Path | None = None) -> PredictorLoadStatus:
    """Safely initialize SalaryIntervalPredictor without crashing UI if dependencies are missing."""
    try:
        from src.task5.predictor_api import SalaryIntervalPredictor

        bpath = bundle_path if bundle_path is not None else (PATHS.models_dir / "salary_model_bundle.joblib")
        if not bpath.exists():
            return PredictorLoadStatus(
                available=False,
                error_message=f"Không tìm thấy file mô hình tại `{bpath}`.",
            )
        pred = SalaryIntervalPredictor(bundle_path=bpath)
        return PredictorLoadStatus(available=True, predictor=pred)
    except ModuleNotFoundError as exc:
        return PredictorLoadStatus(
            available=False,
            error_message=(
                f"Thiếu thư viện `{exc.name}` để nạp mô hình Task 5 (`salary_model_bundle.joblib`). "
                "Vui lòng chạy `pip install -r requirements_task6.txt` trước khi dùng tính năng dự đoán."
            ),
        )
    except Exception as exc:  # pragma: no cover - defensive fallback
        return PredictorLoadStatus(
            available=False,
            error_message=f"Không thể nạp mô hình dự đoán lương: {exc}",
        )


def get_selectable_skills(predictor: Any | None = None) -> list[tuple[str, str]]:
    """Return sorted (skill_id, display_label) pairs for UI multiselect."""
    ids: set[str] = set(SKILL_CATALOG.keys())
    if predictor is not None and hasattr(predictor, "matcher"):
        for sk in getattr(predictor.matcher, "skills", []):
            sid = str(sk.get("id", "")).strip()
            if sid:
                ids.add(sid)
    return sorted([(sid, f"{skill_label(sid)} ({sid})") for sid in ids], key=lambda x: x[1].lower())


def run_task6b_jd_analysis(
    predictor: Any,
    jd_text: str,
    title: str = "",
    city: str = "",
    exp_min_years: float | None = None,
    level_norm: str = "unknown",
    work_mode: str = "unknown",
    company_type: str = "unknown",
    site: str = "market_blend",
    is_net: bool = False,
    offered_salary_m: float | None = None,
    hot_skills_df: pd.DataFrame | None = None,
) -> dict[str, Any]:
    """Run stateless raw-JD prediction + missing skills + over-demanding flag (no disk writes)."""
    t0 = time.perf_counter()
    pred_res = predictor.predict_from_raw_jd(
        jd_text=jd_text,
        title=title,
        city=city,
        exp_min_years=exp_min_years,
        level_norm=level_norm,
        work_mode=work_mode,
        company_type=company_type,
        site=site,
        is_net=is_net,
    )
    inferred = pred_res["inferred_inputs"]
    extracted = pred_res["extracted_skills"]

    skill_gap = analyze_skill_gap(
        role_group=inferred["role_group"],
        level_norm=inferred["level_norm"],
        extracted_skills=extracted,
        hot_skills_df=hot_skills_df,
    )
    over_demanding = evaluate_over_demanding_flag(
        inferred_inputs=inferred,
        extracted_skills=extracted,
        p10_m=pred_res["p10_m"],
        p50_m=pred_res["p50_m"],
        p90_m=pred_res["p90_m"],
        title=title,
        jd_text=jd_text,
        offered_salary_m=offered_salary_m,
    )
    total_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        "prediction": pred_res,
        "skill_gap": skill_gap,
        "over_demanding": over_demanding,
        "total_latency_ms": total_ms,
    }


def run_task6b_skills_analysis(
    predictor: Any,
    role_group: str,
    level_norm: str = "unknown",
    exp_min_years: float | None = None,
    city: str = "Hồ Chí Minh",
    skills: list[str] | None = None,
    work_mode: str = "unknown",
    company_type: str = "unknown",
    title: str = "",
    site: str = "market_blend",
    is_net: bool = False,
    is_english_jd: bool | None = None,
    offered_salary_m: float | None = None,
    hot_skills_df: pd.DataFrame | None = None,
) -> dict[str, Any]:
    """Run stateless structured skill-list prediction + missing skills + over-demanding flag."""
    t0 = time.perf_counter()
    pred_res = predictor.predict_from_structured(
        role_group=role_group,
        level_norm=level_norm,
        exp_min_years=exp_min_years,
        city=city,
        skills=skills,
        work_mode=work_mode,
        company_type=company_type,
        title=title,
        site=site,
        is_net=is_net,
        is_english_jd=is_english_jd,
    )
    inferred = pred_res["inferred_inputs"]
    extracted = pred_res["extracted_skills"]

    skill_gap = analyze_skill_gap(
        role_group=inferred["role_group"],
        level_norm=inferred["level_norm"],
        extracted_skills=extracted,
        hot_skills_df=hot_skills_df,
    )
    over_demanding = evaluate_over_demanding_flag(
        inferred_inputs=inferred,
        extracted_skills=extracted,
        p10_m=pred_res["p10_m"],
        p50_m=pred_res["p50_m"],
        p90_m=pred_res["p90_m"],
        title=title,
        jd_text="",
        offered_salary_m=offered_salary_m,
    )
    total_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        "prediction": pred_res,
        "skill_gap": skill_gap,
        "over_demanding": over_demanding,
        "total_latency_ms": total_ms,
    }
