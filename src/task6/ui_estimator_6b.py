"""Streamlit UI for JD / Skill Salary Estimator, Missing Skills & Over-Demanding Flag."""

from __future__ import annotations

import streamlit as st

from src.task5.config import CITY3_ORDER, COMPANY_TYPE_VN, LEVEL_ORDER, LEVEL_VN, ROLE_VN, SITE_VN
from src.task6.charts import make_shap_drivers_chart, make_task6b_interval_chart
from src.task6.data_service import Task6DataBundle
from src.task6.predictor_wrapper import (
    PredictorLoadStatus,
    get_selectable_skills,
    run_task6b_jd_analysis,
    run_task6b_skills_analysis,
)
from src.task6.skill_analytics import build_hot_skills_df, skill_label
from src.task6.insights import takeaway_estimator_interval, takeaway_estimator_shap
from src.task6.styles import render_page_hero, render_skill_chips, render_takeaway

WORK_MODE_VN = {
    "onsite": "Tại văn phòng (Onsite)",
    "hybrid": "Kết hợp (Hybrid)",
    "remote": "Từ xa (Remote)",
    "unknown": "Chưa xác định",
}

SAMPLE_JDS = {
    "Senior Backend Java (TP.HCM)": {
        "title": "Senior Java Backend Engineer (Spring Boot, Microservices)",
        "jd": (
            "We are looking for a Senior Backend Engineer with 4 to 6 years of experience in Java, Spring Boot, "
            "REST API, SQL, Microservices, PostgreSQL, Redis, Kafka, Docker, Git, and AWS in Ho Chi Minh City. "
            "Net salary negotiable with strong system design skills."
        ),
        "city": "Hồ Chí Minh",
        "offered": 50.0,
    },
    "Fresher Data Analyst (Hà Nội)": {
        "title": "Fresher Data Analyst",
        "jd": (
            "Tuyển Fresher Data Analyst tại Hà Nội. Yêu cầu 0-1 năm kinh nghiệm, thành thạo SQL, Excel, Power BI. "
            "Biết Python hoặc Tableau là một lợi thế."
        ),
        "city": "Hà Nội",
        "offered": 12.0,
    },
    "JD 'Đòi hỏi cao' (Junior nhưng yêu cầu dày đặc)": {
        "title": "Junior Fullstack Developer",
        "jd": (
            "Tuyển Junior Developer tại TP.HCM yêu cầu 4 năm kinh nghiệm. Thành thạo React, Angular, Node.js, "
            "Java, Spring Boot, Python, Docker, Kubernetes, AWS, Terraform, PostgreSQL, MongoDB, Kafka, CI/CD, "
            "Microservices và chịu trách nhiệm kiến trúc hệ thống end-to-end, lead team kỹ thuật."
        ),
        "city": "Hồ Chí Minh",
        "offered": 14.0,
    },
}


def _render_result_panel(result: dict, offered_salary_m: float | None = None, key_prefix: str = "est") -> None:
    pred = result["prediction"]
    gap = result["skill_gap"]
    flag = result["over_demanding"]
    total_ms = result["total_latency_ms"]

    st.divider()
    st.markdown("### Kết quả ước lượng & Chẩn đoán")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Cận dưới (P10)", f"{pred['p10_m']:.1f} tr")
    m2.metric("Trung vị dự kiến (P50)", f"{pred['p50_m']:.1f} tr")
    m3.metric("Cận trên (P90)", f"{pred['p90_m']:.1f} tr")
    m4.metric("Độ tin cậy", pred["confidence_tier"])

    inf = pred["inferred_inputs"]
    exp_txt = f"{inf['exp_min_years']} năm" if inf["exp_min_years"] is not None else "Chưa rõ"
    wm_txt = WORK_MODE_VN.get(inf["work_mode_clean"], inf["work_mode_clean"])
    st.caption(
        f"**Hồ sơ nhận diện:** {ROLE_VN.get(inf['role_group'], inf['role_group'])} · "
        f"{LEVEL_VN.get(inf['level_norm'], inf['level_norm'])} · "
        f"Kinh nghiệm: {exp_txt} · {inf['city3']} · {wm_txt} · "
        f"Thời gian xử lý: {total_ms:.0f} ms"
    )

    # Flag "đòi hỏi cao"
    if flag["flag_level"] == "Đòi hỏi cao":
        st.error(
            f"🚩 **Cảnh báo: {flag['flag_level']}** (Điểm rủi ro: {flag['score']}/100)\n\n"
            + "\n".join(f"- {r}" for r in flag["reasons"])
        )
    elif flag["flag_level"] == "Cảnh báo nhẹ":
        st.warning(
            f"⚠️ **{flag['flag_level']}** (Điểm rủi ro: {flag['score']}/100)\n\n"
            + "\n".join(f"- {r}" for r in flag["reasons"])
        )
    else:
        st.success(f"✅ **Mức độ yêu cầu: {flag['flag_level']}** — " + " ".join(flag["reasons"]))

    for w in pred.get("warnings", []):
        st.info(f"ℹ️ {w}")

    # Plotly interval + SHAP charts
    persona = st.session_state.get("st_persona_mode", "hr")
    c_chart1, c_chart2 = st.columns([1.05, 1.0], gap="large")
    with c_chart1:
        st.plotly_chart(
            make_task6b_interval_chart(
                pred["p10_m"],
                pred["p50_m"],
                pred["p90_m"],
                offered_salary_m=offered_salary_m,
                itviec_benchmark_m=pred.get("itviec_benchmark_m"),
            ),
            use_container_width=True,
            key=f"chart_{key_prefix}_interval",
        )
        render_takeaway(takeaway_estimator_interval(pred, flag, offered_salary_m, persona), persona)
    with c_chart2:
        st.plotly_chart(
            make_shap_drivers_chart(pred.get("top_positive_drivers", []), pred.get("top_negative_drivers", [])),
            use_container_width=True,
            key=f"chart_{key_prefix}_shap",
        )
        render_takeaway(takeaway_estimator_shap(pred, gap, persona), persona)

    # Skill Gap Analysis
    st.markdown(f"#### Phân tích kỹ năng — {gap['role_vn']} ({LEVEL_VN.get(gap['level_norm'], gap['level_norm'])})")
    g1, g2, g3 = st.columns(3, gap="large")
    with g1:
        st.metric("Độ phủ kỹ năng cốt lõi", f"{gap['core_match_pct']:.0f}%")
        if gap["matched_skills"]:
            st.markdown("**Kỹ năng đã khớp:**")
            render_skill_chips([s["skill_name"] for s in gap["matched_skills"]], variant="match")
        elif pred["extracted_skills"]:
            st.markdown("**Kỹ năng nhận diện được:**")
            render_skill_chips([skill_label(s) for s in pred["extracted_skills"]], variant="match")
        else:
            st.caption("Chưa nhận diện được kỹ năng chuẩn hóa nào.")

    with g2:
        st.markdown("**Kỹ năng cốt lõi còn thiếu (ưu tiên bổ sung):**")
        if gap["missing_core_skills"]:
            labels = [
                f"{sk['skill_name']} ({sk['salary_signal_pct']:+.1f}%)"
                if abs(sk["salary_signal_pct"]) >= 0.2
                else sk["skill_name"]
                for sk in gap["missing_core_skills"]
            ]
            render_skill_chips(labels, variant="missing")
        else:
            st.success("Đã phủ đủ các kỹ năng cốt lõi cho nhóm vị trí này.")

    with g3:
        st.markdown("**Kỹ năng nâng cao gợi ý:**")
        if gap["missing_bonus_skills"]:
            labels = [
                f"{sk['skill_name']} ({sk['salary_signal_pct']:+.1f}%)"
                if abs(sk["salary_signal_pct"]) >= 0.2
                else sk["skill_name"]
                for sk in gap["missing_bonus_skills"][:6]
            ]
            render_skill_chips(labels, variant="bonus")
        else:
            st.success("Đã phủ tốt các kỹ năng mở rộng.")


def render_estimator_6b(bundle: Task6DataBundle, pred_status: PredictorLoadStatus) -> None:
    """Render interactive JD / Skill salary estimator."""
    with st.sidebar:
        st.markdown('<div class="sidebar-section-title">Hướng dẫn nhanh</div>', unsafe_allow_html=True)
        st.markdown(
            "1. **Phân tích từ JD:** Dán mô tả công việc hoặc chọn JD mẫu để ước lượng khoảng lương **P10 – P50 – P90**.\n"
            "2. **Ước lượng từ kỹ năng:** Chọn vị trí, cấp bậc và bộ kỹ năng hiện có để kiểm tra mức lương và kỹ năng còn thiếu.\n"
            "3. **Cảnh báo đòi hỏi cao:** Tự động phát hiện JD yêu cầu vượt chuẩn so với cấp bậc hoặc mức lương đề xuất."
        )
        st.divider()
        st.caption("🔒 Xử lý trực tiếp trên bộ nhớ tạm, không lưu văn bản JD.")

    render_page_hero(
        "Định giá JD & Phân tích Kỹ năng",
        "Ước lượng khoảng lương thị trường [P10 – P50 – P90], phát hiện kỹ năng còn thiếu và cảnh báo JD đòi hỏi quá mức.",
    )
    st.markdown(
        '<div class="subtle-pill">🔒 Xử lý tức thời trên RAM — không lưu văn bản JD hay dữ liệu cá nhân</div>',
        unsafe_allow_html=True,
    )

    if not pred_status.available:
        st.warning(
            "Chưa thể kích hoạt mô hình dự đoán lương trên môi trường hiện tại.\n\n"
            f"Chi tiết: {pred_status.error_message}"
        )
        st.code("pip install -r requirements_task6.txt", language="bash")
        return

    predictor = pred_status.predictor
    hot_skills = build_hot_skills_df(bundle.feature_importance)

    tab_jd, tab_skills = st.tabs([
        "📝 Phân tích từ JD",
        "🛠️ Ước lượng từ danh sách kỹ năng",
    ])

    with tab_jd:
        c_sample, c_clear = st.columns([3.2, 1.0])
        with c_sample:
            chosen_sample = st.selectbox(
                "Chọn nhanh JD mẫu",
                options=["— Tự nhập JD —"] + list(SAMPLE_JDS.keys()),
            )
        with c_clear:
            st.markdown("<div style='height: 1.75rem'></div>", unsafe_allow_html=True)
            if st.button("🧹 Xóa nội dung", use_container_width=True):
                st.session_state["jd_title_input"] = ""
                st.session_state["jd_text_input"] = ""
                st.session_state["jd_offered_input"] = 0.0
                st.session_state["_last_sample"] = None

        if chosen_sample != "— Tự nhập JD —" and st.session_state.get("_last_sample") != chosen_sample:
            s_obj = SAMPLE_JDS[chosen_sample]
            st.session_state["jd_title_input"] = s_obj["title"]
            st.session_state["jd_text_input"] = s_obj["jd"]
            st.session_state["jd_offered_input"] = float(s_obj["offered"])
            st.session_state["_last_sample"] = chosen_sample

        jd_title = st.text_input(
            "Tiêu đề công việc (tùy chọn)",
            key="jd_title_input",
            placeholder="VD: Senior Backend Engineer (Python, AWS)",
        )
        jd_text = st.text_area(
            "Nội dung mô tả công việc (JD)",
            key="jd_text_input",
            height=165,
            placeholder="Dán yêu cầu công việc, kỹ năng, số năm kinh nghiệm, địa điểm...",
        )

        col1, col2, col3, col4 = st.columns(4)
        with col1:
            jd_city = st.selectbox(
                "Khu vực",
                options=[""] + CITY3_ORDER,
                format_func=lambda c: "Tự nhận diện từ JD" if c == "" else c,
            )
        with col2:
            jd_site = st.selectbox(
                "Nền tảng tham chiếu",
                options=["market_blend", "itviec", "vietnamworks", "careerviet", "topdev"],
                format_func=lambda s: SITE_VN.get(s, s),
            )
        with col3:
            jd_company = st.selectbox(
                "Loại công ty",
                options=list(COMPANY_TYPE_VN.keys()),
                index=list(COMPANY_TYPE_VN.keys()).index("unknown"),
                format_func=lambda k: COMPANY_TYPE_VN.get(k, k),
            )
        with col4:
            offered_sal = st.number_input(
                "Lương JD đề xuất (tr VND, 0 nếu ẩn)",
                min_value=0.0,
                max_value=300.0,
                step=1.0,
                key="jd_offered_input",
            )

        if st.button("🚀 Dự đoán lương & Phân tích JD", type="primary"):
            if not (jd_text.strip() or jd_title.strip()):
                st.warning("Vui lòng nhập tiêu đề hoặc dán nội dung JD trước khi phân tích.")
            else:
                res = run_task6b_jd_analysis(
                    predictor=predictor,
                    jd_text=jd_text,
                    title=jd_title,
                    city=jd_city,
                    company_type=jd_company,
                    site=jd_site,
                    offered_salary_m=offered_sal if offered_sal > 0 else None,
                    hot_skills_df=hot_skills,
                )
                st.session_state["task6b_last_jd_result"] = (res, offered_sal if offered_sal > 0 else None)

        if "task6b_last_jd_result" in st.session_state:
            r_obj, off_val = st.session_state["task6b_last_jd_result"]
            _render_result_panel(r_obj, offered_salary_m=off_val, key_prefix="jd")

    with tab_skills:
        skill_pairs = get_selectable_skills(predictor)
        all_skill_ids = [sid for sid, _ in skill_pairs]

        c1, c2, c3 = st.columns(3)
        with c1:
            sk_role = st.selectbox("Nhóm vị trí", options=list(ROLE_VN.keys()), format_func=lambda r: ROLE_VN.get(r, r))
        with c2:
            sk_level = st.selectbox(
                "Cấp bậc",
                options=LEVEL_ORDER,
                index=LEVEL_ORDER.index("junior"),
                format_func=lambda lv: LEVEL_VN.get(lv, lv),
            )
        with c3:
            sk_exp = st.number_input("Số năm kinh nghiệm", min_value=0.0, max_value=25.0, value=2.0, step=0.5)

        c4, c5, c6, c7 = st.columns(4)
        with c4:
            sk_city = st.selectbox("Khu vực làm việc", options=CITY3_ORDER)
        with c5:
            sk_wm = st.selectbox(
                "Hình thức làm việc",
                options=["onsite", "hybrid", "remote", "unknown"],
                format_func=lambda w: WORK_MODE_VN.get(w, w),
            )
        with c6:
            sk_comp = st.selectbox(
                "Loại công ty",
                options=list(COMPANY_TYPE_VN.keys()),
                index=list(COMPANY_TYPE_VN.keys()).index("unknown"),
                format_func=lambda k: COMPANY_TYPE_VN.get(k, k),
                key="sk_company_type",
            )
        with c7:
            sk_offered = st.number_input("Lương kỳ vọng (tr VND, 0 = bỏ qua)", min_value=0.0, max_value=300.0, value=0.0, step=1.0)

        sel_skills = st.multiselect(
            "Chọn các kỹ năng hiện có",
            options=all_skill_ids,
            default=["python", "sql", "git"] if "python" in all_skill_ids else [],
            format_func=skill_label,
            placeholder="Tìm và chọn kỹ năng...",
        )
        extra_skills_txt = st.text_input(
            "Bổ sung kỹ năng khác (cách nhau bởi dấu phẩy)",
            placeholder="VD: Spring Boot, Docker, AWS",
        )

        if st.button("✨ Ước lượng lương & Kiểm tra kỹ năng", type="primary"):
            combined = list(sel_skills) + [x.strip() for x in extra_skills_txt.split(",") if x.strip()]
            res_sk = run_task6b_skills_analysis(
                predictor=predictor,
                role_group=sk_role,
                level_norm=sk_level,
                exp_min_years=sk_exp,
                city=sk_city,
                skills=combined,
                work_mode=sk_wm,
                company_type=sk_comp,
                offered_salary_m=sk_offered if sk_offered > 0 else None,
                hot_skills_df=hot_skills,
            )
            st.session_state["task6b_last_skill_result"] = (res_sk, sk_offered if sk_offered > 0 else None)

        if "task6b_last_skill_result" in st.session_state:
            r_obj, off_val = st.session_state["task6b_last_skill_result"]
            _render_result_panel(r_obj, offered_salary_m=off_val, key_prefix="skills")
