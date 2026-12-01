"""Dynamic 1-sentence Actionable Takeaway generators synchronized to active filters & persona (HR / Candidate)."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from src.task5.config import COMPANY_TYPE_VN, ROLE_VN, SITE_VN


def _norm_persona(persona: str) -> str:
    return "candidate" if str(persona).lower() in ("candidate", "ung_vien", "applicant") else "hr"


def takeaway_weekly_source(
    ts_df: pd.DataFrame,
    selected_sites: list[str] | None,
    only_core_7w: bool,
    granularity: str = "weekly",
    persona: str = "hr",
) -> str:
    p = _norm_persona(persona)
    if ts_df.empty:
        return "Chưa có dữ liệu chuỗi thời gian cho lựa chọn hiện tại — hãy bật ít nhất một nền tảng tuyển dụng."

    sites = [s for s in (selected_sites or ["itviec", "vietnamworks", "careerviet", "topdev"]) if s in ts_df.columns]
    totals = ts_df["total_selected"] if "total_selected" in ts_df.columns else ts_df[sites].sum(axis=1)
    peak_idx = int(totals.idxmax())
    peak_date = str(ts_df.loc[peak_idx, "period_start"])
    peak_val = int(totals.loc[peak_idx])
    avg_val = float(totals.mean())

    top_site = max(sites, key=lambda s: float(ts_df[s].sum())) if sites else "vietnamworks"
    top_site_vn = SITE_VN.get(top_site, top_site)
    top_share = (float(ts_df[top_site].sum()) / max(1.0, float(totals.sum()))) * 100.0
    unit = "tuần" if granularity == "weekly" else "ngày"
    scope_txt = "khung 7 tuần đồng bộ" if only_core_7w else "toàn chuỗi thu thập"

    if p == "hr":
        return (
            f"Trong {scope_txt}, nhu cầu đạt đỉnh {peak_val:,} tin ({unit} {peak_date}, TB {avg_val:.0f} tin/{unit}) "
            f"với {top_site_vn} chiếm {top_share:.0f}% — HR nên ưu tiên phân bổ ngân sách đăng tin trên {top_site_vn} và tránh dồn lịch vào tuần cao điểm cạnh tranh."
        )
    return (
        f"Trong {scope_txt}, nguồn tin đạt đỉnh {peak_val:,} tin ({unit} {peak_date}, TB {avg_val:.0f} tin/{unit}) "
        f"và {top_site_vn} dẫn đầu ({top_share:.0f}%) — ứng viên nên tập trung săn JD mới trên {top_site_vn} vào đầu tuần khi lượng đăng cao gấp ~7.7 lần cuối tuần."
    )


def takeaway_hot_cold(
    trend_df: pd.DataFrame,
    is_10w: bool,
    selected_roles: list[str] | None,
    persona: str = "hr",
) -> str:
    p = _norm_persona(persona)
    if trend_df.empty:
        return "Không đủ mẫu trong nhóm vị trí đang lọc để kiểm định tốc độ tăng trưởng hàng tuần."

    pct_col = "w12_10w_pct_change_wk" if is_10w else "pct_change_per_week"
    q_col = "w12_10w_q_bh_glm" if is_10w else "q_bh_glm"
    frame_txt = "10 tuần mở rộng" if is_10w else "7 tuần đồng bộ"

    focused = trend_df[trend_df["is_focused"] == True] if "is_focused" in trend_df.columns else pd.DataFrame()  # noqa: E712
    target_df = focused if not focused.empty else trend_df

    top_row = target_df.sort_values(pct_col, ascending=False).iloc[0]
    bot_row = target_df.sort_values(pct_col, ascending=True).iloc[0]
    top_role = str(top_row["role_vn"])
    top_pct = float(top_row[pct_col])
    top_q = float(top_row[q_col])
    sig_note = "có ý nghĩa thống kê (FDR < 0.05)" if top_q < 0.05 else "là tín hiệu thăm dò ngắn hạn (chưa vượt ngưỡng FDR 5%)"

    if not focused.empty and len(focused) == 1:
        if p == "hr":
            action = "cần chủ động mở rộng phễu ứng viên sớm" if top_pct > 0 else "có thể tối ưu chất lượng sàng lọc thay vì tuyển gấp"
            return f"Nhóm {top_role} biến động {top_pct:+.1f}%/tuần trên chuỗi {frame_txt} ({sig_note}) — HR {action}."
        action = "có dư địa tăng cơ hội phỏng vấn nếu nộp hồ sơ sớm" if top_pct > 0 else "nên chuẩn bị dự án nổi bật hơn do tốc độ mở mới đang chững lại"
        return f"Nhóm {top_role} biến động {top_pct:+.1f}%/tuần trên chuỗi {frame_txt} ({sig_note}) — ứng viên {action}."

    if p == "hr":
        return (
            f"Trên chuỗi {frame_txt}, {top_role} tăng nhanh nhất ({top_pct:+.1f}%/tuần, {sig_note}) trong khi {bot_row['role_vn']} ({float(bot_row[pct_col]):+.1f}%/tuần) hạ nhiệt — "
            f"HR nên ưu tiên kế hoạch nguồn ứng viên sớm cho {top_role}."
        )
    return (
        f"Trên chuỗi {frame_txt}, {top_role} dẫn đầu đà tăng ({top_pct:+.1f}%/tuần, {sig_note}) so với {bot_row['role_vn']} ({float(bot_row[pct_col]):+.1f}%/tuần) — "
        f"ứng viên định hướng {top_role} có lợi thế nhịp tuyển dụng thuận lợi hơn."
    )


def takeaway_forecast(
    forecast_df: pd.DataFrame,
    panel_scope: str,
    selected_roles: list[str] | None,
    persona: str = "hr",
) -> str:
    p = _norm_persona(persona)
    if forecast_df.empty:
        return "Chưa có chuỗi dự báo cho phạm vi này."

    focused = forecast_df[(forecast_df["is_focused"] == True) & (~forecast_df["is_total"])] if "is_focused" in forecast_df.columns else pd.DataFrame()  # noqa: E712
    row = focused.iloc[0] if not focused.empty else forecast_df.iloc[0]
    name = str(row["series_vn"])
    last_w = float(row["last_observed_week_jobs"])
    pt = float(row["forecast_point_jobs"])
    lo = float(row["pi80_low"])
    hi = float(row["pi80_high"])
    chg = ((pt - last_w) / max(1.0, last_w)) * 100.0
    scope_txt = "4 nền tảng" if panel_scope == "Post_Wave1_4Portals" else "ITviec & VietnamWorks"

    if p == "hr":
        return (
            f"Dự báo tuần tới ({scope_txt}) cho {name} đạt {pt:.1f} tin ({chg:+.1f}% so với tuần gần nhất {last_w:.0f} tin; KTC 80%: {lo:.0f}–{hi:.0f}) — "
            f"HR nên chuẩn bị công suất phỏng vấn tương ứng biên trên {hi:.0f} tin để không bị trễ phản hồi."
        )
    return (
        f"Dự báo tuần tới ({scope_txt}) cho {name} khoảng {pt:.1f} tin ({chg:+.1f}% so với {last_w:.0f} tin tuần trước; vùng 80%: {lo:.0f}–{hi:.0f}) — "
        f"ứng viên nên cập nhật CV sẵn sàng ngay đầu tuần để đón đợt mở tin mới."
    )


def takeaway_city_dist(
    city_df: pd.DataFrame,
    selected_cities: list[str] | None,
    persona: str = "hr",
) -> str:
    p = _norm_persona(persona)
    if city_df.empty or float(city_df["public_jobs"].sum()) <= 0:
        return "Phân khúc đang chọn có ít hơn 5 tin trên mỗi ô khu vực nên bị ẩn để tránh nhiễu — hãy nới rộng bộ lọc."

    top = city_df.sort_values("public_jobs", ascending=False).iloc[0]
    tot = float(city_df["public_jobs"].sum())
    share = (float(top["public_jobs"]) / max(1.0, tot)) * 100.0
    sup_total = int(city_df["suppressed_cells"].sum())

    if p == "hr":
        return (
            f"{top['city3']} chiếm {share:.1f}% lượng tin công khai ({int(top['public_jobs']):,}/{int(tot):,} tin, ẩn {sup_total} ô <5) — "
            f"HR tuyển ở khu vực khác nên cân nhắc chế độ Hybrid/Remote để tiếp cận nguồn nhân lực từ {top['city3']}."
        )
    return (
        f"{top['city3']} tập trung {share:.1f}% nhu cầu công khai ({int(top['public_jobs']):,} tin khớp bộ lọc) — "
        f"ứng viên muốn tối đa hóa số cơ hội phỏng vấn nên ưu tiên thị trường {top['city3']} hoặc vị trí Remote."
    )


def takeaway_demand_heatmap(
    cube_df: pd.DataFrame,
    selected_roles: list[str] | None,
    selected_cities: list[str] | None,
    persona: str = "hr",
) -> str:
    p = _norm_persona(persona)
    vis = cube_df[cube_df["n_jobs_public"].notna() & (cube_df["n_jobs_public"] > 0)]
    if vis.empty:
        return "Tất cả ô Vị trí × Khu vực trong bộ lọc hiện tại đều <5 tin (đã ẩn theo quy ước thống kê) — hãy mở rộng phạm vi lọc."

    grp = vis.groupby(["role_vn", "city3"], as_index=False)["n_jobs_public"].sum().sort_values("n_jobs_public", ascending=False)
    best = grp.iloc[0]
    n_sup = int(cube_df["suppress_lt5"].astype(bool).sum())

    if p == "hr":
        return (
            f"Điểm nóng tập trung mạnh nhất là {best['role_vn']} tại {best['city3']} ({int(best['n_jobs_public']):,} tin công khai; {n_sup} ô <5 ẩn) — "
            f"HR tuyển cùng phân khúc cần tạo lợi thế tốc độ phản hồi và gói đãi ngộ rõ ràng."
        )
    return (
        f"Tổ hợp có thanh khoản việc làm cao nhất trong bộ lọc là {best['role_vn']} tại {best['city3']} ({int(best['n_jobs_public']):,} tin) — "
        f"đây là cụm thị trường dễ tìm vị trí phù hợp nhất để ưu tiên ứng tuyển."
    )


def takeaway_hot_skills(
    hot_skills_df: pd.DataFrame,
    sort_by: str,
    selected_roles: list[str] | None,
    persona: str = "hr",
) -> str:
    p = _norm_persona(persona)
    if hot_skills_df.empty:
        return "Chưa có kỹ năng nào khớp nhóm lọc hiện tại."

    col = "ridge_pct_effect" if sort_by == "ridge_pct_effect" else "mean_abs_shap_log"
    top = hot_skills_df.sort_values(col, ascending=False).iloc[0]
    pos_top = hot_skills_df.sort_values("ridge_pct_effect", ascending=False).iloc[0]
    role_ctx = f" cho {', '.join(ROLE_VN.get(r, r) for r in selected_roles[:2])}" if selected_roles else ""

    if p == "hr":
        return (
            f"{top['skill_name']} đứng đầu bảng xếp hạng{role_ctx} (tín hiệu lương Ridge {float(top['ridge_pct_effect']):+.2f}%, nhóm {top['category_vn']}); "
            f"{pos_top['skill_name']} kéo biên lương mạnh nhất ({float(pos_top['ridge_pct_effect']):+.2f}%) — HR chỉ nên đưa vào mục 'bắt buộc' nếu dự án thực sự cần để tránh đội ngân sách."
        )
    return (
        f"{pos_top['skill_name']} ghi nhận tín hiệu chênh lệch lương dương nổi bật nhất ({float(pos_top['ridge_pct_effect']):+.2f}%){role_ctx} — "
        f"ứng viên nên ưu tiên tích lũy dự án thực tế gắn với {pos_top['skill_name']} để tăng sức nặng thương lượng lương."
    )


def takeaway_skill_scarcity(
    scarcity_df: pd.DataFrame,
    selected_roles: list[str] | None,
    persona: str = "hr",
) -> str:
    p = _norm_persona(persona)
    if scarcity_df.empty:
        return "Chưa có dữ liệu tính chỉ số khan hiếm cho bộ lọc hiện tại."

    target = scarcity_df[scarcity_df["in_selected_role"] == True] if (selected_roles and "in_selected_role" in scarcity_df.columns) else scarcity_df  # noqa: E712
    if target.empty:
        target = scarcity_df

    bottlenecks = target[target["quadrant_code"] == "bottleneck"]
    n_bn = len(bottlenecks)
    top_row = bottlenecks.iloc[0] if not bottlenecks.empty else target.iloc[0]
    role_txt = f" trong nhóm {', '.join(ROLE_VN.get(r, r) for r in selected_roles[:2])}" if selected_roles else ""

    if p == "hr":
        return (
            f"Phát hiện {n_bn} kỹ năng ở vùng 'Điểm nghẽn tuyển dụng'{role_txt}, dẫn đầu là {top_row['skill_name']} "
            f"(Scarcity {float(top_row['scarcity_index']):.0f}/100, Nhu cầu {float(top_row['demand_index']):.0f}/100, Ridge {float(top_row['ridge_pct_effect']):+.2f}%) — "
            f"HR nên tách riêng ngân sách ưu tiên hoặc upskill nội bộ thay vì kỳ vọng tuyển nhanh giá rẻ."
        )
    return (
        f"{top_row['skill_name']} là kỹ năng vừa khan hiếm ({float(top_row['scarcity_index']):.0f}/100) vừa có nhu cầu cao ({float(top_row['demand_index']):.0f}/100){role_txt} — "
        f"đây là đòn bẩy giá trị nhất để ứng viên tạo khác biệt và đòi hỏi mức đãi ngộ cao hơn mặt bằng."
    )


def takeaway_skill_network(
    nodes_df: pd.DataFrame,
    edges_df: pd.DataFrame,
    persona: str = "hr",
) -> str:
    p = _norm_persona(persona)
    if nodes_df.empty:
        return "Không đủ nút kỹ năng để dựng mạng liên kết trong bộ lọc hiện tại."

    hubs = nodes_df.sort_values(["degree", "ridge_pct"], ascending=[False, False]).head(3)
    hub_names = ", ".join(hubs["skill_name"].tolist())
    if p == "hr":
        return (
            f"Các kỹ năng hạt nhân kết nối rộng nhất ({len(nodes_df)} kỹ năng, {len(edges_df)} liên kết) là {hub_names} — "
            f"HR nên thiết kế JD theo cụm công nghệ liên kết tự nhiên thay vì ghép chéo các mảng rời rạc."
        )
    return (
        f"Nhóm kỹ năng trung tâm {hub_names} liên kết chéo nhiều vai trò nhất ({len(edges_df)} kết nối) — "
        f"ứng viên học theo cụm kỹ năng liền kề trên đồ thị sẽ mở rộng được nhiều vị trí ứng tuyển nhất."
    )


def takeaway_salary_heatmap(
    med_mat: pd.DataFrame,
    cnt_mat: pd.DataFrame,
    sal_df: pd.DataFrame,
    selected_roles: list[str] | None,
    persona: str = "hr",
) -> str:
    p = _norm_persona(persona)
    if sal_df.empty or med_mat.empty:
        return "Không có ô Vị trí × Cấp bậc nào đạt tối thiểu 5 tin công khai lương — hãy nới rộng bộ lọc."

    stacked = med_mat.stack()
    if stacked.empty:
        med_all = float(sal_df["salary_mid_m"].median())
        return (
            f"Phân khúc đang lọc có trung vị {med_all:.1f} tr VND (n={len(sal_df)}), nhưng từng ô chi tiết <5 tin đã ẩn để đảm bảo độ tin cậy."
        )

    best_idx = stacked.idxmax()
    best_val = float(stacked.loc[best_idx])
    med_all = float(sal_df["salary_mid_m"].median())
    if p == "hr":
        return (
            f"Mặt bằng trung vị phân khúc đạt {med_all:.1f} tr VND/tháng, cao nhất tại ô {best_idx[0]} × {best_idx[1]} ({best_val:.1f} tr) — "
            f"HR nên neo khung lương tuyển dụng quanh trung vị ô tương ứng để tránh hụt ứng viên chất lượng."
        )
    return (
        f"Trung vị thị trường của bộ lọc là {med_all:.1f} tr VND/tháng, đỉnh ở {best_idx[0]} × {best_idx[1]} ({best_val:.1f} tr) — "
        f"ứng viên dùng mốc ô này làm chuẩn tham chiếu khi đề xuất kỳ vọng lương."
    )


def takeaway_salary_box(
    sal_df: pd.DataFrame,
    group_col: str,
    persona: str = "hr",
) -> str:
    p = _norm_persona(persona)
    if sal_df.empty:
        return "Chưa có dữ liệu công khai lương khớp bộ lọc."

    grp = sal_df.groupby(group_col)["salary_mid_m"].agg(["count", "median", lambda s: float(s.quantile(0.75) - s.quantile(0.25))])
    grp.columns = ["n", "median", "iqr"]
    grp = grp[grp["n"] >= 3].sort_values("median", ascending=False)
    if grp.empty:
        return f"Số lượng mẫu công khai lương theo từng nhóm hiện <3 tin (tổng n={len(sal_df)}) — hãy mở rộng bộ lọc để so sánh phân phối."

    hi_name = str(grp.index[0])
    hi_med = float(grp.iloc[0]["median"])
    hi_iqr = float(grp.iloc[0]["iqr"])
    lo_name = str(grp.index[-1])
    lo_med = float(grp.iloc[-1]["median"])
    dim_txt = "cấp bậc" if "level" in group_col else "khu vực"

    if len(grp) == 1:
        return f"Nhóm {hi_name} (n={int(grp.iloc[0]['n'])}) có trung vị {hi_med:.1f} tr VND và độ trải IQR {hi_iqr:.1f} tr — biên độ chênh lệch lớn phản ánh khác biệt kỹ năng & loại công ty."

    gap = hi_med - lo_med
    if p == "hr":
        return (
            f"Theo {dim_txt}, {hi_name} dẫn đầu ({hi_med:.1f} tr, IQR {hi_iqr:.1f} tr), cao hơn {lo_name} ({lo_med:.1f} tr) tới +{gap:.1f} tr — "
            f"HR cần phân tầng band lương đủ rộng thay vì áp một mức cứng cho mọi ứng viên."
        )
    return (
        f"Theo {dim_txt}, {hi_name} trả trung vị {hi_med:.1f} tr (cao hơn {lo_name} +{gap:.1f} tr, độ trải IQR {hi_iqr:.1f} tr) — "
        f"ứng viên có thể nhắm phân vị trên nếu sở hữu kỹ năng khan hiếm."
    )


def takeaway_company_comparison(
    comp_df: pd.DataFrame,
    selected_company_types: list[str] | None,
    persona: str = "hr",
) -> str:
    p = _norm_persona(persona)
    valid = comp_df[~comp_df["sample_suppressed"].astype(bool)] if "sample_suppressed" in comp_df.columns else comp_df
    valid = valid.dropna(subset=["median_actual_m"])
    if valid.empty:
        return "Không có đủ dữ liệu kiểm định công khai cho loại công ty đang chọn."

    sel_set = set(selected_company_types or [])
    focused = valid[valid["subgroup"].isin(sel_set)] if sel_set else pd.DataFrame()
    top = valid.sort_values("median_actual_m", ascending=False).iloc[0]
    bot = valid[valid["subgroup"] != "unknown"].sort_values("median_actual_m", ascending=True)
    bot_row = bot.iloc[0] if not bot.empty else valid.iloc[-1]

    if "startup" in sel_set and focused.empty:
        return (
            "Nhóm Startup có <5 mẫu công khai lương trong Wave 1 nên ẩn trung vị OOF; hãy xem phần mô phỏng đối chứng bên dưới để ước lượng mức lương tham chiếu theo đúng vị trí của bạn."
        )

    if not focused.empty and len(focused) == 1:
        r = focused.iloc[0]
        delta = float(r.get("delta_vs_market_m", 0.0))
        if p == "hr":
            return (
                f"Khối {r['company_type_vn']} (n={int(r['n'])}) có trung vị thực tế {float(r['median_actual_m']):.1f} tr ({delta:+.1f} tr so với thị trường, MAE {float(r['mae_m']):.1f} tr) — "
                f"HR khối này cần đối chiếu trực tiếp với {top['company_type_vn']} ({float(top['median_actual_m']):.1f} tr) khi cạnh tranh nhân sự cấp cao."
            )
        return (
            f"Khối {r['company_type_vn']} (n={int(r['n'])}) trả trung vị {float(r['median_actual_m']):.1f} tr ({delta:+.1f} tr so với toàn thị trường, P50 mô hình {float(r['median_pred_p50_m']):.1f} tr) — "
            f"ứng viên nên cân nhắc giữa biên lương và độ phân tán {float(r['mean_width_m']):.0f} tr của nhóm này."
        )

    if p == "hr":
        return (
            f"{top['company_type_vn']} dẫn đầu trung vị thực tế ({float(top['median_actual_m']):.1f} tr) cao hơn {bot_row['company_type_vn']} ({float(bot_row['median_actual_m']):.1f} tr) "
            f"+{float(top['median_actual_m']) - float(bot_row['median_actual_m']):.1f} tr — HR ở nhóm lương thấp hơn cần bù đắp bằng phúc lợi, lộ trình học hoặc làm việc linh hoạt."
        )
    return (
        f"Mặt bằng lương thực tế cao nhất thuộc về {top['company_type_vn']} ({float(top['median_actual_m']):.1f} tr), tiếp theo là Product/Outsourcing/Ngân hàng (~37.5–38 tr) — "
        f"ứng viên muốn tối ưu thu nhập tiền mặt nên ưu tiên các khối doanh nghiệp này."
    )


def takeaway_company_drilldown(
    drilldown: dict[str, Any],
    selected_company_types: list[str] | None,
    persona: str = "hr",
) -> str:
    p = _norm_persona(persona)
    cf = drilldown.get("counterfactual_rows", [])
    ctx = drilldown.get("counterfactual_context", {})
    if not cf:
        return "Mô hình chưa khả dụng để chạy mô phỏng đối chứng theo từng loại công ty."

    best = cf[0]
    worst = cf[-1]
    spread = float(best["p50_m"]) - float(worst["p50_m"])
    prof = f"{ctx.get('level_vn', '')} {ctx.get('role_vn', '')} ({ctx.get('city3', '')})".strip()

    if selected_company_types:
        sel_rows = [r for r in cf if r["company_type"] in set(selected_company_types)]
        if sel_rows:
            cur = sel_rows[0]
            if p == "hr":
                return (
                    f"Với cùng hồ sơ {prof}, khối {cur['company_type_vn']} dự kiến trả P50 {cur['p50_m']:.1f} tr (vùng {cur['p10_m']:.1f}–{cur['p90_m']:.1f} tr, chênh {cur['delta_vs_avg_m']:+.1f} tr so với TB 6 loại hình) — "
                    f"dùng mốc này làm chuẩn kiểm tra độ cạnh tranh offer."
                )
            return (
                f"Cùng hồ sơ {prof}, khối {cur['company_type_vn']} dự kiến ở mức {cur['p50_m']:.1f} tr (P10–P90: {cur['p10_m']:.1f}–{cur['p90_m']:.1f} tr), "
                f"chênh {cur['p50_m'] - best['p50_m']:+.1f} tr so với nhóm trả cao nhất ({best['company_type_vn']})."
            )

    if p == "hr":
        return (
            f"Kiểm soát cố định hồ sơ {prof}, chênh lệch lương P50 giữa {best['company_type_vn']} ({best['p50_m']:.1f} tr) và {worst['company_type_vn']} ({worst['p50_m']:.1f} tr) đạt {spread:.1f} tr — "
            f"HR nên benchmark đúng theo loại hình doanh nghiệp cùng phân khúc."
        )
    return (
        f"Cùng một bộ kỹ năng cho {prof}, chuyển từ {worst['company_type_vn']} ({worst['p50_m']:.1f} tr) sang {best['company_type_vn']} ({best['p50_m']:.1f} tr) có thể tăng kỳ vọng lương thêm ~{spread:.1f} tr/tháng."
    )


def takeaway_estimator_interval(
    prediction: dict[str, Any],
    over_demanding: dict[str, Any],
    offered_salary_m: float | None,
    persona: str = "hr",
) -> str:
    p = _norm_persona(persona)
    p10, p50, p90 = float(prediction["p10_m"]), float(prediction["p50_m"]), float(prediction["p90_m"])
    flag_lv = str(over_demanding.get("flag_level", "Hợp lý"))

    if offered_salary_m is not None and offered_salary_m > 0:
        if offered_salary_m < p10:
            if p == "hr":
                return f"Mức đề xuất {offered_salary_m:.1f} tr thấp hơn cận dưới P10 ({p10:.1f} tr) và cờ '{flag_lv}' — HR cần tăng ngân sách lên tối thiểu {p10:.1f}–{p50:.1f} tr hoặc cắt bớt yêu cầu kỹ năng."
            return f"Mức lương JD {offered_salary_m:.1f} tr thấp hơn đáy thị trường P10 ({p10:.1f} tr) — ứng viên có cơ sở vững chắc để thương lượng lên vùng {p50:.1f} tr hoặc cân nhắc cơ hội khác."
        if offered_salary_m > p90:
            if p == "hr":
                return f"Mức đề xuất {offered_salary_m:.1f} tr vượt cận trên P90 ({p90:.1f} tr) — ngân sách rất cạnh tranh, HR có thể nâng tiêu chuẩn bài đánh giá chuyên môn."
            return f"Mức lương {offered_salary_m:.1f} tr vượt đỉnh thị trường P90 ({p90:.1f} tr) — đây là offer rất hấp dẫn, cần chuẩn bị kỹ vòng hệ thống và phỏng vấn sâu."
        pos_txt = "trên trung vị" if offered_salary_m >= p50 else "dưới trung vị"
        return f"Mức đề xuất {offered_salary_m:.1f} tr nằm trong khoảng thị trường [{p10:.1f}–{p90:.1f} tr] ({pos_txt} P50 {p50:.1f} tr, đánh giá '{flag_lv}') — đủ cơ sở tiến hành đàm phán trong vùng mục tiêu."

    if p == "hr":
        return f"Khoảng ngân sách hợp lý cho hồ sơ này là {p10:.1f}–{p90:.1f} tr (trung vị {p50:.1f} tr, độ tin cậy {prediction['confidence_tier']}) — nên công khai khung gần {p50:.1f} tr để tăng tỷ lệ ứng tuyển chất lượng."
    return f"Mức lương kỳ vọng hợp lý trên thị trường là {p50:.1f} tr (biên đàm phán {p10:.1f}–{p90:.1f} tr) — ứng viên có thể đặt mục tiêu mở đầu quanh {p50:.1f}–{(p50 + p90) / 2:.1f} tr nếu khớp tốt kỹ năng cốt lõi."


def takeaway_estimator_shap(
    prediction: dict[str, Any],
    skill_gap: dict[str, Any],
    persona: str = "hr",
) -> str:
    p = _norm_persona(persona)
    pos = prediction.get("top_positive_drivers") or []
    neg = prediction.get("top_negative_drivers") or []
    missing_core = skill_gap.get("missing_core_skills") or []

    top_pos_txt = f"{pos[0]['label']} ({pos[0]['approx_pct']:+.1f}%)" if pos else "chưa nổi bật"
    top_neg_txt = f"{neg[0]['label']} ({neg[0]['approx_pct']:+.1f}%)" if neg else "không đáng kể"

    if p == "hr":
        return (
            f"Yếu tố đẩy ngân sách mạnh nhất là {top_pos_txt}, trong khi yếu tố kéo giảm là {top_neg_txt} — "
            f"HR nên kiểm tra lại xem yêu cầu đẩy lương cao nhất có thực sự bắt buộc cho vị trí này hay không."
        )
    miss_hint = f"và bổ sung {missing_core[0]['skill_name']}" if missing_core else "và nhấn mạnh các kỹ năng lõi đã đạt"
    return (
        f"Điểm cộng lớn nhất của hồ sơ là {top_pos_txt} (kéo giảm: {top_neg_txt}) — "
        f"ứng viên nên làm nổi bật lợi thế này trong CV {miss_hint} để tiến sát vùng P75–P90."
    )
