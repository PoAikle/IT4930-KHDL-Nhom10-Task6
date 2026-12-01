"""Main Streamlit application: Vietnam IT Job Market Dashboard & JD/Skill Salary Estimator."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.task6.data_service import Task6DataBundle, load_task6_data
from src.task6.predictor_wrapper import PredictorLoadStatus, load_salary_predictor
from src.task6.styles import inject_custom_css, render_brand_sidebar

st.set_page_config(
    page_title="Thị trường Tuyển dụng IT Việt Nam — Nhóm 10",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_data(show_spinner=False)
def _cached_data() -> Task6DataBundle:
    return load_task6_data(ROOT)


@st.cache_resource(show_spinner=False)
def _cached_predictor() -> PredictorLoadStatus:
    return load_salary_predictor()


def main() -> None:
    inject_custom_css()

    has_plotly = importlib.util.find_spec("plotly") is not None
    bundle = _cached_data()
    pred_status = _cached_predictor()

    with st.sidebar:
        render_brand_sidebar()

    page = st.radio(
        "Điều hướng",
        options=["market_dashboard", "salary_estimator"],
        format_func=lambda p: (
            "🗺️ Bản đồ Thị trường IT"
            if p == "market_dashboard"
            else "🎯 Định giá JD & Phân tích Kỹ năng"
        ),
        horizontal=True,
        label_visibility="collapsed",
        key="main_nav_page",
    )

    if not has_plotly:
        st.error("Thiếu thư viện `plotly` để hiển thị biểu đồ tương tác. Vui lòng cài đặt và tải lại trang:")
        st.code("pip install -r requirements_task6.txt", language="bash")
        return

    from src.task6.ui_dashboard_6a import render_dashboard_6a
    from src.task6.ui_estimator_6b import render_estimator_6b

    if page == "market_dashboard":
        render_dashboard_6a(bundle, pred_status)
    else:
        render_estimator_6b(bundle, pred_status)


if __name__ == "__main__":
    main()
