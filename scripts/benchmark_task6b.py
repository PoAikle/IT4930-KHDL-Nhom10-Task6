"""Latency & statelessness benchmark script for Task 6b (run across representative student profiles)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.task6.data_service import load_task6_data
from src.task6.predictor_wrapper import load_salary_predictor, run_task6b_jd_analysis, run_task6b_skills_analysis
from src.task6.skill_analytics import build_hot_skills_df

BENCHMARK_CASES = [
    {
        "case": "SV1_Fresher_Backend_HCM",
        "mode": "jd",
        "title": "Fresher Java Backend Developer",
        "jd": "Tuyển Fresher Java Spring Boot, SQL, Git tại TP.HCM. 0-1 năm kinh nghiệm.",
        "offered": 13.0,
    },
    {
        "case": "SV2_Junior_DA_HN",
        "mode": "skills",
        "role_group": "data_analyst_bi",
        "level_norm": "junior",
        "exp": 1.5,
        "city": "Hà Nội",
        "skills": ["sql", "excel", "power_bi", "python"],
        "offered": 18.0,
    },
    {
        "case": "SV3_Mid_DevOps_HCM",
        "mode": "jd",
        "title": "Middle DevOps Engineer",
        "jd": "3 years experience with Linux, Docker, Kubernetes, AWS, Terraform, CI/CD in Ho Chi Minh City.",
        "offered": 38.0,
    },
    {
        "case": "SV4_OverDemanding_Junior",
        "mode": "jd",
        "title": "Junior Fullstack & Cloud Lead",
        "jd": "Cần 4 năm kinh nghiệm React, Angular, Java, Python, Docker, Kubernetes, AWS, Kafka, Microservices tại Hà Nội.",
        "offered": 15.0,
    },
    {
        "case": "SV5_Intern_AI_HN",
        "mode": "skills",
        "role_group": "data_scientist_ai",
        "level_norm": "intern",
        "exp": 0.0,
        "city": "Hà Nội",
        "skills": ["python", "machine_learning", "pytorch", "git"],
        "offered": 7.0,
    },
]


def main() -> int:
    status = load_salary_predictor()
    if not status.available:
        print(f"[ERROR] {status.error_message}")
        return 1

    bundle = load_task6_data(ROOT)
    hot = build_hot_skills_df(bundle.feature_importance)

    rows = []
    for item in BENCHMARK_CASES:
        if item["mode"] == "jd":
            res = run_task6b_jd_analysis(
                predictor=status.predictor,
                jd_text=item["jd"],
                title=item["title"],
                offered_salary_m=item["offered"],
                hot_skills_df=hot,
            )
        else:
            res = run_task6b_skills_analysis(
                predictor=status.predictor,
                role_group=item["role_group"],
                level_norm=item["level_norm"],
                exp_min_years=item["exp"],
                city=item["city"],
                skills=item["skills"],
                offered_salary_m=item["offered"],
                hot_skills_df=hot,
            )
        p = res["prediction"]
        rows.append({
            "case": item["case"],
            "p10_p50_p90_m": [p["p10_m"], p["p50_m"], p["p90_m"]],
            "missing_core_count": len(res["skill_gap"]["missing_core_skills"]),
            "flag": res["over_demanding"]["flag_level"],
            "model_ms": p["latency_ms"],
            "total_ms": res["total_latency_ms"],
        })

    totals = [r["total_ms"] for r in rows]
    summary = {
        "n_cases": len(rows),
        "mean_total_ms": round(float(np.mean(totals)), 2),
        "p95_total_ms": round(float(np.percentile(totals, 95)), 2),
        "max_total_ms": round(float(np.max(totals)), 2),
        "results": rows,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
