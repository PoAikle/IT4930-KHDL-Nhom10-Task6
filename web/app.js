/* Frontend controller for Vietnam IT Job Market Web App (Task 6 — Nhóm 10) */

(function () {
  const DEFAULT_SITES = ["itviec", "vietnamworks", "careerviet", "topdev"];

  const state = {
    meta: null,
    dashboard: null,
    activeModule: "market",
    activeTab: "trends",
    persona: "hr",
    filters: {
      roles: [],
      levels: [],
      cities: [],
      company_types: [],
      sites: [...DEFAULT_SITES],
      only_core_7w: true,
      granularity: "weekly",
      panel_mode: "7w",
      only_selected_roles_trend: false,
      forecast_scope: "Post_Wave1_4Portals",
      skill_sort: "scarcity_index",
      skill_top_n: 20,
      skill_categories: [],
      network_max_nodes: 36,
    },
    selectedEstSkills: ["python", "sql", "git"],
    lastEstResult: null,
    lastEstPayload: null,
    lastEstMode: "jd",
  };

  let fetchSeq = 0;

  function showToast(msg) {
    const box = document.getElementById("toast-box");
    if (!box) return;
    box.textContent = msg;
    box.classList.remove("hidden");
    clearTimeout(box._timer);
    box._timer = setTimeout(() => box.classList.add("hidden"), 3200);
  }

  function escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function renderTakeaway(elId, text) {
    const el = document.getElementById(elId);
    if (!el) return;
    const isHr = state.persona === "hr";
    el.className = `takeaway-bar ${isHr ? "persona-hr" : "persona-candidate"}`;
    const badge = isHr ? "HR ACTION" : "ỨNG VIÊN";
    el.innerHTML = `<span class="takeaway-badge">${badge}</span><span>${escapeHtml(text || "—")}</span>`;
  }

  /* ---------------- CUSTOM MULTI-SELECT ---------------- */
  function buildMultiSelect(filterKey, options, placeholder) {
    const wrap = document.querySelector(`.ms-wrap[data-filter="${filterKey}"]`);
    if (!wrap) return;
    const trigger = wrap.querySelector(".ms-trigger");
    const dropdown = wrap.querySelector(".ms-dropdown");

    dropdown.innerHTML = `
      <input type="text" class="ms-search" placeholder="Tìm nhanh..." />
      <div class="ms-list"></div>
      <div class="ms-footer">
        <button type="button" data-act="all">Chọn tất cả</button>
        <button type="button" data-act="clear">Xóa chọn</button>
      </div>
    `;

    const searchInput = dropdown.querySelector(".ms-search");
    const listEl = dropdown.querySelector(".ms-list");

    function renderList(query = "") {
      const q = query.trim().toLowerCase();
      const selected = new Set(state.filters[filterKey]);
      const filtered = options.filter((o) => o.label.toLowerCase().includes(q) || o.id.toLowerCase().includes(q));
      listEl.innerHTML = filtered
        .map(
          (o) => `
          <label class="ms-option">
            <input type="checkbox" value="${escapeHtml(o.id)}" ${selected.has(o.id) ? "checked" : ""} />
            <span>${escapeHtml(o.label)}</span>
          </label>`
        )
        .join("");

      listEl.querySelectorAll('input[type="checkbox"]').forEach((chk) => {
        chk.addEventListener("change", () => {
          const set = new Set(state.filters[filterKey]);
          if (chk.checked) set.add(chk.value);
          else set.delete(chk.value);
          // Prevent zero sites
          if (filterKey === "sites" && set.size === 0) {
            chk.checked = true;
            showToast("Cần giữ ít nhất 1 nền tảng tuyển dụng.");
            return;
          }
          state.filters[filterKey] = Array.from(set);
          updateMultiSelectLabel(filterKey, options, placeholder);
          refreshDashboard();
        });
      });
    }

    searchInput.addEventListener("input", () => renderList(searchInput.value));
    dropdown.querySelector('[data-act="all"]').addEventListener("click", () => {
      state.filters[filterKey] = options.map((o) => o.id);
      renderList(searchInput.value);
      updateMultiSelectLabel(filterKey, options, placeholder);
      refreshDashboard();
    });
    dropdown.querySelector('[data-act="clear"]').addEventListener("click", () => {
      state.filters[filterKey] = filterKey === "sites" ? [...DEFAULT_SITES] : [];
      renderList(searchInput.value);
      updateMultiSelectLabel(filterKey, options, placeholder);
      refreshDashboard();
    });

    trigger.addEventListener("click", (e) => {
      e.stopPropagation();
      const wasOpen = wrap.classList.contains("open");
      document.querySelectorAll(".ms-wrap.open").forEach((el) => el.classList.remove("open"));
      if (!wasOpen) {
        wrap.classList.add("open");
        searchInput.value = "";
        renderList("");
        searchInput.focus();
      }
    });

    renderList("");
    updateMultiSelectLabel(filterKey, options, placeholder);
  }

  function updateMultiSelectLabel(filterKey, options, placeholder) {
    const wrap = document.querySelector(`.ms-wrap[data-filter="${filterKey}"]`);
    if (!wrap) return;
    const valEl = wrap.querySelector(".ms-value");
    const sel = state.filters[filterKey] || [];
    const map = new Map(options.map((o) => [o.id, o.label]));

    if (filterKey === "sites") {
      if (sel.length === options.length) {
        valEl.textContent = "4 nền tảng";
        wrap.classList.remove("has-selection");
      } else {
        valEl.textContent = sel.map((id) => map.get(id) || id).join(", ");
        wrap.classList.add("has-selection");
      }
      return;
    }

    if (sel.length === 0) {
      valEl.textContent = placeholder;
      wrap.classList.remove("has-selection");
    } else if (sel.length === 1) {
      valEl.textContent = map.get(sel[0]) || sel[0];
      wrap.classList.add("has-selection");
    } else {
      valEl.textContent = `${map.get(sel[0]) || sel[0]} (+${sel.length - 1})`;
      wrap.classList.add("has-selection");
    }
  }

  document.addEventListener("click", (e) => {
    if (!e.target.closest(".ms-wrap")) {
      document.querySelectorAll(".ms-wrap.open").forEach((el) => el.classList.remove("open"));
    }
  });

  /* ---------------- DASHBOARD FETCH & RENDER ---------------- */
  async function refreshDashboard() {
    const seq = ++fetchSeq;
    const body = {
      ...state.filters,
      persona: state.persona,
    };
    try {
      const resp = await fetch("/api/dashboard", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const data = await resp.json();
      if (seq !== fetchSeq) return;
      state.dashboard = data;
      renderDashboard(data);
    } catch (err) {
      console.error(err);
      showToast("Lỗi tải dữ liệu dashboard từ backend.");
    }
  }

  function applyPersonaChrome(data) {
    const isCand = state.persona === "candidate";

    // Executive brief banner (above the fold)
    const brief = document.getElementById("persona-brief-banner");
    const briefTag = document.getElementById("persona-brief-tag");
    const briefText = document.getElementById("persona-brief-text");
    if (brief && briefTag && briefText) {
      brief.className = `persona-brief ${isCand ? "persona-candidate" : "persona-hr"}`;
      briefTag.textContent = isCand ? "GÓC NHÌN ỨNG VIÊN" : "GÓC NHÌN HR / TUYỂN DỤNG";
      if (data) {
        const medTxt = data.kpis.median_salary_m != null ? `${data.kpis.median_salary_m.toFixed(1)} tr` : "—";
        const topSk = data.skills.scarcity.top_table?.[0]?.skill_name || "kỹ năng cốt lõi";
        briefText.textContent = isCand
          ? `Tối ưu tìm việc & thương lượng lương: Trung vị phân khúc đang ở mức ${medTxt}/tháng; ưu tiên trau dồi ${topSk} cùng nhóm kỹ năng đòn bẩy (${data.kpis.bottleneck_skills_count} kỹ năng) để nâng offer.`
          : `Tối ưu kế hoạch tuyển dụng & ngân sách: Phân khúc có trung vị ${medTxt}/tháng và ${data.kpis.bottleneck_skills_count} kỹ năng điểm nghẽn (dẫn đầu: ${topSk}) cần mở rộng biên lương hoặc chủ động sourcing sớm.`;
      }
    }

    // 5th KPI card
    const kLbl = document.getElementById("kpi-persona-label");
    const kVal = document.getElementById("kpi-bottleneck-count");
    const kSub = document.getElementById("kpi-persona-sub");
    if (kLbl && kVal && kSub) {
      kLbl.textContent = isCand ? "Kỹ năng đòn bẩy lương" : "Kỹ năng điểm nghẽn (HR)";
      kSub.textContent = isCand ? "Nên ưu tiên học để tăng offer" : "Nhu cầu cao × Khan hiếm cao";
      kVal.classList.toggle("accent-forest", isCand);
      kVal.classList.toggle("accent-terracotta", !isCand);
    }

    // Tab 3 label & Scarcity hero copy
    const tabSk = document.getElementById("tab-btn-skills");
    if (tabSk) tabSk.textContent = isCand ? "Kỹ năng & Đòn bẩy lương" : "Kỹ năng & Khan hiếm (HR)";

    const heroCard = document.getElementById("scarcity-hero-card");
    const heroKicker = document.getElementById("scarcity-card-kicker");
    const heroTitle = document.getElementById("scarcity-card-title");
    const heroDesc = document.getElementById("scarcity-card-desc");
    if (heroCard) heroCard.classList.toggle("persona-candidate", isCand);
    if (heroKicker) {
      heroKicker.textContent = isCand
        ? "GÓC NHÌN ỨNG VIÊN · BẢN ĐỒ ĐÒN BẨY KỸ NĂNG TĂNG LƯƠNG"
        : "GÓC NHÌN HR · CHỈ SỐ KHAN HIẾM KỸ NĂNG (SKILL SCARCITY INDEX)";
      heroKicker.classList.toggle("accent-forest", isCand);
      heroKicker.classList.toggle("accent-terracotta", !isCand);
    }
    if (heroTitle) {
      heroTitle.textContent = isCand
        ? "Ma trận Nhu cầu tuyển dụng × Giá trị tăng lương của kỹ năng"
        : "Ma trận Nhu cầu thị trường × Độ khan hiếm kỹ năng";
    }
    if (heroDesc) {
      heroDesc.textContent = isCand
        ? "Giúp ứng viên chọn kỹ năng vừa nhiều cơ hội việc làm (trục ngang) vừa mang lại sức nặng thương lượng lương cao nhất (trục dọc)."
        : "Tổng hợp từ tín hiệu nhu cầu (Demand Cube & IRR), phụ phí ngân sách (Ridge %) và độ khó/tầm quan trọng phân tách lương (SHAP + độ chuyên biệt).";
    }

    // Scarcity table headings
    const tblKicker = document.getElementById("scarcity-table-kicker");
    const tblTitle = document.getElementById("scarcity-table-title");
    const thScore = document.getElementById("th-scarcity-score");
    const thPress = document.getElementById("th-scarcity-pressure");
    if (tblKicker) tblKicker.textContent = isCand ? "LỘ TRÌNH ƯU TIÊN HỌC TẬP CHO ỨNG VIÊN" : "BẢNG ƯU TIÊN NGÂN SÁCH TUYỂN DỤNG CHO HR";
    if (tblTitle) tblTitle.textContent = isCand ? "Top kỹ năng tạo lợi thế cạnh tranh & tăng offer" : "Top kỹ năng khan hiếm – khó tuyển – tốn ngân sách";
    if (thScore) thScore.textContent = isCand ? "Đòn bẩy" : "Khan hiếm";
    if (thPress) thPress.textContent = isCand ? "Mức tăng lợi thế" : "Áp lực ngân sách";

    // Estimator banner copy
    const estDesc = document.getElementById("estimator-desc");
    if (estDesc) {
      estDesc.textContent = isCand
        ? "Góc nhìn Ứng viên: kiểm tra mức offer có thấp hơn mặt bằng [P10–P50–P90] không và xác định ngay kỹ năng cốt lõi cần bổ sung trước khi phỏng vấn."
        : "Góc nhìn HR: kiểm tra khung ngân sách đề xuất có cạnh tranh và rà soát yêu cầu JD có đang quá tải so với cấp bậc không.";
    }
  }

  function renderDashboard(data) {
    const k = data.kpis;
    document.getElementById("kpi-total-valid").textContent = k.total_valid_it.toLocaleString("vi-VN");
    document.getElementById("kpi-visible-jobs").textContent = k.visible_jobs.toLocaleString("vi-VN");
    document.getElementById("kpi-suppressed-sub").textContent = `Đã ẩn ${k.suppressed_cells} ô <5 tin`;
    document.getElementById("kpi-salary-count").textContent = k.salary_count.toLocaleString("vi-VN");
    document.getElementById("kpi-median-salary").textContent = k.median_salary_m != null ? `${k.median_salary_m.toFixed(1)} tr` : "—";
    document.getElementById("kpi-market-ref").textContent = `Toàn thị trường: ${k.market_median_m.toFixed(1)} tr/tháng`;
    document.getElementById("kpi-bottleneck-count").textContent = `${k.bottleneck_skills_count} kỹ năng`;
    applyPersonaChrome(data);

    // Active filter pills
    const pillBox = document.getElementById("active-filter-pills");
    if (k.active_filters && k.active_filters.length > 0) {
      const timeTag = state.filters.only_core_7w ? "Khung: 7 tuần đồng bộ" : "Khung: Toàn chuỗi";
      pillBox.innerHTML = [...k.active_filters, timeTag]
        .map((t) => `<span class="filter-pill">${escapeHtml(t)}</span>`)
        .join("");
    } else {
      pillBox.innerHTML = `<span class="filter-pill muted">Toàn thị trường IT (${k.total_valid_it.toLocaleString("vi-VN")} tin · ${state.filters.only_core_7w ? "7 tuần đồng bộ" : "toàn chuỗi"})</span>`;
    }

    renderActiveTabCharts();
    renderTables(data);
  }

  function renderActiveTabCharts() {
    const data = state.dashboard;
    if (!data) return;
    const C = window.EditorialCharts;

    if (state.activeTab === "trends") {
      C.renderWeeklySource("chart-weekly-source", data.trends.weekly_source);
      renderTakeaway("takeaway-weekly-source", data.trends.weekly_source.takeaway);

      C.renderHotCold("chart-hot-cold", data.trends.hot_cold);
      renderTakeaway("takeaway-hot-cold", data.trends.hot_cold.takeaway);

      C.renderForecast("chart-forecast", data.trends.forecast);
      renderTakeaway("takeaway-forecast", data.trends.forecast.takeaway);
    }

    if (state.activeTab === "geography") {
      C.renderCityDist("chart-city-dist", data.geography.city_distribution);
      renderTakeaway("takeaway-city-dist", data.geography.city_distribution.takeaway);

      C.renderDemandHeatmap("chart-demand-heatmap", data.geography.demand_heatmap);
      renderTakeaway("takeaway-demand-heatmap", data.geography.demand_heatmap.takeaway);
    }

    if (state.activeTab === "skills") {
      const isCand = state.persona === "candidate";
      const qc = data.skills.scarcity.quadrant_counts;
      document.getElementById("quadrant-summary").innerHTML = `
        <span class="quad-pill bottleneck">${isCand ? "Đòn bẩy lương" : "Điểm nghẽn"}: ${qc.bottleneck}</span>
        <span class="quad-pill niche_scarce">${isCand ? "Ngách lương cao" : "Chuyên gia ngách"}: ${qc.niche_scarce}</span>
        <span class="quad-pill core_supply">Nền tảng: ${qc.core_supply}</span>
        <span class="quad-pill auxiliary">Bổ trợ: ${qc.auxiliary}</span>
      `;
      C.renderScarcityMatrix("chart-scarcity-matrix", data.skills.scarcity, state.persona);
      renderTakeaway("takeaway-skill-scarcity", data.skills.scarcity.takeaway);

      C.renderHotSkills("chart-hot-skills", data.skills.hot_skills);
      renderTakeaway("takeaway-hot-skills", data.skills.hot_skills.takeaway);

      C.renderSkillNetwork("chart-skill-network", data.skills.network);
      renderTakeaway("takeaway-skill-network", data.skills.network.takeaway);
    }

    if (state.activeTab === "salary") {
      const refBanner = document.getElementById("salary-company-ref-banner");
      const refs = data.salary.company_ref_lines || [];
      if (refs.length > 0) {
        const refTxt = refs.map((r) => `<strong>${escapeHtml(r.label)}</strong>: ${r.median_m} tr (${escapeHtml(r.source)})`).join(" · ");
        refBanner.innerHTML = `Đang hiển thị mốc tham chiếu Loại công ty trên biểu đồ phân phối: ${refTxt}. (Lưu ý: bảng mẫu lương OOF công khai không tách riêng nhãn loại công ty nên hệ thống đối chiếu bằng đường tham chiếu từ bảng kiểm định 5a_3 &amp; mô hình Task 5.)`;
        refBanner.classList.remove("hidden");
      } else {
        refBanner.classList.add("hidden");
      }

      C.renderSalaryHeatmap("chart-salary-heatmap", data.salary.heatmap);
      renderTakeaway("takeaway-salary-heatmap", data.salary.heatmap.takeaway);

      C.renderSalaryBoxplot("chart-salary-box-level", data.salary.box_level.rows, refs);
      renderTakeaway("takeaway-salary-box-level", data.salary.box_level.takeaway);

      C.renderSalaryBoxplot("chart-salary-box-city", data.salary.box_city.rows, refs);
      renderTakeaway("takeaway-salary-box-city", data.salary.box_city.takeaway);
    }

    if (state.activeTab === "company") {
      C.renderCompanyComparison("chart-company-comparison", data.company.summary, data.company.market_median_m);
      renderTakeaway("takeaway-company-comparison", data.company.comparison_takeaway);

      C.renderCompanyDispersion("chart-company-dispersion", data.company.summary);

      const ctx = data.company.counterfactual.context;
      document.getElementById("counterfactual-profile-desc").textContent =
        `Hồ sơ đối chứng theo bộ lọc hiện tại: ${ctx.level_vn} ${ctx.role_vn} · ${ctx.exp_years} năm KN · ${ctx.city3} (kỹ năng lõi: ${(ctx.skills || []).join(", ")}).`;
      C.renderCompanyCounterfactual("chart-company-counterfactual", data.company.counterfactual);
      renderTakeaway("takeaway-company-drilldown", data.company.counterfactual.takeaway);

      C.renderRoleCompanyTE("chart-role-company-te", data.company.role_company_matrix);
    }

    requestAnimationFrame(() => C.resizeAllCharts());
  }

  function renderTables(data) {
    // Forecast table
    const fBody = document.querySelector("#table-forecast tbody");
    fBody.innerHTML = (data.trends.forecast.rows || [])
      .map((r) => {
        const cls = r.is_total ? "row-total" : r.is_focused ? "row-focused" : "";
        const sign = r.delta_pct > 0 ? "+" : "";
        return `
          <tr class="${cls}">
            <td>${r.is_focused ? "★ " : ""}${escapeHtml(r.series_vn)}</td>
            <td class="num">${r.last_observed}</td>
            <td class="num"><strong>${r.point}</strong></td>
            <td class="num">${r.pi80_low} – ${r.pi80_high}</td>
            <td class="num" style="color:${r.delta_pct >= 0 ? "#1E6B52" : "#C84B31"}">${sign}${r.delta_pct}%</td>
          </tr>`;
      })
      .join("");

    // Demand cube table
    const cBody = document.querySelector("#table-demand-cube tbody");
    cBody.innerHTML = (data.geography.cube_table || [])
      .map(
        (r) => `
        <tr>
          <td>${escapeHtml(r.role_vn)}</td>
          <td>${escapeHtml(r.level_vn)}</td>
          <td>${escapeHtml(r.city3)}</td>
          <td class="num">${escapeHtml(r.n_jobs_display)}</td>
          <td class="num">${escapeHtml(r.share_pct)}</td>
          <td class="num">${r.lq_hanoi ?? "—"}</td>
          <td class="num">${r.lq_hcm ?? "—"}</td>
          <td class="num">${r.lq_danang ?? "—"}</td>
        </tr>`
      )
      .join("");

    // Scarcity top table
    const isCand = state.persona === "candidate";
    const scBody = document.querySelector("#table-scarcity-top tbody");
    const qBadge = {
      bottleneck: "badge-bottleneck",
      niche_scarce: "badge-niche",
      core_supply: "badge-core",
      auxiliary: "badge-aux",
    };
    const candQuadLabel = {
      bottleneck: "Đòn bẩy tăng lương",
      niche_scarce: "Ngách lương cao",
      core_supply: "Kỹ năng nền tảng",
      auxiliary: "Kỹ năng bổ trợ",
    };
    scBody.innerHTML = (data.skills.scarcity.top_table || [])
      .map(
        (r) => `
        <tr class="${r.in_selected_role ? "row-focused" : ""}">
          <td><strong>${r.in_selected_role ? "★ " : ""}${escapeHtml(r.skill_name)}</strong><br/><span style="font-size:11px;color:#7A756C">${escapeHtml(r.category_vn)}</span></td>
          <td><span class="badge-sm ${qBadge[r.quadrant_code] || "badge-aux"}">${escapeHtml(isCand ? (candQuadLabel[r.quadrant_code] || r.quadrant_vn) : r.quadrant_vn)}</span></td>
          <td class="num"><strong>${r.scarcity_index}</strong></td>
          <td class="num">${r.demand_index}</td>
          <td class="num" style="color:${r.ridge_pct_effect >= 0 ? "#1E6B52" : "#C84B31"}">${r.ridge_pct_effect > 0 ? "+" : ""}${r.ridge_pct_effect}%</td>
          <td>${escapeHtml(r.budget_pressure)}</td>
        </tr>`
      )
      .join("");

    // Salary sample rows
    const sBody = document.querySelector("#table-salary-samples tbody");
    sBody.innerHTML = (data.salary.sample_rows || [])
      .map(
        (r) => `
        <tr>
          <td>${escapeHtml(r.site_vn)}</td>
          <td>${escapeHtml(r.role_vn)}</td>
          <td>${escapeHtml(r.level_vn)}</td>
          <td>${escapeHtml(r.city3)}</td>
          <td class="num"><strong>${r.salary_mid_m}</strong></td>
          <td class="num">${r.pred_p10_m}</td>
          <td class="num">${r.pred_p50_m}</td>
          <td class="num">${r.pred_p90_m}</td>
        </tr>`
      )
      .join("");

    // Company detail table
    const compBody = document.querySelector("#table-company-detail tbody");
    compBody.innerHTML = (data.company.summary || [])
      .map((r) => {
        const cls = r.is_focused ? "row-focused" : "";
        const nTxt = r.sample_suppressed ? "<5 (ẩn)" : String(r.n);
        const deltaTxt = r.delta_vs_market_m != null ? `${r.delta_vs_market_m > 0 ? "+" : ""}${r.delta_vs_market_m} tr` : "—";
        return `
          <tr class="${cls}">
            <td><strong>${r.is_focused ? "★ " : ""}${escapeHtml(r.company_type_vn)}</strong></td>
            <td class="num">${nTxt}</td>
            <td class="num"><strong>${r.median_actual_m != null ? r.median_actual_m : "—"}</strong></td>
            <td class="num">${r.median_pred_p50_m != null ? r.median_pred_p50_m : "—"}</td>
            <td class="num" style="color:${(r.delta_vs_market_m || 0) >= 0 ? "#1E6B52" : "#C84B31"}">${deltaTxt}</td>
            <td class="num">${r.mae_m != null ? r.mae_m : "—"}</td>
            <td class="num">${r.coverage_80_pct != null ? `${r.coverage_80_pct}%` : "—"}</td>
            <td class="num">${r.mean_width_m != null ? `${r.mean_width_m} tr` : "—"}</td>
            <td style="font-size:11.8px;color:#4A4742">${escapeHtml(r.profile_note)}</td>
          </tr>`;
      })
      .join("");
  }

  /* ---------------- ESTIMATOR MODULE ---------------- */
  function setupEstimator(meta) {
    // Sample JD buttons
    const sampleWrap = document.getElementById("sample-jd-buttons");
    sampleWrap.innerHTML = meta.sample_jds
      .map((s) => `<button type="button" class="sample-btn" data-sid="${escapeHtml(s.id)}">${escapeHtml(s.label)}</button>`)
      .join("");

    sampleWrap.querySelectorAll(".sample-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const s = meta.sample_jds.find((x) => x.id === btn.dataset.sid);
        if (!s) return;
        document.getElementById("jd-title").value = s.title;
        document.getElementById("jd-text").value = s.jd;
        document.getElementById("jd-city").value = s.city;
        document.getElementById("jd-company").value = s.company_type || "unknown";
        document.getElementById("jd-offered").value = s.offered;
        showToast(`Đã nạp JD mẫu: ${s.label}`);
      });
    });

    const fillSelect = (id, items, defaultVal, extraFirst) => {
      const sel = document.getElementById(id);
      if (!sel) return;
      const all = extraFirst ? [extraFirst, ...items] : items;
      sel.innerHTML = all.map((o) => `<option value="${escapeHtml(o.id)}">${escapeHtml(o.label)}</option>`).join("");
      if (defaultVal !== undefined) sel.value = defaultVal;
    };

    fillSelect("jd-city", meta.cities, "", { id: "", label: "Tự nhận diện từ JD" });
    fillSelect("jd-company", meta.company_types, "unknown");
    fillSelect("jd-site", meta.estimator_sites, "market_blend");

    fillSelect("sk-role", meta.roles, "backend");
    fillSelect("sk-level", meta.levels, "junior");
    fillSelect("sk-city", meta.cities, "Hồ Chí Minh");
    fillSelect("sk-workmode", meta.work_modes, "onsite");
    fillSelect("sk-company", meta.company_types, "unknown");

    // Skill picker
    const skSearch = document.getElementById("sk-search");
    const skTags = document.getElementById("sk-selected-tags");
    const skPicker = document.getElementById("sk-picker-list");
    const skillLabelMap = new Map(meta.selectable_skills.map((s) => [s.id, s.label]));

    function renderSkillPicker() {
      const q = skSearch.value.trim().toLowerCase();
      const pickedSet = new Set(state.selectedEstSkills);

      skTags.innerHTML = state.selectedEstSkills
        .map(
          (sid) =>
            `<span class="selected-skill-tag">${escapeHtml(skillLabelMap.get(sid) || sid)} <button type="button" data-rm="${escapeHtml(sid)}">×</button></span>`
        )
        .join("");

      skTags.querySelectorAll("button[data-rm]").forEach((btn) => {
        btn.addEventListener("click", () => {
          state.selectedEstSkills = state.selectedEstSkills.filter((x) => x !== btn.dataset.rm);
          renderSkillPicker();
        });
      });

      const matches = meta.selectable_skills
        .filter((s) => !q || s.label.toLowerCase().includes(q) || s.id.toLowerCase().includes(q))
        .slice(0, 48);

      skPicker.innerHTML = matches
        .map(
          (s) =>
            `<button type="button" class="skill-pick-btn ${pickedSet.has(s.id) ? "picked" : ""}" data-sid="${escapeHtml(s.id)}">${escapeHtml(s.label)}</button>`
        )
        .join("");

      skPicker.querySelectorAll(".skill-pick-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
          const sid = btn.dataset.sid;
          if (pickedSet.has(sid)) {
            state.selectedEstSkills = state.selectedEstSkills.filter((x) => x !== sid);
          } else {
            state.selectedEstSkills.push(sid);
          }
          renderSkillPicker();
        });
      });
    }

    skSearch.addEventListener("input", renderSkillPicker);
    renderSkillPicker();

    // Mode toggle (JD vs Skills)
    document.querySelectorAll("#estimator-mode-switch .seg-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll("#estimator-mode-switch .seg-btn").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        const mode = btn.dataset.estMode;
        state.lastEstMode = mode;
        document.getElementById("form-est-jd").classList.toggle("active", mode === "jd");
        document.getElementById("form-est-skills").classList.toggle("active", mode === "skills");
      });
    });

    document.getElementById("btn-clear-jd").addEventListener("click", () => {
      document.getElementById("jd-title").value = "";
      document.getElementById("jd-text").value = "";
      document.getElementById("jd-offered").value = "";
    });

    // Submit JD
    document.getElementById("form-est-jd").addEventListener("submit", async (e) => {
      e.preventDefault();
      const title = document.getElementById("jd-title").value.trim();
      const jd_text = document.getElementById("jd-text").value.trim();
      if (!title && !jd_text) {
        showToast("Vui lòng nhập tiêu đề hoặc nội dung JD trước khi phân tích.");
        return;
      }
      const offeredVal = parseFloat(document.getElementById("jd-offered").value);
      const payload = {
        title,
        jd_text,
        city: document.getElementById("jd-city").value,
        company_type: document.getElementById("jd-company").value,
        site: document.getElementById("jd-site").value,
        offered_salary_m: Number.isFinite(offeredVal) && offeredVal > 0 ? offeredVal : null,
        persona: state.persona,
      };
      await runEstimatorRequest("/api/estimate/jd", payload, "btn-submit-jd");
    });

    // Submit Skills
    document.getElementById("form-est-skills").addEventListener("submit", async (e) => {
      e.preventDefault();
      const offeredVal = parseFloat(document.getElementById("sk-offered").value);
      const expVal = parseFloat(document.getElementById("sk-exp").value);
      const payload = {
        role_group: document.getElementById("sk-role").value,
        level_norm: document.getElementById("sk-level").value,
        exp_min_years: Number.isFinite(expVal) ? expVal : 2.0,
        city: document.getElementById("sk-city").value,
        work_mode: document.getElementById("sk-workmode").value,
        company_type: document.getElementById("sk-company").value,
        skills: [...state.selectedEstSkills],
        extra_skills_text: document.getElementById("sk-extra").value,
        offered_salary_m: Number.isFinite(offeredVal) && offeredVal > 0 ? offeredVal : null,
        persona: state.persona,
      };
      await runEstimatorRequest("/api/estimate/skills", payload, "btn-submit-skills");
    });
  }

  async function runEstimatorRequest(endpoint, payload, btnId) {
    const btn = document.getElementById(btnId);
    if (btn) btn.disabled = true;
    try {
      const resp = await fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!resp.ok) {
        const errObj = await resp.json().catch(() => ({}));
        throw new Error(errObj.detail || `HTTP ${resp.status}`);
      }
      const res = await resp.json();
      state.lastEstResult = res;
      state.lastEstPayload = { endpoint, payload };
      renderEstimatorResult(res);
    } catch (err) {
      showToast(err.message || "Không thể chạy dự đoán lương.");
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  function renderEstimatorResult(res) {
    document.getElementById("est-empty-state").classList.add("hidden");
    document.getElementById("est-result-panel").classList.remove("hidden");

    const pred = res.prediction;
    const gap = res.skill_gap;
    const flag = res.over_demanding;
    const disp = res.inferred_display || {};

    document.getElementById("res-p10").textContent = `${pred.p10_m.toFixed(1)} tr`;
    document.getElementById("res-p50").textContent = `${pred.p50_m.toFixed(1)} tr`;
    document.getElementById("res-p90").textContent = `${pred.p90_m.toFixed(1)} tr`;
    document.getElementById("res-conf").textContent = pred.confidence_tier;
    document.getElementById("res-latency").textContent = `Xử lý ${res.total_latency_ms.toFixed(0)} ms trên RAM`;

    const inf = pred.inferred_inputs;
    const expTxt = inf.exp_min_years != null ? `${inf.exp_min_years} năm` : "Chưa rõ";
    document.getElementById("res-profile-strip").innerHTML =
      `<strong>Hồ sơ nhận diện:</strong> ${escapeHtml(disp.role_vn)} · ${escapeHtml(disp.level_vn)} · Kinh nghiệm: ${escapeHtml(expTxt)} · ${escapeHtml(inf.city3)} · ${escapeHtml(disp.work_mode_vn)} · ${escapeHtml(disp.company_type_vn)} · Nhận diện <strong>${pred.extracted_skills.length}</strong> kỹ năng`;

    const flagCard = document.getElementById("res-flag-card");
    const flagCls = flag.flag_level === "Đòi hỏi cao" ? "danger" : flag.flag_level === "Cảnh báo nhẹ" ? "warn" : "";
    flagCard.className = `flag-card ${flagCls}`;
    flagCard.innerHTML = `
      <div class="flag-head">
        <span>Đánh giá mức độ yêu cầu: ${escapeHtml(flag.flag_level)}</span>
        <span style="font-family:var(--font-mono);font-size:12px;">Điểm rủi ro: ${flag.score}/100</span>
      </div>
      <ul class="flag-reasons">
        ${(flag.reasons || []).map((r) => `<li>${escapeHtml(r)}</li>`).join("")}
      </ul>
    `;

    // Charts
    window.EditorialCharts.renderEstimatorInterval("chart-est-interval", pred, res.offered_salary_m);
    renderTakeaway("takeaway-est-interval", res.takeaways?.interval);

    window.EditorialCharts.renderEstimatorShap("chart-est-shap", pred.top_positive_drivers, pred.top_negative_drivers);
    renderTakeaway("takeaway-est-shap", res.takeaways?.shap);

    // Skill gap
    document.getElementById("res-gap-title").textContent = `So khớp kỹ năng — ${gap.role_vn} (${disp.level_vn || gap.level_norm})`;
    document.getElementById("res-gap-score").textContent = `Phủ cốt lõi: ${gap.core_match_pct.toFixed(0)}%`;

    const renderChips = (elId, items, cls, emptyMsg) => {
      const box = document.getElementById(elId);
      if (!items || items.length === 0) {
        box.innerHTML = `<span style="font-size:12px;color:#7A756C">${escapeHtml(emptyMsg)}</span>`;
        return;
      }
      box.innerHTML = items
        .map((sk) => {
          const pct = Math.abs(sk.salary_signal_pct || 0) >= 0.2 ? ` (${sk.salary_signal_pct > 0 ? "+" : ""}${sk.salary_signal_pct.toFixed(1)}%)` : "";
          return `<span class="skill-chip ${cls}">${escapeHtml(sk.skill_name)}${pct}</span>`;
        })
        .join("");
    };

    renderChips("res-gap-matched", gap.matched_skills, "match", "Chưa khớp kỹ năng chuẩn hóa nào.");
    renderChips("res-gap-missing", gap.missing_core_skills, "missing", "Đã phủ đủ kỹ năng cốt lõi.");
    renderChips("res-gap-bonus", (gap.missing_bonus_skills || []).slice(0, 8), "bonus", "Đã phủ tốt kỹ năng nâng cao.");

    requestAnimationFrame(() => window.EditorialCharts.resizeAllCharts());
  }

  /* ---------------- BOOTSTRAP & EVENT WIRING ---------------- */
  async function init() {
    try {
      const [healthResp, metaResp] = await Promise.all([fetch("/api/health"), fetch("/api/meta")]);
      const health = await healthResp.json();
      const meta = await metaResp.json();
      state.meta = meta;

      const statusPill = document.getElementById("model-status-pill");
      if (health.model_ready) {
        statusPill.classList.add("ready");
        statusPill.querySelector(".status-text").textContent = "Model Ready · RAM Stateless";
      } else {
        statusPill.querySelector(".status-text").textContent = "Model offline";
      }

      // Build global filter multi-selects
      buildMultiSelect("roles", meta.roles, "Tất cả vị trí");
      buildMultiSelect("levels", meta.levels, "Tất cả cấp bậc");
      buildMultiSelect("cities", meta.cities, "Tất cả khu vực");
      buildMultiSelect("company_types", meta.company_types, "Tất cả loại hình");
      buildMultiSelect("sites", meta.sites, "4 nền tảng");

      // Skill category dropdown
      const catSel = document.getElementById("select-skill-cat");
      catSel.innerHTML =
        '<option value="">Tất cả nhóm kỹ năng</option>' +
        meta.skill_categories.map((c) => `<option value="${escapeHtml(c)}">${escapeHtml(c)}</option>`).join("");

      setupEstimator(meta);
      wireControls();
      await refreshDashboard();
    } catch (err) {
      console.error(err);
      showToast("Không thể kết nối tới FastAPI backend.");
    }
  }

  function wireControls() {
    // Primary module switch
    document.querySelectorAll(".primary-nav-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const mod = btn.dataset.module;
        state.activeModule = mod;
        document.querySelectorAll(".primary-nav-btn").forEach((b) => {
          b.classList.toggle("active", b === btn);
          b.setAttribute("aria-selected", b === btn ? "true" : "false");
        });
        document.getElementById("module-market").classList.toggle("active", mod === "market");
        document.getElementById("module-estimator").classList.toggle("active", mod === "estimator");
        requestAnimationFrame(() => window.EditorialCharts.resizeAllCharts());
      });
    });

    // Persona switch (HR vs Candidate)
    document.querySelectorAll(".persona-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const p = btn.dataset.persona;
        if (p === state.persona) return;
        state.persona = p;
        document.querySelectorAll(".persona-btn").forEach((b) => b.classList.toggle("active", b === btn));
        applyPersonaChrome(state.dashboard);
        showToast(p === "candidate" ? "Đã chuyển sang góc nhìn Ứng viên" : "Đã chuyển sang góc nhìn HR / Tuyển dụng");
        refreshDashboard();
        if (state.lastEstPayload) {
          runEstimatorRequest(state.lastEstPayload.endpoint, { ...state.lastEstPayload.payload, persona: state.persona });
        }
      });
    });

    // Section tabs
    document.querySelectorAll(".section-tab").forEach((tab) => {
      tab.addEventListener("click", () => {
        const t = tab.dataset.tab;
        state.activeTab = t;
        document.querySelectorAll(".section-tab").forEach((b) => b.classList.toggle("active", b === tab));
        document.querySelectorAll(".tab-panel").forEach((p) => p.classList.toggle("active", p.id === `tab-${t}`));
        renderActiveTabCharts();
      });
    });

    // Core 7w toggle
    document.getElementById("toggle-core-7w").addEventListener("change", (e) => {
      state.filters.only_core_7w = e.target.checked;
      refreshDashboard();
    });

    // Reset all filters
    document.getElementById("btn-reset-filters").addEventListener("click", () => {
      state.filters.roles = [];
      state.filters.levels = [];
      state.filters.cities = [];
      state.filters.company_types = [];
      state.filters.sites = [...DEFAULT_SITES];
      state.filters.only_core_7w = true;
      state.filters.only_selected_roles_trend = false;
      state.filters.skill_categories = [];
      document.getElementById("toggle-core-7w").checked = true;
      document.getElementById("chk-only-selected-trend").checked = false;
      document.getElementById("select-skill-cat").value = "";

      if (state.meta) {
        updateMultiSelectLabel("roles", state.meta.roles, "Tất cả vị trí");
        updateMultiSelectLabel("levels", state.meta.levels, "Tất cả cấp bậc");
        updateMultiSelectLabel("cities", state.meta.cities, "Tất cả khu vực");
        updateMultiSelectLabel("company_types", state.meta.company_types, "Tất cả loại hình");
        updateMultiSelectLabel("sites", state.meta.sites, "4 nền tảng");
      }
      refreshDashboard();
      showToast("Đã đặt lại toàn bộ bộ lọc về mặc định.");
    });

    // Segmented controls (granularity & panel_mode)
    document.querySelectorAll(".segmented[data-control]").forEach((group) => {
      const ctrl = group.dataset.control;
      group.querySelectorAll(".seg-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
          group.querySelectorAll(".seg-btn").forEach((b) => b.classList.remove("active"));
          btn.classList.add("active");
          state.filters[ctrl] = btn.dataset.val;
          refreshDashboard();
        });
      });
    });

    document.getElementById("chk-only-selected-trend").addEventListener("change", (e) => {
      state.filters.only_selected_roles_trend = e.target.checked;
      refreshDashboard();
    });

    document.getElementById("select-forecast-scope").addEventListener("change", (e) => {
      state.filters.forecast_scope = e.target.value;
      refreshDashboard();
    });

    document.getElementById("select-skill-sort").addEventListener("change", (e) => {
      state.filters.skill_sort = e.target.value;
      refreshDashboard();
    });

    document.getElementById("select-skill-cat").addEventListener("change", (e) => {
      state.filters.skill_categories = e.target.value ? [e.target.value] : [];
      refreshDashboard();
    });

    document.getElementById("range-skill-top").addEventListener("input", (e) => {
      document.getElementById("val-skill-top").textContent = e.target.value;
    });
    document.getElementById("range-skill-top").addEventListener("change", (e) => {
      state.filters.skill_top_n = Number(e.target.value);
      refreshDashboard();
    });

    document.getElementById("range-net-nodes").addEventListener("input", (e) => {
      document.getElementById("val-net-nodes").textContent = e.target.value;
    });
    document.getElementById("range-net-nodes").addEventListener("change", (e) => {
      state.filters.network_max_nodes = Number(e.target.value);
      refreshDashboard();
    });

    window.addEventListener("resize", () => window.EditorialCharts.resizeAllCharts());
  }

  document.addEventListener("DOMContentLoaded", init);
})();
