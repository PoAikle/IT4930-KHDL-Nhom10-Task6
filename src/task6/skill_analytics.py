"""Skill intelligence, co-occurrence network, missing-skill gap & over-demanding JD flag for Task 6."""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd

from src.task5.config import LEVEL_RANK, ROLE_VN, SEED

# Canonical display names and categories for the 169 skills tracked in Task 5a
SKILL_CATALOG: dict[str, tuple[str, str]] = {
    "python": ("Python", "language"),
    "java": ("Java", "language"),
    "javascript": ("JavaScript", "language"),
    "typescript": ("TypeScript", "language"),
    "go": ("Go (Golang)", "language"),
    "csharp": ("C#", "language"),
    "cpp": ("C++", "language"),
    "c": ("C", "language"),
    "php": ("PHP", "language"),
    "scala": ("Scala", "language"),
    "kotlin": ("Kotlin", "language"),
    "sql": ("SQL", "database"),
    "nosql": ("NoSQL", "database"),
    "postgresql": ("PostgreSQL", "database"),
    "mysql": ("MySQL", "database"),
    "sqlserver": ("SQL Server", "database"),
    "oracle_db": ("Oracle DB", "database"),
    "mongodb": ("MongoDB", "database"),
    "redis": ("Redis", "database"),
    "elasticsearch": ("Elasticsearch", "database"),
    "database_generic": ("Database Design", "database"),
    "dba": ("DBA", "database"),
    "dotnet": (".NET", "backend"),
    "spring": ("Spring / Spring Boot", "backend"),
    "nodejs": ("Node.js", "backend"),
    "django": ("Django", "backend"),
    "laravel": ("Laravel", "backend"),
    "rest_api": ("REST API", "backend"),
    "api": ("API Development", "backend"),
    "graphql": ("GraphQL", "backend"),
    "grpc": ("gRPC", "backend"),
    "microservices": ("Microservices", "backend"),
    "rabbitmq": ("RabbitMQ", "backend"),
    "kafka": ("Apache Kafka", "backend"),
    "oop": ("OOP", "backend"),
    "design_patterns": ("Design Patterns", "backend"),
    "multithreading": ("Multithreading", "backend"),
    "system_design": ("System Design", "backend"),
    "data_structures": ("DSA", "backend"),
    "react": ("React", "frontend"),
    "angular": ("Angular", "frontend"),
    "vue": ("Vue.js", "frontend"),
    "html_css": ("HTML/CSS", "frontend"),
    "jquery_bootstrap": ("jQuery / Bootstrap", "frontend"),
    "ui_ux": ("UI/UX", "frontend"),
    "figma": ("Figma", "design"),
    "web_dev": ("Web Development", "frontend"),
    "android": ("Android", "mobile"),
    "ios": ("iOS / Swift", "mobile"),
    "flutter": ("Flutter", "mobile"),
    "react_native": ("React Native", "mobile"),
    "mobile_dev": ("Mobile Development", "mobile"),
    "aws": ("AWS", "cloud"),
    "azure": ("Microsoft Azure", "cloud"),
    "gcp": ("Google Cloud (GCP)", "cloud"),
    "cloud": ("Cloud Computing", "cloud"),
    "docker": ("Docker", "devops"),
    "kubernetes": ("Kubernetes", "devops"),
    "terraform": ("Terraform", "devops"),
    "ansible": ("Ansible", "devops"),
    "jenkins": ("Jenkins", "devops"),
    "gitlab_ci": ("GitLab CI", "devops"),
    "ci_cd": ("CI/CD", "devops"),
    "devops": ("DevOps", "devops"),
    "linux": ("Linux", "os"),
    "windows_server": ("Windows Server", "os"),
    "nginx": ("Nginx", "devops"),
    "monitoring": ("Monitoring / Observability", "devops"),
    "virtualization": ("Virtualization / VMware", "devops"),
    "shell": ("Shell / Bash", "os"),
    "powershell": ("PowerShell", "os"),
    "git": ("Git", "tool"),
    "jira": ("Jira", "tool"),
    "sysadmin": ("System Admin", "support"),
    "networking": ("Networking", "network"),
    "firewall": ("Firewall", "network"),
    "backup": ("Backup & Recovery", "support"),
    "helpdesk": ("IT Helpdesk", "support"),
    "itil": ("ITIL", "support"),
    "voip": ("VoIP", "network"),
    "telecom": ("Telecom", "network"),
    "machine_learning": ("Machine Learning", "ai_ml"),
    "deep_learning": ("Deep Learning", "ai_ml"),
    "ai": ("AI", "ai_ml"),
    "llm": ("LLM", "ai_ml"),
    "genai": ("Generative AI", "ai_ml"),
    "rag": ("RAG", "ai_ml"),
    "langchain": ("LangChain", "ai_ml"),
    "prompt_eng": ("Prompt Engineering", "ai_ml"),
    "nlp": ("NLP", "ai_ml"),
    "computer_vision": ("Computer Vision", "ai_ml"),
    "speech": ("Speech AI", "ai_ml"),
    "pytorch": ("PyTorch", "ai_ml"),
    "tensorflow": ("TensorFlow", "ai_ml"),
    "sklearn": ("scikit-learn", "ai_ml"),
    "mlops": ("MLOps", "ai_ml"),
    "data_science": ("Data Science", "data"),
    "data_engineering": ("Data Engineering", "data"),
    "data_analysis": ("Data Analysis", "data"),
    "data_modeling": ("Data Modeling", "data"),
    "data_warehouse": ("Data Warehouse", "data"),
    "data_governance": ("Data Governance", "data"),
    "big_data": ("Big Data", "data"),
    "spark": ("Apache Spark", "data"),
    "airflow": ("Apache Airflow", "data"),
    "dbt": ("dbt", "data"),
    "etl": ("ETL / ELT", "data"),
    "bigquery": ("BigQuery", "data"),
    "pandas_numpy": ("Pandas / NumPy", "data"),
    "statistics": ("Statistics", "data"),
    "power_bi": ("Power BI", "bi_tool"),
    "tableau": ("Tableau", "bi_tool"),
    "looker": ("Looker", "bi_tool"),
    "bi": ("Business Intelligence", "bi_tool"),
    "data_viz": ("Data Visualization", "bi_tool"),
    "excel": ("Excel", "office"),
    "ms_office": ("MS Office", "office"),
    "qa_qc": ("QA / QC", "testing"),
    "automation_testing": ("Automation Testing", "testing"),
    "manual_testing": ("Manual Testing", "testing"),
    "selenium": ("Selenium", "testing"),
    "cypress": ("Cypress", "testing"),
    "appium": ("Appium", "testing"),
    "postman": ("Postman", "testing"),
    "jmeter": ("JMeter", "testing"),
    "unit_testing": ("Unit Testing", "testing"),
    "cybersecurity": ("Cybersecurity", "security"),
    "appsec": ("AppSec", "security"),
    "pentest": ("Pentest", "security"),
    "soc_siem": ("SOC / SIEM", "security"),
    "iam": ("IAM", "security"),
    "cryptography": ("Cryptography", "security"),
    "iso27001": ("ISO 27001", "security"),
    "security_certs": ("Security Certs (CISSP/CEH)", "security"),
    "business_analysis": ("Business Analysis", "business"),
    "srs_brd": ("SRS / BRD", "business"),
    "uml_bpmn": ("UML / BPMN", "business"),
    "stakeholder": ("Stakeholder Mgmt", "business"),
    "product_mgmt": ("Product Management", "management"),
    "project_mgmt": ("Project Management", "management"),
    "risk_mgmt": ("Risk Management", "management"),
    "agile": ("Agile", "methodology"),
    "scrum": ("Scrum", "methodology"),
    "kanban": ("Kanban", "methodology"),
    "erp": ("ERP", "erp"),
    "sap": ("SAP", "erp"),
    "odoo": ("Odoo", "erp"),
    "hr_system": ("HR System", "domain"),
    "banking_core": ("Core Banking / Fintech", "domain"),
    "ecommerce": ("E-commerce", "domain"),
    "embedded": ("Embedded Systems", "embedded"),
    "iot": ("IoT", "embedded"),
    "hardware": ("Hardware", "embedded"),
    "electrical": ("Electrical / Electronics", "embedded"),
    "game_dev": ("Game Development", "game"),
    "rpa": ("RPA", "domain"),
    "english": ("English", "human_language"),
    "japanese": ("Japanese", "human_language"),
    "chinese": ("Chinese", "human_language"),
    "translation": ("Translation / BrSE", "human_language"),
    "communication": ("Communication", "soft"),
    "teamwork": ("Teamwork", "soft"),
    "problem_solving": ("Problem Solving", "soft"),
    "leadership": ("Leadership", "soft"),
    "presentation": ("Presentation", "soft"),
    "self_learning": ("Self-learning", "soft"),
    "time_mgmt": ("Time Management", "soft"),
    "process_improvement": ("Process Improvement", "soft"),
    "other_domain": ("Other Domain", "domain"),
}

CATEGORY_VN: dict[str, str] = {
    "language": "Ngôn ngữ lập trình",
    "backend": "Backend & Kiến trúc",
    "frontend": "Frontend & Web",
    "mobile": "Mobile",
    "database": "Cơ sở dữ liệu",
    "cloud": "Cloud",
    "devops": "DevOps & Hạ tầng",
    "ai_ml": "AI / Machine Learning",
    "data": "Data Engineering & Khoa học dữ liệu",
    "bi_tool": "BI & Trực quan hóa",
    "testing": "QA / Kiểm thử",
    "security": "An toàn thông tin",
    "business": "Phân tích nghiệp vụ (BA)",
    "management": "Quản lý dự án / Sản phẩm",
    "methodology": "Agile / Scrum",
    "erp": "ERP / SAP",
    "embedded": "Nhúng & Phần cứng",
    "game": "Game Dev",
    "network": "Mạng & Viễn thông",
    "os": "Hệ điều hành",
    "support": "Vận hành & Hỗ trợ",
    "tool": "Công cụ",
    "design": "Thiết kế UI/UX",
    "domain": "Nghiệp vụ ngành",
    "human_language": "Ngoại ngữ",
    "soft": "Kỹ năng mềm",
    "office": "Tin học văn phòng",
}

# Core + Bonus skill benchmarks by role_group (aligned with Task 3/5 dictionary IDs)
ROLE_SKILL_BLUEPRINT: dict[str, dict[str, list[str]]] = {
    "backend": {
        "core": ["git", "sql", "rest_api", "docker", "oop", "java", "python", "nodejs", "dotnet", "spring"],
        "advanced": ["microservices", "kubernetes", "redis", "kafka", "aws", "system_design", "ci_cd", "postgresql"],
    },
    "frontend": {
        "core": ["javascript", "typescript", "html_css", "react", "git", "rest_api", "ui_ux"],
        "advanced": ["angular", "vue", "figma", "unit_testing", "ci_cd", "docker"],
    },
    "fullstack": {
        "core": ["javascript", "typescript", "react", "nodejs", "sql", "git", "rest_api", "html_css"],
        "advanced": ["docker", "aws", "microservices", "postgresql", "mongodb", "ci_cd", "redis"],
    },
    "mobile": {
        "core": ["git", "rest_api", "android", "ios", "flutter", "react_native", "kotlin"],
        "advanced": ["ci_cd", "unit_testing", "ui_ux", "oop", "design_patterns"],
    },
    "devops_cloud": {
        "core": ["linux", "docker", "kubernetes", "ci_cd", "aws", "git", "shell"],
        "advanced": ["terraform", "ansible", "jenkins", "gitlab_ci", "azure", "gcp", "monitoring", "networking"],
    },
    "data_engineer": {
        "core": ["sql", "python", "etl", "data_warehouse", "spark", "airflow", "git"],
        "advanced": ["aws", "gcp", "bigquery", "kafka", "dbt", "docker", "big_data", "data_modeling"],
    },
    "data_analyst_bi": {
        "core": ["sql", "excel", "power_bi", "tableau", "data_analysis", "data_viz", "python"],
        "advanced": ["statistics", "bigquery", "etl", "data_warehouse", "looker", "pandas_numpy"],
    },
    "data_scientist_ai": {
        "core": ["python", "machine_learning", "sql", "deep_learning", "pytorch", "tensorflow", "git"],
        "advanced": ["llm", "genai", "rag", "nlp", "computer_vision", "mlops", "docker", "sklearn"],
    },
    "qa_tester": {
        "core": ["qa_qc", "manual_testing", "automation_testing", "postman", "sql", "jira", "git"],
        "advanced": ["selenium", "cypress", "appium", "jmeter", "api", "ci_cd", "unit_testing"],
    },
    "business_analyst": {
        "core": ["business_analysis", "srs_brd", "uml_bpmn", "sql", "agile", "stakeholder", "jira"],
        "advanced": ["scrum", "figma", "power_bi", "data_analysis", "api", "english"],
    },
    "pm_po": {
        "core": ["project_mgmt", "product_mgmt", "agile", "scrum", "stakeholder", "jira", "risk_mgmt"],
        "advanced": ["leadership", "communication", "kanban", "sql", "data_analysis", "english"],
    },
    "security": {
        "core": ["cybersecurity", "networking", "linux", "firewall", "pentest", "appsec"],
        "advanced": ["soc_siem", "iam", "iso27001", "cloud", "aws", "security_certs", "cryptography"],
    },
    "system_network": {
        "core": ["linux", "windows_server", "networking", "sysadmin", "firewall", "backup"],
        "advanced": ["virtualization", "cloud", "aws", "monitoring", "itil", "shell", "powershell"],
    },
    "embedded": {
        "core": ["c", "cpp", "embedded", "linux", "git", "hardware"],
        "advanced": ["iot", "python", "electrical", "multithreading", "oop"],
    },
    "erp": {
        "core": ["erp", "sap", "sql", "business_analysis", "srs_brd"],
        "advanced": ["odoo", "python", "data_warehouse", "project_mgmt", "stakeholder"],
    },
    "game": {
        "core": ["game_dev", "csharp", "cpp", "oop", "git"],
        "advanced": ["design_patterns", "multithreading", "ui_ux", "mobile_dev"],
    },
    "other": {
        "core": ["git", "sql", "english", "communication", "problem_solving"],
        "advanced": ["python", "agile", "cloud", "docker"],
    },
}


def skill_label(skill_id: str) -> str:
    """Human-readable label for a skill ID."""
    if skill_id in SKILL_CATALOG:
        return SKILL_CATALOG[skill_id][0]
    return skill_id.replace("_", " ").title()


def skill_category(skill_id: str) -> str:
    """Category key for a skill ID."""
    if skill_id in SKILL_CATALOG:
        return SKILL_CATALOG[skill_id][1]
    return "domain"


def build_hot_skills_df(feature_importance: pd.DataFrame) -> pd.DataFrame:
    """Build ranked skill importance & salary-impact table from Task 5a outputs."""
    df = feature_importance[
        feature_importance["feature"].str.startswith("skill_")
        & ~feature_importance["feature"].str.startswith("skill_svd_")
    ].copy()
    df["skill_id"] = df["feature"].str.replace("skill_", "", regex=False)
    df["skill_name"] = df["skill_id"].map(skill_label)
    df["category"] = df["skill_id"].map(skill_category)
    df["category_vn"] = df["category"].map(lambda c: CATEGORY_VN.get(c, c))

    # Signed SHAP score + Ridge log-salary coefficient (approx % salary shift)
    df["signed_shap_log"] = df["mean_abs_shap_log"] * np.sign(df["shap_direction_corr"].replace(0, 1))
    df["ridge_pct_effect"] = (np.exp(df["ridge_std_coef_log"]) - 1.0) * 100.0
    df["direction_label"] = np.where(
        df["ridge_std_coef_log"] >= 0.001,
        "Gắn với lương cao hơn",
        np.where(df["ridge_std_coef_log"] <= -0.001, "Gắn với phân khúc thấp hơn", "Trung tính"),
    )
    return df.sort_values(["mean_abs_shap_log", "ridge_std_coef_log"], ascending=[False, False]).reset_index(drop=True)


def build_skill_network_data(
    hot_skills: pd.DataFrame,
    raw_job_skills: pd.DataFrame | None = None,
    max_nodes: int = 42,
    min_edge_weight: float = 0.25,
) -> tuple[pd.DataFrame, pd.DataFrame, str]:
    """Build skill network nodes & edges with deterministic spring layout.

    Uses Task 3b co-occurrence matrix if raw_job_skills is provided; otherwise builds
    role-stack & category co-affiliation network enriched with 5a SHAP/Ridge metrics.
    """
    if raw_job_skills is not None and {"job_uid", "skill_id"}.issubset(raw_job_skills.columns):
        # Exact co-occurrence from Task 3b job-skill table
        counts = raw_job_skills["skill_id"].value_counts().head(max_nodes)
        top_skills = counts.index.tolist()
        sub = raw_job_skills[raw_job_skills["skill_id"].isin(top_skills)][["job_uid", "skill_id"]].drop_duplicates()
        mat = pd.crosstab(sub["job_uid"], sub["skill_id"])
        n_jobs = max(1, len(mat))
        co = mat.T @ mat
        edges_list: list[dict[str, Any]] = []
        for i, s1 in enumerate(top_skills):
            for s2 in top_skills[i + 1 :]:
                c12 = float(co.loc[s1, s2]) if (s1 in co.index and s2 in co.columns) else 0.0
                if c12 < 5:
                    continue
                p1 = float(counts[s1]) / n_jobs
                p2 = float(counts[s2]) / n_jobs
                p12 = c12 / n_jobs
                npmi = math.log(p12 / max(p1 * p2, 1e-12)) / (-math.log(max(p12, 1e-12)))
                if npmi >= min_edge_weight:
                    edges_list.append({"source": s1, "target": s2, "weight": round(npmi, 3), "co_count": int(c12)})
        source_mode = "Task 3b Co-occurrence (NPMI thực tế trên tập tin)"
        node_weights = {s: float(counts[s]) for s in top_skills}
    else:
        # Build deterministic co-affiliation graph from ROLE_SKILL_BLUEPRINT + 5a_6 metrics
        imp_map = dict(zip(hot_skills["skill_id"], hot_skills["mean_abs_shap_log"]))
        ridge_map = dict(zip(hot_skills["skill_id"], hot_skills["ridge_std_coef_log"]))
        # Score skills by SHAP + presence in role blueprints
        blueprint_freq: dict[str, int] = {}
        role_sets: dict[str, set[str]] = {}
        for rg, blk in ROLE_SKILL_BLUEPRINT.items():
            combined = set(blk["core"]) | set(blk["advanced"])
            role_sets[rg] = combined
            for sk in combined:
                blueprint_freq[sk] = blueprint_freq.get(sk, 0) + 1

        candidates = list(dict.fromkeys(list(hot_skills.head(max_nodes)["skill_id"]) + list(blueprint_freq.keys())))
        candidates = [s for s in candidates if s in SKILL_CATALOG][:max_nodes]
        top_skills = candidates

        edges_list = []
        for i, s1 in enumerate(top_skills):
            for s2 in top_skills[i + 1 :]:
                shared_roles = sum(1 for rset in role_sets.values() if s1 in rset and s2 in rset)
                same_cat = 1 if skill_category(s1) == skill_category(s2) else 0
                score = 0.30 * shared_roles + 0.35 * same_cat
                if shared_roles >= 2 or (shared_roles >= 1 and same_cat == 1):
                    if score >= max(0.35, min_edge_weight):
                        edges_list.append({"source": s1, "target": s2, "weight": round(min(1.0, score), 3), "co_count": shared_roles})

        node_weights = {
            s: max(1.0, float(blueprint_freq.get(s, 1)) * 3.0 + float(imp_map.get(s, 0.0)) * 800.0)
            for s in top_skills
        }
        source_mode = "Mạng liên kết vị trí–nhóm kỹ năng (từ Blueprint & Task 5a SHAP; đặt file Task 3b vào data/ để dùng NPMI thô)"

    # Deterministic Fruchterman-Reingold spring layout in pure NumPy
    n = len(top_skills)
    idx_map = {s: i for i, s in enumerate(top_skills)}
    rng = np.random.default_rng(SEED)
    pos = rng.normal(0.0, 0.6, size=(n, 2))
    if n > 1:
        adj = np.zeros((n, n), dtype=float)
        for e in edges_list:
            u, v = idx_map.get(e["source"]), idx_map.get(e["target"])
            if u is not None and v is not None:
                adj[u, v] = adj[v, u] = float(e["weight"])
        k = 1.1 / math.sqrt(n)
        for step in range(90):
            temp = 0.25 * (1.0 - step / 90.0) + 0.01
            disp = np.zeros_like(pos)
            diff = pos[:, None, :] - pos[None, :, :]
            dist = np.linalg.norm(diff, axis=2) + 1e-4
            # Repulsion
            rep = (k * k) / dist
            np.fill_diagonal(rep, 0.0)
            disp += np.sum((diff / dist[:, :, None]) * rep[:, :, None], axis=1)
            # Attraction
            att = (dist * dist / k) * adj
            disp -= np.sum((diff / dist[:, :, None]) * att[:, :, None], axis=1)
            # Gentle centering gravity
            disp -= 0.08 * pos
            d_norm = np.linalg.norm(disp, axis=1, keepdims=True) + 1e-6
            pos += (disp / d_norm) * np.minimum(d_norm, temp)

    imp_map = dict(zip(hot_skills["skill_id"], hot_skills["mean_abs_shap_log"]))
    ridge_map = dict(zip(hot_skills["skill_id"], hot_skills["ridge_std_coef_log"]))
    deg_map = {s: 0 for s in top_skills}
    for e in edges_list:
        deg_map[e["source"]] = deg_map.get(e["source"], 0) + 1
        deg_map[e["target"]] = deg_map.get(e["target"], 0) + 1

    nodes_df = pd.DataFrame({
        "skill_id": top_skills,
        "skill_name": [skill_label(s) for s in top_skills],
        "category": [skill_category(s) for s in top_skills],
        "category_vn": [CATEGORY_VN.get(skill_category(s), skill_category(s)) for s in top_skills],
        "x": pos[:, 0] if n > 0 else [],
        "y": pos[:, 1] if n > 0 else [],
        "weight": [node_weights.get(s, 1.0) for s in top_skills],
        "degree": [deg_map.get(s, 0) for s in top_skills],
        "shap_log": [round(float(imp_map.get(s, 0.0)), 5) for s in top_skills],
        "ridge_pct": [round(float((np.exp(ridge_map.get(s, 0.0)) - 1.0) * 100.0), 2) for s in top_skills],
    })
    edges_df = pd.DataFrame(edges_list)
    return nodes_df, edges_df, source_mode


def analyze_skill_gap(
    role_group: str,
    level_norm: str,
    extracted_skills: list[str],
    hot_skills_df: pd.DataFrame | None = None,
) -> dict[str, Any]:
    """Identify matched skills and missing core/advanced skills for a target role & level."""
    bp = ROLE_SKILL_BLUEPRINT.get(role_group, ROLE_SKILL_BLUEPRINT["other"])
    core_list = list(bp["core"])
    adv_list = list(bp["advanced"])

    # Senior+ roles elevate advanced architecture/cloud/system skills into core expectations
    if level_norm in ("senior", "lead", "manager", "director"):
        expected_core = core_list + adv_list[:3]
        expected_bonus = adv_list[3:]
    elif level_norm in ("intern", "fresher"):
        expected_core = core_list[:5]
        expected_bonus = core_list[5:] + adv_list[:2]
    else:
        expected_core = core_list
        expected_bonus = adv_list

    have_set = set(extracted_skills)
    all_target = list(dict.fromkeys(expected_core + expected_bonus))

    matched = [s for s in all_target if s in have_set]
    missing_core = [s for s in expected_core if s not in have_set]
    missing_bonus = [s for s in expected_bonus if s not in have_set]

    ridge_lookup: dict[str, float] = {}
    if hot_skills_df is not None and not hot_skills_df.empty:
        ridge_lookup = dict(zip(hot_skills_df["skill_id"], hot_skills_df["ridge_pct_effect"]))

    def _enrich(sids: list[str]) -> list[dict[str, Any]]:
        out = []
        for s in sids:
            out.append({
                "skill_id": s,
                "skill_name": skill_label(s),
                "category_vn": CATEGORY_VN.get(skill_category(s), skill_category(s)),
                "salary_signal_pct": round(float(ridge_lookup.get(s, 0.0)), 2),
            })
        return sorted(out, key=lambda x: -x["salary_signal_pct"])

    denom = max(1, len(expected_core))
    core_matched_cnt = sum(1 for s in expected_core if s in have_set)
    match_pct = round(100.0 * core_matched_cnt / denom, 1)

    return {
        "role_group": role_group,
        "role_vn": ROLE_VN.get(role_group, role_group),
        "level_norm": level_norm,
        "core_match_pct": match_pct,
        "matched_skills": _enrich(matched),
        "missing_core_skills": _enrich(missing_core),
        "missing_bonus_skills": _enrich(missing_bonus),
    }


def evaluate_over_demanding_flag(
    inferred_inputs: dict[str, Any],
    extracted_skills: list[str],
    p10_m: float,
    p50_m: float,
    p90_m: float,
    title: str = "",
    jd_text: str = "",
    offered_salary_m: float | None = None,
) -> dict[str, Any]:
    """Evaluate whether a JD / skill profile exhibits 'Đòi hỏi cao' (Task 6b requirement)."""
    level = str(inferred_inputs.get("level_norm", "unknown"))
    exp_years = inferred_inputs.get("exp_min_years")
    n_skills = len(extracted_skills)
    tech_cats = {skill_category(s) for s in extracted_skills if skill_category(s) not in ("soft", "human_language", "office")}

    score = 0
    reasons: list[str] = []

    # 1. Skill count overload relative to level
    skill_thresh = {
        "intern": 6,
        "fresher": 8,
        "junior": 11,
        "middle": 15,
        "senior": 19,
        "lead": 22,
        "manager": 22,
        "director": 22,
        "unknown": 16,
    }.get(level, 15)
    if n_skills >= skill_thresh:
        pts = 30 if n_skills >= skill_thresh + 4 else 20
        score += pts
        reasons.append(f"Yêu cầu {n_skills} kỹ năng (vượt ngưỡng tham chiếu {skill_thresh} kỹ năng cho cấp `{level}`).")

    # 2. Experience years mismatch relative to level
    if exp_years is not None and not (isinstance(exp_years, float) and np.isnan(exp_years)):
        exp_cap = {
            "intern": 0.5,
            "fresher": 1.0,
            "junior": 2.5,
            "middle": 4.5,
            "senior": 8.0,
        }.get(level)
        if exp_cap is not None and float(exp_years) > exp_cap:
            score += 30
            reasons.append(f"Cấp bậc `{level}` nhưng yêu cầu tối thiểu {exp_years:.1f} năm kinh nghiệm.")

    # 3. Multi-domain generalist stacking in entry/mid roles
    if level in ("intern", "fresher", "junior", "middle") and len(tech_cats) >= 5:
        score += 20
        reasons.append(f"Ôm đồm {len(tech_cats)} mảng kỹ thuật khác nhau trong một vị trí `{level}`.")

    # 4. Seniority/leadership keywords inside entry-level title/JD
    low_txt = f"{title} {jd_text}".lower()
    if level in ("intern", "fresher", "junior") and any(
        kw in low_txt for kw in ("architect", "lead", "chịu trách nhiệm toàn bộ", "end-to-end ownership", "quản lý team")
    ):
        score += 20
        reasons.append("Vị trí cấp thấp nhưng yêu cầu trách nhiệm kiến trúc / dẫn dắt (Lead/Architect).")

    # 5. Optional offered salary vs model prediction [P10, P50]
    if offered_salary_m is not None and offered_salary_m > 0:
        if offered_salary_m < p10_m:
            score += 45
            reasons.append(
                f"Lương đề xuất ({offered_salary_m:.1f} tr) thấp hơn cận dưới P10 thị trường ({p10_m:.1f} tr) cho cùng cấu hình yêu cầu."
            )
        elif offered_salary_m < 0.80 * p50_m:
            score += 25
            reasons.append(
                f"Lương đề xuất ({offered_salary_m:.1f} tr) thấp hơn >20% so với trung vị dự kiến P50 ({p50_m:.1f} tr)."
            )

    score = min(100, score)
    if score >= 45:
        flag_level = "Đòi hỏi cao"
        flag_triggered = True
    elif score >= 20:
        flag_level = "Cảnh báo nhẹ"
        flag_triggered = True
    else:
        flag_level = "Hợp lý"
        flag_triggered = False

    if not reasons:
        reasons.append("Số lượng kỹ năng, kinh nghiệm và cấp bậc nằm trong vùng cân bằng của thị trường.")

    return {
        "flag_triggered": flag_triggered,
        "flag_level": flag_level,
        "score": score,
        "n_skills": n_skills,
        "n_tech_domains": len(tech_cats),
        "exp_cap_checked": LEVEL_RANK.get(level, -1),
        "reasons": reasons,
    }
