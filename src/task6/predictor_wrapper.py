"""Stateless inference wrapper combining Task 5 SalaryIntervalPredictor with Task 6b analytics."""

from __future__ import annotations

import re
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


def _disambiguate_explicit_title_role(title: str, inferred_role: str) -> str:
    """Prevent secondary cloud/tool tokens in parentheses (e.g. 'Backend Engineer (AWS)') from overriding primary title role."""
    low = title.lower()
    if not low.strip():
        return inferred_role
    if inferred_role == "devops_cloud" and not re.search(r"\b(devops|sre|cloud engineer|platform engineer|infra|infrastructure)\b", low):
        if re.search(r"\b(back[\s-]?end|java developer|spring boot|golang|nodejs|php developer|\.net developer)\b", low):
            return "backend"
        if re.search(r"\b(full[\s-]?stack)\b", low):
            return "fullstack"
        if re.search(r"\b(front[\s-]?end|react developer|angular developer|vue developer)\b", low):
            return "frontend"
        if re.search(r"\b(data engineer)\b", low):
            return "data_engineer"
        if re.search(r"\b(data analyst|bi analyst)\b", low):
            return "data_analyst_bi"
        if re.search(r"\b(data scientist|ai engineer|ml engineer|machine learning)\b", low):
            return "data_scientist_ai"
        if re.search(r"\b(mobile|android|ios|flutter)\b", low):
            return "mobile"
    return inferred_role


def _disambiguate_explicit_entry_level(title: str, explicit_level: str) -> str:
    """Respect explicit entry-level prefixes ('Intern'/'Fresher'/'Junior') even if title also stuffs 'Lead/Architect'."""
    if explicit_level != "unknown" or not title.strip():
        return explicit_level
    low = title.strip().lower()
    if re.match(r"^(intern|thực tập)\b", low):
        return "intern"
    if re.match(r"^(fresher)\b", low):
        return "fresher"
    if re.match(r"^(junior|jr\.?)\b", low):
        return "junior"
    return explicit_level


def _polish_shap_drivers(pred_res: dict[str, Any]) -> None:
    """Replace raw SVD feature labels with human-readable Vietnamese labels in-place."""
    for key in ("top_positive_drivers", "top_negative_drivers"):
        for d in pred_res.get(key, []):
            feat = str(d.get("feature", ""))
            if feat.startswith("skill_svd_"):
                idx = feat.replace("skill_svd_", "")
                d["label"] = f"Tổ hợp kỹ năng tiềm ẩn (SVD #{idx})"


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
    eff_level_hint = _disambiguate_explicit_entry_level(title, level_norm)
    pred_res = predictor.predict_from_raw_jd(
        jd_text=jd_text,
        title=title,
        city=city,
        exp_min_years=exp_min_years,
        level_norm=eff_level_hint,
        work_mode=work_mode,
        company_type=company_type,
        site=site,
        is_net=is_net,
    )
    inferred = pred_res["inferred_inputs"]
    extracted = pred_res["extracted_skills"]

    corrected_role = _disambiguate_explicit_title_role(title, str(inferred["role_group"]))
    if corrected_role != inferred["role_group"]:
        pred_res = predictor.predict_from_structured(
            role_group=corrected_role,
            level_norm=inferred["level_norm"],
            exp_min_years=inferred["exp_min_years"],
            city=inferred["city3"],
            skills=extracted,
            work_mode=inferred["work_mode_clean"],
            company_type=inferred["company_type"],
            title=title,
            site=inferred["site"],
            is_net=bool(inferred.get("is_net", is_net)),
        )
        inferred = pred_res["inferred_inputs"]
        extracted = pred_res["extracted_skills"]

    _polish_shap_drivers(pred_res)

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
    _polish_shap_drivers(pred_res)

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
