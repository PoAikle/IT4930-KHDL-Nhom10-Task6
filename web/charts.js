/* Apache ECharts 5 chart builders for Vietnam IT Job Market Web App (Task 6 — Nhóm 10) */

(function () {
  const INK = "#141413";
  const INK2 = "#4A4742";
  const INK3 = "#7A756C";
  const GRID = "#ECE8E0";
  const RULE = "#D4CEC2";
  const NAVY = "#1B365D";
  const NAVY_MID = "#3A5F8A";
  const TERRA = "#C84B31";
  const FOREST = "#1E6B52";
  const OCHRE = "#B87D14";
  const SLATE = "#4A7C9B";
  const MUTED = "#B5AEA2";

  const PORTAL_COLORS = {
    itviec: "#1B365D",
    vietnamworks: "#C84B31",
    careerviet: "#1E6B52",
    topdev: "#B87D14",
  };
  const PORTAL_LABELS = {
    itviec: "ITviec",
    vietnamworks: "VietnamWorks",
    careerviet: "CareerViet",
    topdev: "TopDev",
  };

  const CAT_PALETTE = [
    "#1B365D", "#C84B31", "#1E6B52", "#B87D14", "#4A7C9B",
    "#7A4E7A", "#2C7A7B", "#8C5A3C", "#5B6C8F", "#6B7280",
  ];

  const FONT_SANS = '"Plus Jakarta Sans", "Segoe UI", sans-serif';
  const FONT_MONO = '"JetBrains Mono", Consolas, monospace';

  const chartInstances = new Map();

  function getChart(domId) {
    const el = document.getElementById(domId);
    if (!el) return null;
    if (typeof window.echarts === "undefined") {
      el.innerHTML = '<div style="padding:36px;text-align:center;color:#7A756C;">Không tải được thư viện Apache ECharts từ CDN. Vui lòng kiểm tra kết nối mạng.</div>';
      return null;
    }
    let inst = chartInstances.get(domId);
    if (!inst) {
      inst = window.echarts.init(el, null, { renderer: "canvas" });
      chartInstances.set(domId, inst);
    }
    return inst;
  }

  function resizeAllCharts() {
    chartInstances.forEach((inst) => {
      try { inst.resize(); } catch (_) {}
    });
  }

  function baseTooltip(formatter) {
    return {
      trigger: "item",
      backgroundColor: "#181817",
      borderColor: "#181817",
      borderWidth: 0,
      padding: [9, 12],
      textStyle: { color: "#F7F5F0", fontFamily: FONT_SANS, fontSize: 12 },
      formatter,
    };
  }

  function emptyOption(message) {
    return {
      xAxis: { show: false },
      yAxis: { show: false },
      series: [],
      graphic: {
        type: "text",
        left: "center",
        top: "middle",
        style: {
          text: message || "Không có dữ liệu khớp bộ lọc hiện tại",
          fill: INK3,
          font: `500 13px ${FONT_SANS}`,
        },
      },
    };
  }

  function setOpt(domId, option) {
    const inst = getChart(domId);
    if (!inst) return;
    inst.clear();
    inst.setOption({
      animationDuration: 420,
      animationEasing: "cubicOut",
      textStyle: { fontFamily: FONT_SANS, color: INK2 },
      ...option,
    });
  }

  /* 1. WEEKLY / DAILY TIME SERIES */
  function renderWeeklySource(domId, data) {
    if (!data || !data.dates || data.dates.length === 0) {
      setOpt(domId, emptyOption("Chưa có dữ liệu chuỗi thời gian cho lựa chọn này."));
      return;
    }
    const siteKeys = Object.keys(data.sites || {});
    const series = siteKeys.map((sk) => ({
      name: PORTAL_LABELS[sk] || sk,
      type: "bar",
      stack: "jobs",
      barMaxWidth: 42,
      itemStyle: { color: PORTAL_COLORS[sk] || SLATE, borderRadius: [0, 0, 0, 0] },
      data: data.sites[sk],
    }));
    series.push({
      name: "Tổng cộng",
      type: "line",
      smooth: false,
      symbol: "circle",
      symbolSize: 7,
      lineStyle: { color: INK, width: 2.2 },
      itemStyle: { color: INK, borderColor: "#FFFFFF", borderWidth: 1.5 },
      z: 10,
      data: data.total,
    });

    setOpt(domId, {
      tooltip: {
        trigger: "axis",
        axisPointer: { type: "shadow", shadowStyle: { color: "rgba(27,54,93,0.06)" } },
        backgroundColor: "#181817",
        borderWidth: 0,
        textStyle: { color: "#F7F5F0", fontFamily: FONT_SANS, fontSize: 12 },
      },
      legend: {
        top: 0,
        right: 0,
        icon: "roundRect",
        itemWidth: 11,
        itemHeight: 8,
        textStyle: { color: INK2, fontSize: 11.5 },
      },
      grid: { left: 48, right: 20, top: 38, bottom: 44 },
      xAxis: {
        type: "category",
        data: data.dates,
        axisLine: { lineStyle: { color: RULE } },
        axisLabel: { color: INK2, fontSize: 11, rotate: data.dates.length > 14 ? 35 : 0 },
      },
      yAxis: {
        type: "value",
        name: "Số tin",
        nameTextStyle: { color: INK3, fontSize: 11, padding: [0, 24, 0, 0] },
        splitLine: { lineStyle: { color: GRID } },
        axisLabel: { color: INK2, fontFamily: FONT_MONO, fontSize: 11 },
      },
      series,
    });
  }

  /* 2. HOT / COLD ROLE TRENDS (7w Forest CI or 10w Diverging Bar) */
  function renderHotCold(domId, payload) {
    const rows = (payload && payload.rows) || [];
    if (rows.length === 0) {
      setOpt(domId, emptyOption("Không có nhóm vị trí đủ mẫu kiểm định trong bộ lọc."));
      return;
    }
    const hasFocus = Boolean(payload.has_role_focus);
    const categories = rows.map((r) => (r.is_focused ? `★ ${r.role_vn}` : r.role_vn));

    if (payload.panel_mode === "10w") {
      setOpt(domId, {
        tooltip: baseTooltip((p) => {
          const r = rows[p.dataIndex];
          return `<b>${r.role_vn}</b><br/>Thay đổi/tuần: <b>${r.pct_change > 0 ? "+" : ""}${r.pct_change}%</b><br/>IRR: ${r.irr} · q(BH): ${r.q_bh}<br/>Mẫu 10 tuần: ${r.n_jobs} tin`;
        }),
        grid: { left: 135, right: 56, top: 14, bottom: 38 },
        xAxis: {
          type: "value",
          name: "Thay đổi tỷ trọng / tuần (%)",
          nameLocation: "middle",
          nameGap: 24,
          nameTextStyle: { color: INK3, fontSize: 11 },
          splitLine: { lineStyle: { color: GRID } },
          axisLabel: { color: INK2, fontFamily: FONT_MONO, fontSize: 11, formatter: "{value}%" },
        },
        yAxis: {
          type: "category",
          data: categories,
          axisLine: { lineStyle: { color: RULE } },
          axisLabel: { color: INK, fontSize: 11.5 },
        },
        series: [{
          type: "bar",
          barMaxWidth: 18,
          data: rows.map((r) => {
            const baseCol = r.significant ? (r.pct_change > 0 ? TERRA : NAVY) : "#9E978B";
            const color = hasFocus ? (r.is_focused ? (r.pct_change >= 0 ? TERRA : NAVY) : "#DDD8CE") : baseCol;
            return {
              value: r.pct_change,
              itemStyle: { color, borderRadius: r.pct_change >= 0 ? [0, 3, 3, 0] : [3, 0, 0, 3] },
              label: {
                show: true,
                position: r.pct_change >= 0 ? "right" : "left",
                formatter: `${r.pct_change > 0 ? "+" : ""}${r.pct_change}%`,
                color: hasFocus && !r.is_focused ? MUTED : INK2,
                fontFamily: FONT_MONO,
                fontSize: 10.5,
              },
            };
          }),
          markLine: {
            silent: true,
            symbol: "none",
            lineStyle: { color: INK2, type: "dashed", width: 1 },
            data: [{ xAxis: 0 }],
            label: { show: false },
          },
        }],
      });
      return;
    }

    // 7w Forest Plot with 95% CI horizontal whiskers
    const vals = rows.map((r) => [r.irr, r.ci_low, r.ci_high]);
    const minX = Math.max(0.4, Math.min(...rows.map((r) => r.ci_low || 0.7)) - 0.05);
    const maxX = Math.min(2.1, Math.max(...rows.map((r) => r.ci_high || 1.3)) + 0.05);

    setOpt(domId, {
      tooltip: baseTooltip((p) => {
        const r = rows[p.dataIndex];
        return `<b>${r.role_vn}</b><br/>IRR/tuần: <b>${r.irr}</b> (${r.pct_change > 0 ? "+" : ""}${r.pct_change}%/tuần)<br/>KTC 95%: [${r.ci_low}, ${r.ci_high}]<br/>Đánh giá: ${r.verdict} (n=${r.n_jobs})`;
      }),
      grid: { left: 135, right: 24, top: 14, bottom: 38 },
      xAxis: {
        type: "value",
        min: Number(minX.toFixed(2)),
        max: Number(maxX.toFixed(2)),
        name: "Tốc độ tương đối / tuần (IRR, KTC 95%)",
        nameLocation: "middle",
        nameGap: 24,
        nameTextStyle: { color: INK3, fontSize: 11 },
        splitLine: { lineStyle: { color: GRID } },
        axisLabel: { color: INK2, fontFamily: FONT_MONO, fontSize: 11 },
      },
      yAxis: {
        type: "category",
        data: categories,
        axisLine: { lineStyle: { color: RULE } },
        axisLabel: { color: INK, fontSize: 11.5 },
      },
      series: [
        {
          type: "custom",
          name: "KTC 95%",
          renderItem(params, api) {
            const y = api.coord([0, params.dataIndex])[1];
            const xLow = api.coord([api.value(1), params.dataIndex])[0];
            const xHigh = api.coord([api.value(2), params.dataIndex])[0];
            const r = rows[params.dataIndex];
            const stroke = hasFocus ? (r.is_focused ? INK : "#D9D4CA") : "#7A756C";
            return {
              type: "group",
              children: [
                { type: "line", shape: { x1: xLow, y1: y, x2: xHigh, y2: y }, style: { stroke, lineWidth: r.is_focused ? 2.2 : 1.4 } },
                { type: "line", shape: { x1: xLow, y1: y - 4, x2: xLow, y2: y + 4 }, style: { stroke, lineWidth: 1.4 } },
                { type: "line", shape: { x1: xHigh, y1: y - 4, x2: xHigh, y2: y + 4 }, style: { stroke, lineWidth: 1.4 } },
              ],
            };
          },
          data: vals,
          silent: true,
        },
        {
          type: "scatter",
          name: "IRR/tuần",
          symbolSize: (v, params) => (rows[params.dataIndex].is_focused ? 12 : 9),
          data: rows.map((r) => {
            const isExp = r.verdict && r.verdict.includes("thăm dò");
            const baseCol = isExp ? (r.irr > 1 ? TERRA : NAVY) : "#8E877B";
            const color = hasFocus ? (r.is_focused ? (r.irr >= 1 ? TERRA : NAVY) : "#D5CFC4") : baseCol;
            return {
              value: r.irr,
              itemStyle: { color, borderColor: "#FFFFFF", borderWidth: 1.5 },
            };
          }),
          markLine: {
            silent: true,
            symbol: "none",
            lineStyle: { color: INK2, type: "dashed", width: 1.1 },
            data: [{ xAxis: 1.0 }],
            label: { show: false },
          },
        },
      ],
    });
  }

  /* 3. NEXT-WEEK FORECAST INTERVALS (Excluding TOTAL_MARKET so role scale is crisp) */
  function renderForecast(domId, payload) {
    const allRows = (payload && payload.rows) || [];
    const rows = allRows.filter((r) => !r.is_total).slice().reverse();
    if (rows.length === 0) {
      setOpt(domId, emptyOption("Không có chuỗi dự báo theo vị trí."));
      return;
    }
    const cats = rows.map((r) => (r.is_focused ? `★ ${r.series_vn}` : r.series_vn));
    const maxVal = Math.max(...rows.map((r) => Math.max(r.pi80_high || 0, r.last_observed || 0))) * 1.12;

    setOpt(domId, {
      tooltip: baseTooltip((p) => {
        const r = rows[p.dataIndex];
        return `<b>${r.series_vn}</b> (${r.forecast_week})<br/>Tuần gần nhất: <b>${r.last_observed} tin</b><br/>Dự báo điểm: <b>${r.point} tin</b> (${r.delta_pct > 0 ? "+" : ""}${r.delta_pct}%)<br/>KTC 80%: [${r.pi80_low} – ${r.pi80_high}] · Mô hình: ${r.model}`;
      }),
      legend: {
        top: 0,
        right: 0,
        textStyle: { color: INK2, fontSize: 11 },
      },
      grid: { left: 128, right: 20, top: 32, bottom: 32 },
      xAxis: {
        type: "value",
        min: 0,
        max: Math.ceil(maxVal),
        splitLine: { lineStyle: { color: GRID } },
        axisLabel: { color: INK2, fontFamily: FONT_MONO, fontSize: 10.5 },
      },
      yAxis: {
        type: "category",
        data: cats,
        axisLine: { lineStyle: { color: RULE } },
        axisLabel: { color: INK, fontSize: 11.2 },
      },
      series: [
        {
          name: "Khoảng tin cậy 80%",
          type: "custom",
          renderItem(params, api) {
            const y = api.coord([0, params.dataIndex])[1];
            const x1 = api.coord([api.value(0), params.dataIndex])[0];
            const x2 = api.coord([api.value(1), params.dataIndex])[0];
            const r = rows[params.dataIndex];
            return {
              type: "rect",
              shape: { x: x1, y: y - 5, width: Math.max(2, x2 - x1), height: 10, r: 3 },
              style: { fill: r.is_focused ? "rgba(200,75,49,0.28)" : "rgba(27,54,93,0.18)" },
            };
          },
          data: rows.map((r) => [r.pi80_low, r.pi80_high]),
          silent: true,
        },
        {
          name: "Tuần gần nhất",
          type: "scatter",
          symbol: "diamond",
          symbolSize: 8,
          itemStyle: { color: OCHRE },
          data: rows.map((r) => r.last_observed),
        },
        {
          name: "Dự báo tuần tới",
          type: "scatter",
          symbol: "circle",
          symbolSize: 9,
          itemStyle: { color: NAVY },
          data: rows.map((r) => ({
            value: r.point,
            itemStyle: { color: r.is_focused ? TERRA : NAVY, borderColor: "#FFFFFF", borderWidth: 1.5 },
          })),
        },
      ],
    });
  }

  /* 4. CITY DISTRIBUTION */
  function renderCityDist(domId, payload) {
    const rows = (payload && payload.rows) || [];
    if (rows.length === 0) {
      setOpt(domId, emptyOption("Chưa có dữ liệu khu vực khớp bộ lọc."));
      return;
    }
    const colors = [NAVY, TERRA, FOREST, "#8C857A"];
    setOpt(domId, {
      tooltip: baseTooltip((p) => {
        const r = rows[p.dataIndex];
        return `<b>${r.city3}</b><br/>Tin công khai (ô ≥5): <b>${r.public_jobs.toLocaleString("vi-VN")}</b><br/>Số ô hiển thị: ${r.visible_cells} · Số ô &lt;5 đã ẩn: ${r.suppressed_cells}`;
      }),
      grid: { left: 52, right: 20, top: 28, bottom: 48 },
      xAxis: {
        type: "category",
        data: rows.map((r) => r.city3),
        axisLine: { lineStyle: { color: RULE } },
        axisLabel: { color: INK, fontSize: 11.5, interval: 0 },
      },
      yAxis: {
        type: "value",
        splitLine: { lineStyle: { color: GRID } },
        axisLabel: { color: INK2, fontFamily: FONT_MONO, fontSize: 11 },
      },
      series: [{
        type: "bar",
        barMaxWidth: 52,
        data: rows.map((r, i) => ({
          value: r.public_jobs,
          itemStyle: { color: colors[i % colors.length], borderRadius: [3, 3, 0, 0] },
          label: {
            show: true,
            position: "top",
            formatter: `${r.public_jobs.toLocaleString("vi-VN")}`,
            color: INK,
            fontFamily: FONT_MONO,
            fontSize: 11.5,
            fontWeight: 600,
          },
        })),
      }],
    });
  }

  /* 5. DEMAND HEATMAP */
  function renderDemandHeatmap(domId, payload) {
    if (!payload || !payload.rows || payload.rows.length === 0) {
      setOpt(domId, emptyOption("Chưa có ô Vị trí × Khu vực đạt ≥5 tin trong bộ lọc."));
      return;
    }
    const maxV = Math.max(10, ...payload.cells.map((c) => c[2] || 0));
    setOpt(domId, {
      tooltip: baseTooltip((p) => {
        const [xi, yi, val] = p.value;
        return `<b>${payload.rows[yi]}</b> · ${payload.cols[xi]}<br/>Số tin công khai: <b>${val === "-" || val == null ? "&lt;5 (ẩn)" : val}</b>`;
      }),
      grid: { left: 132, right: 18, top: 14, bottom: 52 },
      xAxis: {
        type: "category",
        data: payload.cols,
        axisLine: { lineStyle: { color: RULE } },
        axisLabel: { color: INK, fontSize: 11.2, interval: 0 },
      },
      yAxis: {
        type: "category",
        data: payload.rows,
        axisLine: { lineStyle: { color: RULE } },
        axisLabel: { color: INK, fontSize: 11.2 },
      },
      visualMap: {
        show: false,
        min: 5,
        max: maxV,
        inRange: { color: ["#EBF0F6", "#9CB6D4", "#3E6B9C", "#1B365D"] },
      },
      series: [{
        type: "heatmap",
        data: payload.cells.map(([x, y, v]) => ({
          value: [x, y, v == null ? "-" : v],
          itemStyle: v == null ? { color: "#F4F1EA", borderColor: "#FFFFFF", borderWidth: 1.5 } : { borderColor: "#FFFFFF", borderWidth: 1.5 },
          label: { color: v != null && v >= maxV * 0.55 ? "#FFFFFF" : "#141413" },
        })),
        label: {
          show: true,
          fontFamily: FONT_MONO,
          fontSize: 10.8,
          formatter: (p) => (p.value[2] === "-" ? "<5" : `${p.value[2]}`),
        },
      }],
    });
  }

  /* 6. HR / CANDIDATE SKILL SCARCITY QUADRANT MATRIX (Demand x Scarcity) */
  function renderScarcityMatrix(domId, payload, persona) {
    const pts = (payload && payload.points) || [];
    if (pts.length === 0) {
      setOpt(domId, emptyOption("Chưa có dữ liệu kỹ năng khớp bộ lọc."));
      return;
    }
    const isCand = persona === "candidate";
    const quadColors = {
      bottleneck: isCand ? FOREST : TERRA,
      niche_scarce: OCHRE,
      core_supply: NAVY,
      auxiliary: "#8E877B",
    };
    const quadNames = isCand
      ? {
          bottleneck: "Đòn bẩy tăng lương",
          niche_scarce: "Ngách lương cao",
          core_supply: "Kỹ năng nền tảng",
          auxiliary: "Kỹ năng bổ trợ",
        }
      : {
          bottleneck: "Điểm nghẽn tuyển dụng",
          niche_scarce: "Chuyên gia ngách",
          core_supply: "Kỹ năng nền tảng",
          auxiliary: "Kỹ năng bổ trợ",
        };

    const grouped = { bottleneck: [], niche_scarce: [], core_supply: [], auxiliary: [] };
    pts.forEach((pt) => {
      const k = grouped[pt.quadrant_code] ? pt.quadrant_code : "auxiliary";
      grouped[k].push(pt);
    });

    // Pick a clean non-crowded set of labeled skills (top by scarcity + focused role leaders)
    const labeledIds = new Set(
      pts
        .slice()
        .sort((a, b) => (b.in_selected_role - a.in_selected_role) || (b.scarcity_index - a.scarcity_index))
        .slice(0, 14)
        .map((p) => p.skill_id)
    );

    const series = Object.keys(grouped).map((qCode) => ({
      name: quadNames[qCode],
      type: "scatter",
      data: grouped[qCode].map((pt) => ({
        value: [pt.demand_index, pt.scarcity_index, pt.importance_score],
        raw: pt,
        symbolSize: pt.in_selected_role ? 15 : Math.max(8, Math.min(18, 7 + (pt.importance_score || 20) / 11)),
        itemStyle: {
          color: quadColors[qCode],
          opacity: pt.in_selected_role ? 0.96 : 0.82,
          borderColor: pt.in_selected_role ? INK : "#FFFFFF",
          borderWidth: pt.in_selected_role ? 2 : 1.2,
        },
      })),
      label: {
        show: true,
        position: "top",
        distance: 5,
        formatter: (p) => {
          const r = p.data.raw;
          return labeledIds.has(r.skill_id) ? r.skill_name : "";
        },
        fontSize: 10.5,
        fontWeight: 600,
        color: INK,
      },
      labelLayout: { hideOverlap: true, moveOverlap: "shiftY" },
    }));

    series[0].markLine = {
      silent: true,
      symbol: "none",
      lineStyle: { color: "#9A9387", type: "dashed", width: 1.1 },
      label: { show: false },
      data: [{ xAxis: 50 }, { yAxis: 55 }],
    };
    series[0].markArea = {
      silent: true,
      data: [
        [
          {
            name: isCand ? "ĐÒN BẨY TĂNG LƯƠNG\n(Nhu cầu cao · Giá trị cao)" : "ĐIỂM NGHẼN TUYỂN DỤNG\n(Nhu cầu cao · Khan hiếm cao)",
            xAxis: 50,
            yAxis: 55,
            itemStyle: { color: isCand ? "rgba(30, 107, 82, 0.065)" : "rgba(200, 75, 49, 0.065)" },
            label: { position: "insideTopRight", color: isCand ? FOREST : TERRA, fontSize: 10.5, fontWeight: 700, padding: [8, 10] },
          },
          { xAxis: 100, yAxis: 100 },
        ],
        [
          {
            name: isCand ? "NGÁCH LƯƠNG CAO\n(Ít cạnh tranh · Chuyên sâu)" : "CHUYÊN GIA NGÁCH\n(Khan hiếm · Khó săn)",
            xAxis: 0,
            yAxis: 55,
            itemStyle: { color: "rgba(184, 125, 20, 0.05)" },
            label: { position: "insideTopLeft", color: "#8A5D0A", fontSize: 10.5, fontWeight: 700, padding: [8, 10] },
          },
          { xAxis: 50, yAxis: 100 },
        ],
        [
          {
            name: isCand ? "KỸ NĂNG NỀN TẢNG\n(Cần có để qua vòng CV)" : "KỸ NĂNG NỀN TẢNG\n(Nguồn cung rộng)",
            xAxis: 50,
            yAxis: 0,
            itemStyle: { color: "rgba(27, 54, 93, 0.04)" },
            label: { position: "insideBottomRight", color: NAVY, fontSize: 10.5, fontWeight: 700, padding: [8, 10] },
          },
          { xAxis: 100, yAxis: 55 },
        ],
      ],
    };

    setOpt(domId, {
      tooltip: baseTooltip((p) => {
        const r = p.data.raw;
        const qLabel = quadNames[r.quadrant_code] || r.quadrant_vn;
        const hintLine = isCand
          ? `<span style="color:#A7DFC8">Ứng viên: ${r.quadrant_code === "bottleneck" ? "Ưu tiên làm dự án thực tế để tăng lực thương lượng lương" : r.quadrant_code === "niche_scarce" ? "Lợi thế cạnh tranh chuyên sâu, ít đối thủ trực tiếp" : "Nên nắm vững nền tảng để vượt vòng sàng lọc CV"}</span>`
          : `<span style="color:#E7D3A3">HR: ${r.hr_action_hint}</span>`;
        return (
          `<b>${r.skill_name}</b> (${r.category_vn})<br/>` +
          `Phân nhóm: <b>${qLabel}</b><br/>` +
          `Độ khan hiếm / Giá trị: <b>${r.scarcity_index}/100</b> · Nhu cầu: <b>${r.demand_index}/100</b><br/>` +
          `Chênh lệch lương Ridge: <b>${r.ridge_pct_effect > 0 ? "+" : ""}${r.ridge_pct_effect}%</b><br/>` +
          `Vị trí liên quan: ${r.related_roles_vn}<br/>` +
          hintLine
        );
      }),
      legend: {
        top: 0,
        right: 0,
        textStyle: { color: INK2, fontSize: 11.5 },
      },
      grid: { left: 66, right: 48, top: 40, bottom: 48 },
      xAxis: {
        type: "value",
        min: 0,
        max: 100,
        interval: 20,
        name: "Chỉ số Nhu cầu thị trường (Demand Index, 0–100)",
        nameLocation: "middle",
        nameGap: 30,
        nameTextStyle: { color: INK2, fontSize: 11.5, fontWeight: 600 },
        splitLine: { lineStyle: { color: GRID } },
        axisLabel: { color: INK2, fontFamily: FONT_MONO, fontSize: 11 },
      },
      yAxis: {
        type: "value",
        min: 0,
        max: 100,
        interval: 20,
        name: isCand ? "Giá trị đòn bẩy lương (0–100)" : "Độ khan hiếm HR (Scarcity Index)",
        nameLocation: "middle",
        nameRotate: 90,
        nameGap: 42,
        nameTextStyle: { color: INK2, fontSize: 11.5, fontWeight: 600 },
        splitLine: { lineStyle: { color: GRID } },
        axisLabel: { color: INK2, fontFamily: FONT_MONO, fontSize: 11 },
      },
      series,
    });
  }

  /* 7. HOT SKILLS RANKING */
  function renderHotSkills(domId, payload) {
    const rows = ((payload && payload.rows) || []).slice().reverse();
    if (rows.length === 0) {
      setOpt(domId, emptyOption("Chưa có kỹ năng nào khớp bộ lọc."));
      return;
    }
    const sortBy = payload.sort_by || "scarcity_index";
    const vals = rows.map((r) => {
      if (sortBy === "ridge_pct_effect") return r.ridge_pct_effect;
      if (sortBy === "mean_abs_shap_log") return r.mean_abs_shap_log;
      return r.scarcity_index;
    });
    const xLabel =
      sortBy === "ridge_pct_effect"
        ? "Chênh lệch lương tham chiếu Ridge (%)"
        : sortBy === "mean_abs_shap_log"
        ? "Tầm quan trọng SHAP (log-salary)"
        : "Chỉ số Khan hiếm HR (0–100)";

    setOpt(domId, {
      tooltip: baseTooltip((p) => {
        const r = rows[p.dataIndex];
        return `<b>${r.skill_name}</b> (${r.category_vn})<br/>Khan hiếm HR: <b>${r.scarcity_index}/100</b><br/>Chênh lệch Ridge: <b>${r.ridge_pct_effect > 0 ? "+" : ""}${r.ridge_pct_effect}%</b><br/>SHAP: ${r.mean_abs_shap_log}`;
      }),
      grid: { left: 145, right: 48, top: 12, bottom: 40 },
      xAxis: {
        type: "value",
        name: xLabel,
        nameLocation: "middle",
        nameGap: 25,
        nameTextStyle: { color: INK3, fontSize: 11 },
        splitLine: { lineStyle: { color: GRID } },
        axisLabel: { color: INK2, fontFamily: FONT_MONO, fontSize: 10.5 },
      },
      yAxis: {
        type: "category",
        data: rows.map((r) => (r.in_selected_role ? `★ ${r.skill_name}` : r.skill_name)),
        axisLine: { lineStyle: { color: RULE } },
        axisLabel: { color: INK, fontSize: 11.2 },
      },
      series: [{
        type: "bar",
        barMaxWidth: 16,
        data: rows.map((r, i) => ({
          value: vals[i],
          itemStyle: {
            color: sortBy === "scarcity_index"
              ? (r.in_selected_role ? TERRA : (r.scarcity_index >= 60 ? NAVY : SLATE))
              : (r.ridge_pct_effect >= 0 ? FOREST : TERRA),
            borderRadius: vals[i] >= 0 ? [0, 3, 3, 0] : [3, 0, 0, 3],
          },
          label: {
            show: true,
            position: vals[i] >= 0 ? "right" : "left",
            fontFamily: FONT_MONO,
            fontSize: 10,
            color: INK2,
            formatter: sortBy === "ridge_pct_effect"
              ? `${r.ridge_pct_effect > 0 ? "+" : ""}${r.ridge_pct_effect}%`
              : sortBy === "scarcity_index"
              ? `${r.scarcity_index}`
              : `${r.mean_abs_shap_log.toFixed(4)}`,
          },
        })),
      }],
    });
  }

  /* 8. SKILL CO-OCCURRENCE NETWORK */
  function renderSkillNetwork(domId, payload) {
    const nodes = (payload && payload.nodes) || [];
    const edges = (payload && payload.edges) || [];
    if (nodes.length === 0) {
      setOpt(domId, emptyOption("Không đủ nút kỹ năng cho mạng liên kết."));
      return;
    }
    const catList = Array.from(new Set(nodes.map((n) => n.category))).sort();
    const catIdx = new Map(catList.map((c, i) => [c, i]));

    setOpt(domId, {
      tooltip: baseTooltip((p) => {
        if (p.dataType === "edge") return `${p.data.source} ↔ ${p.data.target}`;
        const n = p.data.raw;
        return `<b>${n.name}</b> (${n.category})<br/>Số kết nối: <b>${n.degree}</b><br/>Tín hiệu lương Ridge: <b>${n.ridge_pct > 0 ? "+" : ""}${n.ridge_pct}%</b>`;
      }),
      legend: {
        type: "scroll",
        bottom: 0,
        textStyle: { color: INK2, fontSize: 11 },
        data: catList,
      },
      series: [{
        type: "graph",
        layout: "none",
        roam: true,
        draggable: true,
        categories: catList.map((c, i) => ({ name: c, itemStyle: { color: CAT_PALETTE[i % CAT_PALETTE.length] } })),
        data: nodes.map((n) => ({
          id: n.id,
          name: n.name,
          x: n.x * 220,
          y: n.y * 220,
          category: catIdx.get(n.category),
          symbolSize: Math.max(13, Math.min(34, 11 + n.degree * 1.45)),
          raw: n,
          label: { show: true, position: "top", fontSize: 10.5, color: INK },
          itemStyle: { borderColor: "#FFFFFF", borderWidth: 1.5 },
        })),
        links: edges.map((e) => ({
          source: e.source,
          target: e.target,
          lineStyle: { color: "rgba(130, 124, 114, 0.34)", width: Math.max(0.8, (e.weight || 0.4) * 2.2), curveness: 0.08 },
        })),
        emphasis: {
          focus: "adjacency",
          lineStyle: { width: 2.5, color: NAVY },
        },
      }],
    });
  }

  /* 9. SALARY HEATMAP (Role x Level) */
  function renderSalaryHeatmap(domId, payload) {
    if (!payload || !payload.rows || payload.rows.length === 0) {
      setOpt(domId, emptyOption("Không có ô Vị trí × Cấp bậc nào đạt ≥5 tin công khai lương."));
      return;
    }
    const vals = payload.cells.map((c) => c[2]).filter((v) => v != null);
    const minV = vals.length ? Math.min(...vals) : 10;
    const maxV = vals.length ? Math.max(...vals) : 60;

    setOpt(domId, {
      tooltip: baseTooltip((p) => {
        const [xi, yi, v, n] = p.data.meta;
        const valTxt = v == null ? (n > 0 ? `<5 tin (ẩn, n=${n})` : "Không có tin") : `<b>${v.toFixed(1)} tr VND/tháng</b> (n=${n})`;
        return `<b>${payload.rows[yi]}</b> · ${payload.cols[xi]}<br/>Trung vị lương: ${valTxt}`;
      }),
      grid: { left: 138, right: 18, top: 14, bottom: 48 },
      xAxis: {
        type: "category",
        data: payload.cols,
        axisLine: { lineStyle: { color: RULE } },
        axisLabel: { color: INK, fontSize: 11.2 },
      },
      yAxis: {
        type: "category",
        data: payload.rows,
        axisLine: { lineStyle: { color: RULE } },
        axisLabel: { color: INK, fontSize: 11.2 },
      },
      visualMap: {
        show: false,
        min: minV,
        max: maxV,
        inRange: { color: ["#EEF5F1", "#A8CEBF", "#3D7E8A", "#1B365D"] },
      },
      series: [{
        type: "heatmap",
        data: payload.cells.map(([x, y, v, n]) => ({
          value: [x, y, v == null ? "-" : v],
          meta: [x, y, v, n],
          itemStyle: v == null ? { color: "#F4F1EA", borderColor: "#FFFFFF", borderWidth: 1.5 } : { borderColor: "#FFFFFF", borderWidth: 1.5 },
          label: { color: v != null && v >= minV + (maxV - minV) * 0.6 ? "#FFFFFF" : "#141413" },
        })),
        label: {
          show: true,
          fontFamily: FONT_MONO,
          fontSize: 10.2,
          formatter: (p) => {
            const [, , v, n] = p.data.meta;
            if (v == null) return n > 0 ? "<5" : "—";
            return `${v.toFixed(1)}\n(n=${n})`;
          },
        },
      }],
    });
  }

  /* 10. SALARY BOXPLOT (Horizontal) */
  function renderSalaryBoxplot(domId, rows, companyRefLines) {
    if (!rows || rows.length === 0) {
      setOpt(domId, emptyOption("Không đủ mẫu (≥3 tin/nhóm) để vẽ phân phối lương."));
      return;
    }
    const cats = rows.map((r) => `${r.group} (n=${r.n})`);
    const boxData = rows.map((r) => [r.min, r.q1, r.median, r.q3, r.max]);

    const refMarks = (companyRefLines || [])
      .filter((c) => c.median_m != null)
      .map((c) => ({
        xAxis: c.median_m,
        name: c.label,
        lineStyle: { color: TERRA, type: "dashed", width: 1.5 },
        label: { formatter: `${c.label}: ${c.median_m} tr`, color: TERRA, fontSize: 10.5, fontWeight: 600, position: "insideEndTop" },
      }));

    setOpt(domId, {
      tooltip: baseTooltip((p) => {
        const r = rows[p.dataIndex];
        return `<b>${r.group}</b> (n=${r.n})<br/>Trung vị: <b>${r.median} tr</b> · TB: ${r.mean} tr<br/>Q1–Q3: [${r.q1} – ${r.q3}] tr<br/>Min–Max (không ngoại lệ): [${r.min} – ${r.max}] tr`;
      }),
      grid: { left: 16, right: 24, top: 24, bottom: 38, containLabel: true },
      xAxis: {
        type: "value",
        name: "Triệu VND / tháng",
        nameLocation: "middle",
        nameGap: 24,
        nameTextStyle: { color: INK3, fontSize: 11 },
        splitLine: { lineStyle: { color: GRID } },
        axisLabel: { color: INK2, fontFamily: FONT_MONO, fontSize: 11 },
      },
      yAxis: {
        type: "category",
        data: cats,
        axisLine: { lineStyle: { color: RULE } },
        axisLabel: { color: INK, fontSize: 11.2 },
      },
      series: [{
        type: "boxplot",
        data: boxData,
        itemStyle: {
          color: "rgba(27, 54, 93, 0.16)",
          borderColor: NAVY,
          borderWidth: 1.6,
        },
        markLine: refMarks.length ? { symbol: "none", silent: true, data: refMarks } : undefined,
      }],
    });
  }

  /* 11. COMPANY COMPARISON (Actual vs Pred P50) */
  function renderCompanyComparison(domId, summaryRows, marketMedian) {
    const valid = (summaryRows || []).filter((r) => !r.sample_suppressed && r.median_actual_m != null);
    if (valid.length === 0) {
      setOpt(domId, emptyOption("Không có dữ liệu so sánh loại công ty."));
      return;
    }
    const hasFocus = valid.some((r) => r.is_focused);
    setOpt(domId, {
      tooltip: {
        trigger: "axis",
        axisPointer: { type: "shadow" },
        backgroundColor: "#181817",
        borderWidth: 0,
        textStyle: { color: "#F7F5F0", fontFamily: FONT_SANS, fontSize: 12 },
      },
      legend: { top: 0, right: 0, textStyle: { color: INK2, fontSize: 11.5 } },
      grid: { left: 48, right: 18, top: 38, bottom: 48 },
      xAxis: {
        type: "category",
        data: valid.map((r) => r.company_type_vn),
        axisLine: { lineStyle: { color: RULE } },
        axisLabel: { color: INK, fontSize: 11.2, interval: 0, rotate: 14 },
      },
      yAxis: {
        type: "value",
        name: "Triệu VND",
        nameTextStyle: { color: INK3, fontSize: 11 },
        splitLine: { lineStyle: { color: GRID } },
        axisLabel: { color: INK2, fontFamily: FONT_MONO, fontSize: 11 },
      },
      series: [
        {
          name: "Trung vị thực tế",
          type: "bar",
          barMaxWidth: 26,
          data: valid.map((r) => ({
            value: r.median_actual_m,
            itemStyle: {
              color: hasFocus ? (r.is_focused ? TERRA : "#BCC6D4") : NAVY,
              borderRadius: [3, 3, 0, 0],
            },
            label: { show: true, position: "top", fontFamily: FONT_MONO, fontSize: 10.5, color: INK, formatter: `${r.median_actual_m}` },
          })),
          markLine: {
            silent: true,
            symbol: "none",
            lineStyle: { color: INK2, type: "dashed", width: 1.2 },
            data: [{ yAxis: marketMedian || 35.0 }],
            label: { formatter: `TT: ${marketMedian || 35.0} tr`, position: "insideEndTop", color: INK2, fontSize: 10.5 },
          },
        },
        {
          name: "Dự đoán P50",
          type: "bar",
          barMaxWidth: 26,
          data: valid.map((r) => ({
            value: r.median_pred_p50_m,
            itemStyle: {
              color: hasFocus ? (r.is_focused ? OCHRE : "#E5D8BF") : OCHRE,
              borderRadius: [3, 3, 0, 0],
            },
          })),
        },
      ],
    });
  }

  /* 12. COMPANY DISPERSION & ERROR AUDIT */
  function renderCompanyDispersion(domId, summaryRows) {
    const valid = (summaryRows || []).filter((r) => !r.sample_suppressed && r.mae_m != null);
    if (valid.length === 0) {
      setOpt(domId, emptyOption("Không có dữ liệu sai số theo loại công ty."));
      return;
    }
    setOpt(domId, {
      tooltip: {
        trigger: "axis",
        backgroundColor: "#181817",
        borderWidth: 0,
        textStyle: { color: "#F7F5F0", fontFamily: FONT_SANS, fontSize: 12 },
      },
      legend: { top: 0, left: 0, textStyle: { color: INK2, fontSize: 11 } },
      grid: { left: 48, right: 54, top: 48, bottom: 54 },
      xAxis: {
        type: "category",
        data: valid.map((r) => r.company_type_vn),
        axisLine: { lineStyle: { color: RULE } },
        axisLabel: { color: INK, fontSize: 11.2, interval: 0, rotate: 14 },
      },
      yAxis: [
        {
          type: "value",
          name: "Triệu VND",
          nameTextStyle: { color: INK3, fontSize: 11 },
          splitLine: { lineStyle: { color: GRID } },
          axisLabel: { color: INK2, fontFamily: FONT_MONO, fontSize: 10.5 },
        },
        {
          type: "value",
          name: "Độ phủ %",
          min: 60,
          max: 100,
          nameTextStyle: { color: INK3, fontSize: 11 },
          splitLine: { show: false },
          axisLabel: { color: FOREST, fontFamily: FONT_MONO, fontSize: 10.5, formatter: "{value}%" },
        },
      ],
      series: [
        {
          name: "Sai số MAE (tr)",
          type: "bar",
          barMaxWidth: 22,
          itemStyle: { color: TERRA, borderRadius: [3, 3, 0, 0] },
          data: valid.map((r) => r.mae_m),
        },
        {
          name: "Độ rộng KTC 80% (tr)",
          type: "bar",
          barMaxWidth: 22,
          itemStyle: { color: SLATE, borderRadius: [3, 3, 0, 0] },
          data: valid.map((r) => r.mean_width_m),
        },
        {
          name: "Độ phủ 80% (%)",
          type: "line",
          yAxisIndex: 1,
          symbol: "circle",
          symbolSize: 7,
          lineStyle: { color: FOREST, width: 2 },
          itemStyle: { color: FOREST },
          data: valid.map((r) => r.coverage_80_pct),
        },
      ],
    });
  }

  /* 13. COMPANY COUNTERFACTUAL INTERVALS (All 6 types incl. Startup) */
  function renderCompanyCounterfactual(domId, cfPayload) {
    const rows = ((cfPayload && cfPayload.rows) || []).slice().reverse();
    if (rows.length === 0) {
      setOpt(domId, emptyOption("Mô hình chưa sẵn sàng để mô phỏng đối chứng."));
      return;
    }
    const cats = rows.map((r) => (r.note_small_sample ? `${r.company_type_vn} *` : r.company_type_vn));
    const maxV = Math.max(...rows.map((r) => r.p90_m)) * 1.12;

    setOpt(domId, {
      tooltip: baseTooltip((p) => {
        const r = rows[p.dataIndex];
        return `<b>${r.company_type_vn}</b><br/>P10: <b>${r.p10_m} tr</b> · P50: <b>${r.p50_m} tr</b> · P90: <b>${r.p90_m} tr</b><br/>Chênh vs TB 6 khối: ${r.delta_vs_avg_m > 0 ? "+" : ""}${r.delta_vs_avg_m} tr${r.note_small_sample ? "<br/><i>* Mẫu OOF Startup &lt;5 tin; hiển thị ước lượng từ mô hình Task 5.</i>" : ""}`;
      }),
      grid: { left: 138, right: 26, top: 18, bottom: 38 },
      xAxis: {
        type: "value",
        min: 0,
        max: Math.ceil(maxV),
        name: "Khoảng lương dự kiến [P10 – P50 – P90] (tr VND)",
        nameLocation: "middle",
        nameGap: 24,
        nameTextStyle: { color: INK3, fontSize: 11 },
        splitLine: { lineStyle: { color: GRID } },
        axisLabel: { color: INK2, fontFamily: FONT_MONO, fontSize: 11 },
      },
      yAxis: {
        type: "category",
        data: cats,
        axisLine: { lineStyle: { color: RULE } },
        axisLabel: { color: INK, fontSize: 11.5 },
      },
      series: [
        {
          type: "custom",
          silent: true,
          renderItem(params, api) {
            const y = api.coord([0, params.dataIndex])[1];
            const x1 = api.coord([api.value(0), params.dataIndex])[0];
            const x2 = api.coord([api.value(1), params.dataIndex])[0];
            const r = rows[params.dataIndex];
            return {
              type: "rect",
              shape: { x: x1, y: y - 6, width: Math.max(2, x2 - x1), height: 12, r: 4 },
              style: { fill: r.is_focused ? "rgba(200,75,49,0.28)" : "rgba(27,54,93,0.18)" },
            };
          },
          data: rows.map((r) => [r.p10_m, r.p90_m]),
        },
        {
          type: "scatter",
          symbolSize: 11,
          data: rows.map((r) => ({
            value: r.p50_m,
            itemStyle: { color: r.is_focused ? TERRA : NAVY, borderColor: "#FFFFFF", borderWidth: 2 },
            label: { show: true, position: "top", formatter: `${r.p50_m} tr`, fontFamily: FONT_MONO, fontSize: 10.5, fontWeight: 600, color: INK },
          })),
        },
      ],
    });
  }

  /* 14. ROLE x COMPANY TE HEATMAP */
  function renderRoleCompanyTE(domId, payload) {
    if (!payload || !payload.roles || payload.roles.length === 0) {
      setOpt(domId, emptyOption("Chưa có dữ liệu ma trận Vị trí × Loại công ty."));
      return;
    }
    const vals = payload.cells.map((c) => c[2]).filter((v) => v != null);
    const minV = vals.length ? Math.min(...vals) : 20;
    const maxV = vals.length ? Math.max(...vals) : 50;

    setOpt(domId, {
      tooltip: baseTooltip((p) => {
        const [xi, yi, v] = p.value;
        return `<b>${payload.roles[yi]}</b> · ${payload.company_type_labels[xi]}<br/>Lương tham chiếu (TE): <b>${v === "-" ? "Không đủ mẫu" : `${v} tr VND`}</b>`;
      }),
      grid: { left: 124, right: 16, top: 12, bottom: 72 },
      xAxis: {
        type: "category",
        data: payload.company_type_labels,
        axisLine: { lineStyle: { color: RULE } },
        axisLabel: { color: INK, fontSize: 10.8, interval: 0, rotate: 18 },
      },
      yAxis: {
        type: "category",
        data: payload.roles,
        axisLine: { lineStyle: { color: RULE } },
        axisLabel: { color: INK, fontSize: 11 },
      },
      visualMap: {
        show: false,
        min: minV,
        max: maxV,
        inRange: { color: ["#F2EEE6", "#B9CBE0", "#4A77A8", "#1B365D"] },
      },
      series: [{
        type: "heatmap",
        data: payload.cells.map(([x, y, v]) => ({
          value: [x, y, v == null ? "-" : v],
          itemStyle: v == null ? { color: "#F6F3EC", borderColor: "#FFFFFF", borderWidth: 1.5 } : { borderColor: "#FFFFFF", borderWidth: 1.5 },
          label: { color: v != null && v >= minV + (maxV - minV) * 0.58 ? "#FFFFFF" : "#141413" },
        })),
        label: {
          show: true,
          fontFamily: FONT_MONO,
          fontSize: 10.5,
          fontWeight: 600,
          formatter: (p) => (p.value[2] === "-" ? "—" : `${p.value[2]}`),
        },
      }],
    });
  }

  /* 15. ESTIMATOR INTERVAL GAUGE */
  function renderEstimatorInterval(domId, pred, offeredM) {
    const p10 = pred.p10_m;
    const p50 = pred.p50_m;
    const p90 = pred.p90_m;
    const itv = pred.itviec_benchmark_m;
    const maxX = Math.ceil((Math.max(p90, offeredM || 0, itv || 0) * 1.18) / 10) * 10;

    const markLines = [];
    if (itv != null) {
      markLines.push({
        xAxis: itv,
        lineStyle: { color: FOREST, type: "dotted", width: 2 },
        label: { formatter: `ITviec: ${itv.toFixed(1)} tr`, color: FOREST, fontWeight: 600, fontSize: 11, position: "end", distance: 6 },
      });
    }
    if (offeredM != null && offeredM > 0) {
      const closeToItv = itv != null && Math.abs(offeredM - itv) < maxX * 0.16;
      markLines.push({
        xAxis: offeredM,
        lineStyle: { color: TERRA, type: "dashed", width: 2 },
        label: {
          formatter: `Đề xuất: ${offeredM.toFixed(1)} tr`,
          color: TERRA,
          fontWeight: 700,
          fontSize: 11,
          position: "end",
          distance: closeToItv ? 22 : 6,
        },
      });
    }

    setOpt(domId, {
      tooltip: baseTooltip((p) => `<b>${p.name}</b>: ${p.value[0]} tr VND/tháng`),
      grid: { left: 26, right: 32, top: 58, bottom: 48 },
      xAxis: {
        type: "value",
        min: 0,
        max: maxX,
        name: "Triệu VND / tháng",
        nameLocation: "middle",
        nameGap: 25,
        nameTextStyle: { color: INK3, fontSize: 11 },
        splitLine: { lineStyle: { color: GRID } },
        axisLabel: { color: INK2, fontFamily: FONT_MONO, fontSize: 11 },
      },
      yAxis: { type: "category", data: ["Lương"], show: false },
      series: [
        {
          type: "custom",
          silent: true,
          renderItem(params, api) {
            const y = api.coord([0, 0])[1];
            const x1 = api.coord([p10, 0])[0];
            const x2 = api.coord([p90, 0])[0];
            return {
              type: "rect",
              shape: { x: x1, y: y - 10, width: Math.max(4, x2 - x1), height: 20, r: 6 },
              style: { fill: "rgba(27, 54, 93, 0.22)" },
            };
          },
          data: [0],
        },
        {
          type: "scatter",
          data: [
            { name: "Cận dưới P10", value: [p10, 0], symbolSize: 12, itemStyle: { color: "#6E6A63", borderColor: "#FFF", borderWidth: 2 }, label: { show: true, position: "bottom", distance: 12, formatter: `P10\n${p10.toFixed(1)} tr`, fontFamily: FONT_MONO, fontSize: 11, color: INK2 } },
            { name: "Trung vị P50", value: [p50, 0], symbolSize: 18, itemStyle: { color: NAVY, borderColor: "#FFF", borderWidth: 2.5 }, label: { show: true, position: "top", distance: 12, formatter: `P50: ${p50.toFixed(1)} tr`, fontFamily: FONT_MONO, fontSize: 12.5, fontWeight: 700, color: NAVY } },
            { name: "Cận trên P90", value: [p90, 0], symbolSize: 12, itemStyle: { color: "#6E6A63", borderColor: "#FFF", borderWidth: 2 }, label: { show: true, position: "bottom", distance: 12, formatter: `P90\n${p90.toFixed(1)} tr`, fontFamily: FONT_MONO, fontSize: 11, color: INK2 } },
          ],
          markLine: markLines.length ? { symbol: "none", silent: true, data: markLines } : undefined,
        },
      ],
    });
  }

  /* 16. ESTIMATOR SHAP DRIVERS */
  function renderEstimatorShap(domId, posDrivers, negDrivers) {
    const rows = [
      ...(negDrivers || []).map((d) => ({ label: d.label, pct: d.approx_pct })),
      ...(posDrivers || []).map((d) => ({ label: d.label, pct: d.approx_pct })),
    ].sort((a, b) => a.pct - b.pct);

    if (rows.length === 0) {
      setOpt(domId, emptyOption("Chưa có yếu tố phân tách SHAP nổi bật."));
      return;
    }

    const minPct = Math.min(0, ...rows.map((r) => r.pct));
    const maxPct = Math.max(0, ...rows.map((r) => r.pct));
    const xMin = minPct < 0 ? Math.floor(minPct * 1.48 - 4) : 0;
    const xMax = maxPct > 0 ? Math.ceil(maxPct * 1.38 + 4) : 5;

    setOpt(domId, {
      tooltip: baseTooltip((p) => {
        const r = rows[p.dataIndex];
        return `<b>${r.label}</b><br/>Tác động xấp xỉ: <b>${r.pct > 0 ? "+" : ""}${r.pct.toFixed(1)}%</b>`;
      }),
      grid: { left: 16, right: 44, top: 10, bottom: 36, containLabel: true },
      xAxis: {
        type: "value",
        min: xMin,
        max: xMax,
        name: "Tác động xấp xỉ (%)",
        nameLocation: "middle",
        nameGap: 22,
        nameTextStyle: { color: INK3, fontSize: 10.5 },
        splitLine: { lineStyle: { color: GRID } },
        axisLabel: { color: INK2, fontFamily: FONT_MONO, fontSize: 10.5, formatter: "{value}%" },
      },
      yAxis: {
        type: "category",
        data: rows.map((r) => (r.label.length > 42 ? `${r.label.slice(0, 41)}…` : r.label)),
        axisLine: { lineStyle: { color: RULE } },
        axisLabel: { color: INK, fontSize: 11 },
      },
      series: [{
        type: "bar",
        barMaxWidth: 16,
        data: rows.map((r) => ({
          value: Number(r.pct.toFixed(2)),
          itemStyle: {
            color: r.pct >= 0 ? FOREST : TERRA,
            borderRadius: r.pct >= 0 ? [0, 3, 3, 0] : [3, 0, 0, 3],
          },
          label: {
            show: true,
            position: r.pct >= 0 ? "right" : "left",
            formatter: `${r.pct > 0 ? "+" : ""}${r.pct.toFixed(1)}%`,
            fontFamily: FONT_MONO,
            fontSize: 10.5,
            color: INK2,
          },
        })),
        markLine: {
          silent: true,
          symbol: "none",
          lineStyle: { color: INK2, width: 1 },
          data: [{ xAxis: 0 }],
          label: { show: false },
        },
      }],
    });
  }

  window.EditorialCharts = {
    resizeAllCharts,
    renderWeeklySource,
    renderHotCold,
    renderForecast,
    renderCityDist,
    renderDemandHeatmap,
    renderScarcityMatrix,
    renderHotSkills,
    renderSkillNetwork,
    renderSalaryHeatmap,
    renderSalaryBoxplot,
    renderCompanyComparison,
    renderCompanyDispersion,
    renderCompanyCounterfactual,
    renderRoleCompanyTE,
    renderEstimatorInterval,
    renderEstimatorShap,
  };
})();
