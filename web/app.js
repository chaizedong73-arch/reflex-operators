(() => {
  "use strict";

  const $ = (id) => document.getElementById(id);

  // Two entities only: Environment (4 lines) + Self (5 lines), forming a 3D lattice around the Center Result.
  const NODES = [
    // --- Environment (4) ---
    {
      key: "cue_match",
      entity: "env",
      label: "线索撞线",
      low: "无关",
      high: "直击暗桩",
      min: 0,
      max: 1,
      step: 0.02,
      p0: [-1.15, -0.82, 0.72],
      p1: [0.92, -0.96, 0.42],
    },
    {
      key: "prediction_error",
      entity: "env",
      label: "预期外程度",
      low: "按套路",
      high: "完全突发",
      min: 0,
      max: 1,
      step: 0.02,
      p0: [-0.95, 0.92, 0.58],
      p1: [1.08, 0.72, 0.68],
    },
    {
      key: "social_exposure",
      entity: "env",
      label: "旁人注视压力",
      low: "无人",
      high: "众目睽睽",
      min: 0,
      max: 1,
      step: 0.02,
      p0: [0.95, -0.92, -0.45],
      p1: [0.76, 1.05, 0.25],
    },
    {
      key: "window_ms",
      entity: "env",
      label: "反应时间余量",
      low: "80ms",
      high: "500ms",
      min: 80,
      max: 500,
      step: 10,
      unit: "ms",
      p0: [-1.05, -0.78, -0.58],
      p1: [-0.72, 0.98, -0.32],
    },

    // --- Self (5) ---
    {
      key: "arc_sensitivity",
      entity: "self",
      label: "旧伤条件反射",
      low: "钝感",
      high: "一碰就炸",
      min: 0,
      max: 1,
      step: 0.02,
      p0: [-0.88, 0.42, 0.98],
      p1: [0.68, -0.52, -0.95],
    },
    {
      key: "carryover_mood",
      entity: "self",
      label: "前序情绪余波",
      low: "平和",
      high: "憋火/发慌",
      min: 0,
      max: 1,
      step: 0.02,
      p0: [0.55, 0.96, -0.76],
      p1: [-0.82, -0.48, 0.88],
    },
    {
      key: "embodied_skill",
      entity: "self",
      label: "肌肉级硬实力",
      low: "手无寸铁",
      high: "稳如老手",
      min: 0,
      max: 1,
      step: 0.02,
      p0: [-0.96, 0.22, -0.82],
      p1: [0.98, 0.12, -0.72],
    },
    {
      key: "external_leverage",
      entity: "self",
      label: "身外底牌资源",
      low: "无退路",
      high: "暗藏杀招",
      min: 0,
      max: 1,
      step: 0.02,
      p0: [-0.45, -1.04, -0.75],
      p1: [0.78, -0.62, 0.86],
    },
    {
      key: "suppression_gain",
      entity: "self",
      label: "面具压制习惯",
      low: "直给",
      high: "极强伪装",
      min: 0,
      max: 1,
      step: 0.02,
      p0: [-0.32, 1.08, -0.25],
      p1: [1.05, -0.22, 0.62],
    },
  ];

  const EMP_SLIDERS = [
    ["amp", "脉冲振幅 amp", 4, 32, 0.5, 1],
    ["tau_ms", "脉冲时程 tau_ms", 16, 180, 1, 0],
    ["drift_c", "受控漂移 drift_c", 0.25, 0.85, 0.01, 2],
    ["drift_sd", "漂移变异 drift_sd", 0, 0.2, 0.01, 2],
    ["boundary", "决策边界 boundary", 36, 90, 1, 0],
    ["x0_jitter", "起点变异 x0_jitter", 2, 36, 1, 0],
    ["early_ctrl_ratio", "初始抑制比", 0.4, 1.0, 0.02, 2],
    ["mask_ramp_ms", "抑制爬坡 ms", 20, 180, 5, 0],
    ["t_nd_mean", "非决策耗时 ms", 180, 360, 5, 0],
  ];

  const state = {
    presets: [],
    activePresetId: null,
    activeMeta: {},
    values: {},
    seed: 42,
    latestTrace: null,
    latestDirectives: "",
    empirical: {},
    fitted: {},

    // 3D camera & interaction
    yaw: 0.42,
    pitch: 0.24,
    autoSpin: true,
    draggingMode: null, // 'rotate' | 'bead'
    dragNodeKey: null,
    hoverNodeKey: null,
    lastPointer: { x: 0, y: 0 },
    projectedNodes: [],
    runTimer: null,
  };

  function esc(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  async function apiGet(url) {
    const r = await fetch(url);
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    return r.json();
  }

  async function apiPost(url, payload) {
    const r = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const d = await r.json();
    if (!r.ok || !d.ok) throw new Error(d.error || `HTTP ${r.status}`);
    return d;
  }

  function formatNodeVal(node, val) {
    if (node.unit === "ms") return `${Math.round(val)} ms`;
    return `${Math.round(val * 100)}%`;
  }

  function nodeNormalized(node) {
    return Math.max(0, Math.min(1, (state.values[node.key] - node.min) / (node.max - node.min)));
  }

  function renderSideSliders() {
    const buildHtml = (list) =>
      list
        .map(
          (n) => `
          <div class="node-slider">
            <div class="node-slider-head">
              <label for="sl_${n.key}">${esc(n.label)}</label>
              <span class="node-slider-val" id="val_${n.key}">${formatNodeVal(n, state.values[n.key])}</span>
            </div>
            <input id="sl_${n.key}" type="range" min="${n.min}" max="${n.max}" step="${n.step}" value="${state.values[n.key]}" />
          </div>`
        )
        .join("");

    $("envSliders").innerHTML = buildHtml(NODES.filter((n) => n.entity === "env"));
    $("selfSliders").innerHTML = buildHtml(NODES.filter((n) => n.entity === "self"));

    NODES.forEach((n) => {
      const el = $(`sl_${n.key}`);
      el.addEventListener("input", () => {
        state.values[n.key] = Number(el.value);
        $(`val_${n.key}`).textContent = formatNodeVal(n, state.values[n.key]);
        scheduleRun();
      });
    });
  }

  function syncSlidersFromValues() {
    NODES.forEach((n) => {
      const el = $(`sl_${n.key}`);
      if (el) {
        el.value = state.values[n.key];
        $(`val_${n.key}`).textContent = formatNodeVal(n, state.values[n.key]);
      }
    });
  }

  function renderPresets() {
    $("presetStrip").innerHTML = state.presets
      .map(
        (p) =>
          `<button class="chip-btn ${p.id === state.activePresetId ? "is-active" : ""}" data-id="${esc(p.id)}">${esc(p.name)}</button>`
      )
      .join("");
    $("presetStrip").querySelectorAll(".chip-btn").forEach((b) => {
      b.addEventListener("click", () => selectPreset(b.dataset.id));
    });
  }

  function selectPreset(pid) {
    const p = state.presets.find((x) => x.id === pid);
    if (!p) return;
    state.activePresetId = pid;
    state.activeMeta = { ...p.params };
    state.seed = p.params.seed ?? 42;

    const baseThresh = Number(p.params.base_threshold ?? 0.38);
    state.values = {
      cue_match: Number(p.params.cue_match ?? 0.85),
      prediction_error: Number(p.params.prediction_error ?? 0.85),
      social_exposure: Number(p.params.social_exposure ?? 0.8),
      window_ms: Number(p.params.window_ms ?? 500),
      arc_sensitivity: Math.max(0, Math.min(1, Number((1 - baseThresh).toFixed(2)))),
      carryover_mood: Math.max(Number(p.params.dread ?? 0), Number(p.params.irritability ?? 0)),
      embodied_skill: Number(p.params.embodied_skill ?? 0.25),
      external_leverage: Number(p.params.external_leverage ?? 0.1),
      suppression_gain: Number(p.params.suppression_gain ?? 0.85),
    };
    renderPresets();
    syncSlidersFromValues();
    runPipeline();
  }

  function buildRunPayload() {
    const m = state.activeMeta;
    const mood = state.values.carryover_mood;
    const isIrrit = (m.emotion_channel || "") === "irritability";
    return {
      ...m,
      seed: state.seed,
      cue_match: state.values.cue_match,
      prediction_error: state.values.prediction_error,
      social_exposure: state.values.social_exposure,
      window_ms: state.values.window_ms,
      base_threshold: Math.max(0.08, Math.min(0.92, 1.0 - state.values.arc_sensitivity)),
      dread: isIrrit ? Number(m.dread ?? 0.05) : mood,
      irritability: isIrrit ? mood : Number(m.irritability ?? 0.05),
      embodied_skill: state.values.embodied_skill,
      external_leverage: state.values.external_leverage,
      suppression_gain: state.values.suppression_gain,
    };
  }

  async function runPipeline() {
    try {
      const res = await apiPost("/api/run", buildRunPayload());
      state.latestTrace = res.trace;
      state.latestDirectives = res.directives;
      updateVerdictBar(res.trace, res.directives);
    } catch (err) {
      $("verdictSurface").textContent = `计算错误：${err.message}`;
    }
  }

  function scheduleRun() {
    clearTimeout(state.runTimer);
    state.runTimer = setTimeout(runPipeline, 65);
  }

  function updateVerdictBar(tr, directives) {
    const badge = $("verdictBadge");
    if (tr.window_ms < 240 || tr.reflex_slip) {
      badge.className = "verdict-badge is-slip";
      badge.textContent = tr.window_ms < 240 ? "来不及压制·惊跳直出" : "冲动越界滑脱";
    } else if (tr.peak_internal_surge >= 0.45 && tr.collision_intensity >= 0.30) {
      badge.className = "verdict-badge is-mask";
      badge.textContent = "表面压平·内部对撞";
    } else if (tr.peak_internal_surge >= 0.45) {
      badge.className = "verdict-badge is-mask";
      badge.textContent = "明显波澜";
    } else {
      badge.className = "verdict-badge is-calm";
      badge.textContent = "稳态未破防";
    }

    $("verdictSurface").textContent = `外显：${tr.surface_behavior}`;
    $("verdictResidue").textContent = `意识余味（觉察度 ${Math.round(tr.conscious_awareness * 100)}%）：${tr.post_500ms_residue}`;
    $("verdictLeaks").innerHTML = (tr.micro_leakages || []).length
      ? tr.micro_leakages.map((l) => `<span class="leak-pill">微泄露：${esc(l)}</span>`).join("")
      : `<span class="leak-pill" style="background:var(--core-calm-soft);color:var(--core-calm);">无明显微泄露</span>`;

    const rtText = tr.trial_rt_ms != null ? `${tr.trial_rt_ms.toFixed(0)} ms` : `${tr.window_ms} ms 截断`;
    $("verdictStats").innerHTML = `涌浪 ${Math.round(tr.peak_internal_surge * 100)}%<br>对撞 ${Math.round(tr.collision_intensity * 100)}%<br>RT ${rtText}`;
    $("outDirectives").textContent = directives || "";
  }

  // --- 3D Projection & Canvas Renderer (matching Image #1 intersecting-line cage + central result) ---
  function rotate3D(pt, yaw, pitch) {
    const [x, y, z] = pt;
    const cy = Math.cos(yaw);
    const sy = Math.sin(yaw);
    const x1 = x * cy - z * sy;
    const z1 = x * sy + z * cy;
    const cp = Math.cos(pitch);
    const sp = Math.sin(pitch);
    const y2 = y * cp - z1 * sp;
    const z2 = y * sp + z1 * cp;
    return [x1, y2, z2];
  }

  function project(pt3, w, h) {
    const fov = 3.6;
    const scale = Math.min(w, h) * 0.34;
    const zCam = fov - pt3[2];
    const persp = fov / Math.max(0.8, zCam);
    return {
      x: w * 0.5 + pt3[0] * scale * persp,
      y: h * 0.46 - pt3[1] * scale * persp,
      z: pt3[2],
      persp,
    };
  }

  function computePullWeight(node) {
    const v = nodeNormalized(node);
    const tr = state.latestTrace;
    if (!tr) return 0.3 + v * 0.4;
    if (node.entity === "env") return 0.25 + v * 0.65;
    if (node.key === "suppression_gain") return 0.2 + tr.collision_intensity * 0.75;
    return 0.2 + v * 0.6;
  }

  function draw3DCage() {
    const canvas = $("cageCanvas");
    if (!canvas) return;
    const dpr = window.devicePixelRatio || 1;
    const rect = canvas.getBoundingClientRect();
    const w = Math.max(300, rect.width);
    const h = Math.max(300, rect.height);
    if (canvas.width !== Math.round(w * dpr) || canvas.height !== Math.round(h * dpr)) {
      canvas.width = Math.round(w * dpr);
      canvas.height = Math.round(h * dpr);
    }

    const ctx = canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);

    if (state.autoSpin && !state.draggingMode && !state.hoverNodeKey) {
      state.yaw += 0.0028;
    }

    const centerProj = project(rotate3D([0, 0, 0], state.yaw, state.pitch), w, h);

    // Build depth-sorted draw items for all 9 struts
    const items = NODES.map((node) => {
      const t = nodeNormalized(node);
      const bx = node.p0[0] + t * (node.p1[0] - node.p0[0]);
      const by = node.p0[1] + t * (node.p1[1] - node.p0[1]);
      const bz = node.p0[2] + t * (node.p1[2] - node.p0[2]);

      const r0 = rotate3D(node.p0, state.yaw, state.pitch);
      const r1 = rotate3D(node.p1, state.yaw, state.pitch);
      const rb = rotate3D([bx, by, bz], state.yaw, state.pitch);

      const s0 = project(r0, w, h);
      const s1 = project(r1, w, h);
      const sb = project(rb, w, h);

      return {
        node,
        t,
        s0,
        s1,
        sb,
        depth: (r0[2] + r1[2]) * 0.5,
        pull: computePullWeight(node),
      };
    });

    items.sort((a, b) => a.depth - b.depth);
    state.projectedNodes = items;

    // 1. Draw back-half struts & filaments, then center sphere, then front-half struts
    let centerDrawn = false;

    const drawCenter = () => {
      const tr = state.latestTrace;
      const surge = tr ? tr.peak_internal_surge : 0.3;
      const coll = tr ? tr.collision_intensity : 0.2;
      const isSlip = tr && (tr.window_ms < 240 || tr.reflex_slip);

      let coreColor = "#0f766e";
      let coreSoft = "rgba(15, 118, 110, 0.14)";
      let shortLabel = "稳态";
      if (isSlip) {
        coreColor = "#b91c1c";
        coreSoft = "rgba(185, 28, 28, 0.16)";
        shortLabel = "惊跳外露";
      } else if (surge >= 0.45 && coll >= 0.3) {
        coreColor = "#b45309";
        coreSoft = "rgba(180, 83, 9, 0.16)";
        shortLabel = "表面压平·内里对撞";
      } else if (surge >= 0.45) {
        coreColor = "#b45309";
        coreSoft = "rgba(180, 83, 9, 0.14)";
        shortLabel = "明显波澜";
      }

      const outerR = 24 + surge * 22;
      const innerR = 14 + coll * 8;

      ctx.beginPath();
      ctx.arc(centerProj.x, centerProj.y, outerR, 0, Math.PI * 2);
      ctx.fillStyle = coreSoft;
      ctx.fill();

      ctx.beginPath();
      ctx.arc(centerProj.x, centerProj.y, innerR, 0, Math.PI * 2);
      ctx.fillStyle = coreColor;
      ctx.fill();
      ctx.lineWidth = 2.5;
      ctx.strokeStyle = "#ffffff";
      ctx.stroke();

      // Center pill caption
      ctx.font = '700 12px "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif';
      ctx.textAlign = "center";
      ctx.fillStyle = "#111827";
      ctx.fillText(`最终结果：${shortLabel}`, centerProj.x, centerProj.y - innerR - 10);
    };

    items.forEach((it) => {
      if (!centerDrawn && it.depth > 0) {
        drawCenter();
        centerDrawn = true;
      }
      const { node, s0, s1, sb, pull } = it;
      const isHover = state.hoverNodeKey === node.key || state.dragNodeKey === node.key;
      const alpha = Math.max(0.32, Math.min(1, 0.65 + it.depth * 0.25));
      const color = node.entity === "env" ? "#2563eb" : "#7c3aed";

      // Tension filament from bead -> Center Core
      ctx.beginPath();
      ctx.moveTo(sb.x, sb.y);
      ctx.lineTo(centerProj.x, centerProj.y);
      ctx.strokeStyle = node.entity === "env" ? `rgba(37, 99, 235, ${0.18 + pull * 0.35})` : `rgba(124, 58, 237, ${0.18 + pull * 0.35})`;
      ctx.lineWidth = 1 + pull * 1.8;
      ctx.setLineDash([4, 3]);
      ctx.stroke();
      ctx.setLineDash([]);

      // Crisp main 3D strut line (Image #1 style)
      ctx.beginPath();
      ctx.moveTo(s0.x, s0.y);
      ctx.lineTo(s1.x, s1.y);
      ctx.strokeStyle = isHover ? color : `rgba(24, 24, 27, ${alpha})`;
      ctx.lineWidth = isHover ? 3.2 : 2.1 * sb.persp;
      ctx.lineCap = "round";
      ctx.stroke();

      // Hollow endpoint circles o --- o (Image #1 style)
      [s0, s1].forEach((pt) => {
        ctx.beginPath();
        ctx.arc(pt.x, pt.y, isHover ? 4.5 : 3.5, 0, Math.PI * 2);
        ctx.fillStyle = "#ffffff";
        ctx.fill();
        ctx.lineWidth = 1.6;
        ctx.strokeStyle = color;
        ctx.stroke();
      });

      // Live sliding bead ●
      const beadR = (isHover ? 8.5 : 6.8) * Math.max(0.85, sb.persp);
      ctx.beginPath();
      ctx.arc(sb.x, sb.y, beadR, 0, Math.PI * 2);
      ctx.fillStyle = color;
      ctx.fill();
      ctx.lineWidth = 2;
      ctx.strokeStyle = "#ffffff";
      ctx.stroke();

      // Clean readable label near bead/p1
      ctx.font = `${isHover ? "700" : "600"} 12px "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif`;
      ctx.textAlign = "left";
      ctx.fillStyle = isHover ? color : `rgba(17, 24, 39, ${Math.max(0.58, alpha)})`;
      ctx.fillText(`${node.label} ${formatNodeVal(node, state.values[node.key])}`, sb.x + beadR + 5, sb.y + 4);
    });

    if (!centerDrawn) drawCenter();

    requestAnimationFrame(draw3DCage);
  }

  function setupCanvasInteraction() {
    const canvas = $("cageCanvas");

    const getPos = (e) => {
      const rect = canvas.getBoundingClientRect();
      return { x: e.clientX - rect.left, y: e.clientY - rect.top };
    };

    const findHitBead = (pos) => {
      let best = null;
      let bestDist = 18;
      // Iterate reverse depth so front beads win
      for (let i = state.projectedNodes.length - 1; i >= 0; i--) {
        const it = state.projectedNodes[i];
        const dx = pos.x - it.sb.x;
        const dy = pos.y - it.sb.y;
        const d = Math.hypot(dx, dy);
        if (d < bestDist) {
          bestDist = d;
          best = it.node;
        }
      }
      return best;
    };

    canvas.addEventListener("pointerdown", (e) => {
      const pos = getPos(e);
      state.lastPointer = pos;
      const hit = findHitBead(pos);
      if (hit) {
        state.draggingMode = "bead";
        state.dragNodeKey = hit.key;
      } else {
        state.draggingMode = "rotate";
      }
      canvas.classList.add("is-dragging");
      canvas.setPointerCapture(e.pointerId);
    });

    canvas.addEventListener("pointermove", (e) => {
      const pos = getPos(e);
      if (!state.draggingMode) {
        const hit = findHitBead(pos);
        state.hoverNodeKey = hit ? hit.key : null;
        canvas.classList.toggle("is-bead-hover", Boolean(hit));
        return;
      }

      if (state.draggingMode === "rotate") {
        const dx = pos.x - state.lastPointer.x;
        const dy = pos.y - state.lastPointer.y;
        state.yaw += dx * 0.008;
        state.pitch = Math.max(-1.25, Math.min(1.25, state.pitch + dy * 0.008));
        state.lastPointer = pos;
      } else if (state.draggingMode === "bead" && state.dragNodeKey) {
        const item = state.projectedNodes.find((x) => x.node.key === state.dragNodeKey);
        if (!item) return;
        const vx = item.s1.x - item.s0.x;
        const vy = item.s1.y - item.s0.y;
        const len2 = vx * vx + vy * vy;
        if (len2 > 1e-3) {
          const tRaw = ((pos.x - item.s0.x) * vx + (pos.y - item.s0.y) * vy) / len2;
          const t = Math.max(0, Math.min(1, tRaw));
          const n = item.node;
          const rawVal = n.min + t * (n.max - n.min);
          const stepped = Math.round(rawVal / n.step) * n.step;
          state.values[n.key] = Math.max(n.min, Math.min(n.max, Number(stepped.toFixed(3))));
          syncSlidersFromValues();
          scheduleRun();
        }
      }
    });

    const endDrag = () => {
      state.draggingMode = null;
      state.dragNodeKey = null;
      canvas.classList.remove("is-dragging");
    };
    canvas.addEventListener("pointerup", endDrag);
    canvas.addEventListener("pointercancel", endDrag);
  }

  // --- Secondary Tab: Empirical Validation ---
  function renderEmpSliders() {
    $("empSliders").innerHTML = EMP_SLIDERS.map(
      ([k, lbl, mn, mx, st, dec]) => `
      <div class="node-slider">
        <div class="node-slider-head">
          <label for="emp_${k}">${esc(lbl)}</label>
          <span class="node-slider-val" id="empval_${k}">${mn}</span>
        </div>
        <input id="emp_${k}" type="range" min="${mn}" max="${mx}" step="${st}" value="${mn}" />
      </div>`
    ).join("");

    EMP_SLIDERS.forEach(([k, , , , , dec]) => {
      const el = $(`emp_${k}`);
      el.addEventListener("input", () => {
        const v = Number(el.value);
        $(`empval_${k}`).textContent = dec > 0 ? v.toFixed(dec) : String(Math.round(v));
      });
    });
  }

  function loadFittedForSelected() {
    const ds = $("selDataset").value;
    const fp = ((state.fitted || {})[ds] || {}).fitted_params;
    if (!fp) return;
    EMP_SLIDERS.forEach(([k, , , , , dec]) => {
      if (fp[k] !== undefined) {
        const v = Number(fp[k]);
        $(`emp_${k}`).value = v;
        $(`empval_${k}`).textContent = dec > 0 ? v.toFixed(dec) : String(Math.round(v));
      }
    });
  }

  function drawOverlayChart(svgId, labels, empVals, simVals, unitSuffix, yMinOv = null, yMaxOv = null) {
    const svg = $(svgId);
    const W = 360, H = 220, padL = 44, padR = 16, padT = 18, padB = 34;
    const plotW = W - padL - padR, plotH = H - padT - padB;
    const all = [...empVals, ...simVals];
    let minV = yMinOv !== null ? yMinOv : Math.min(...all);
    let maxV = yMaxOv !== null ? yMaxOv : Math.max(...all);
    if (maxV - minV < 1e-6) { maxV += 1; minV -= 1; }
    else if (yMinOv === null) { const p = (maxV - minV) * 0.15; minV -= p; maxV += p; }

    const toX = (i) => padL + (i / Math.max(1, labels.length - 1)) * plotW;
    const toY = (v) => padT + (1 - (v - minV) / (maxV - minV)) * plotH;

    let grid = "";
    for (let k = 0; k <= 3; k++) {
      const frac = k / 3;
      const val = minV + (maxV - minV) * (1 - frac);
      const y = padT + frac * plotH;
      grid += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="#e5e7eb" />`;
      const txt = unitSuffix === "" ? val.toFixed(2) : Math.round(val) + unitSuffix;
      grid += `<text x="${padL - 6}" y="${y + 4}" text-anchor="end" font-size="10" fill="#6b7280" font-family="var(--font-mono)">${txt}</text>`;
    }
    const xTicks = labels.map((lb, i) => `<text x="${toX(i)}" y="${H - 10}" text-anchor="middle" font-size="10" fill="#6b7280" font-family="var(--font-mono)">${esc(lb)}</text>`).join("");
    const pathFor = (vals) => vals.map((v, i) => `${i === 0 ? "M" : "L"}${toX(i).toFixed(1)},${toY(v).toFixed(1)}`).join(" ");
    const dotsFor = (vals, c) => vals.map((v, i) => `<circle cx="${toX(i).toFixed(1)}" cy="${toY(v).toFixed(1)}" r="4" fill="${c}" stroke="#fff" stroke-width="1.5" />`).join("");

    svg.innerHTML = `${grid}${xTicks}<path d="${pathFor(empVals)}" fill="none" stroke="#2563eb" stroke-width="2.2" stroke-dasharray="5 3" /><path d="${pathFor(simVals)}" fill="none" stroke="#b45309" stroke-width="2.5" />${dotsFor(empVals, "#2563eb")}${dotsFor(simVals, "#b45309")}`;
  }

  async function runEmpiricalBatch() {
    const ds = $("selDataset").value;
    const dmc_params = {};
    EMP_SLIDERS.forEach(([k]) => {
      dmc_params[k] = Number($(`emp_${k}`).value);
    });
    $("empWeightedRmse").dataset.loaded = "1";
    const res = await apiPost("/api/batch", { dataset: ds, n_trials: 1500, seed: 2026, dmc_params });
    const ev = res.evaluation;
    $("empWeightedRmse").textContent = `${ev.dmc_weighted_rmse_ms} ms`;
    $("empRtRmse").textContent = `${ev.rt_quantile_rmse_ms} ms`;
    $("empCafRmse").textContent = ev.caf_rmse.toFixed(4);
    $("empDeltaRmse").textContent = `${ev.delta_plot_rmse_ms} ms`;
    drawOverlayChart("svgDelta", ["Q10", "Q30", "Q50", "Q70", "Q90"], ev.obs_delta_ms, ev.sim_delta_ms, "ms");
    drawOverlayChart("svgCaf", ["Bin1", "Bin2", "Bin3", "Bin4", "Bin5"], ev.obs_caf_incomp, ev.sim_caf_incomp, "", 0.65, 1.0);
    drawOverlayChart("svgQuant", ["Q10", "Q30", "Q50", "Q70", "Q90"], ev.obs_quantiles_incomp, ev.sim_quantiles_incomp, "ms");
  }

  function setupUiControls() {
    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const t = btn.dataset.tab;
        document.querySelectorAll(".tab-btn").forEach((b) => b.classList.toggle("is-active", b === btn));
        document.querySelectorAll(".view-panel").forEach((p) => p.classList.toggle("is-active", p.id === `tab-${t}`));
        if (t === "empirical" && !$("empWeightedRmse").dataset.loaded) {
          loadFittedForSelected();
          runEmpiricalBatch();
        }
      });
    });

    $("btnAutoSpin").addEventListener("click", () => {
      state.autoSpin = !state.autoSpin;
      $("btnAutoSpin").textContent = `自动缓转：${state.autoSpin ? "开" : "关"}`;
    });
    $("btnResetView").addEventListener("click", () => {
      state.yaw = 0.42;
      state.pitch = 0.24;
    });
    $("btnResample").addEventListener("click", () => {
      state.seed = Math.floor(Math.random() * 100000) + 1;
      runPipeline();
    });

    $("btnTogglePrompt").addEventListener("click", () => {
      const wrap = $("promptWrap");
      const open = wrap.style.display === "none";
      wrap.style.display = open ? "block" : "none";
      $("promptArrow").textContent = open ? "收起" : "展开";
    });
    $("btnCopyDir").addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText($("outDirectives").textContent || "");
        $("btnCopyDir").textContent = "已复制";
        setTimeout(() => ($("btnCopyDir").textContent = "复制"), 1200);
      } catch {
        $("btnCopyDir").textContent = "请手动复制";
      }
    });

    $("selDataset").addEventListener("change", () => {
      loadFittedForSelected();
      runEmpiricalBatch();
    });
    $("btnLoadFitted").addEventListener("click", () => {
      loadFittedForSelected();
      runEmpiricalBatch();
    });
    $("btnRunBatch").addEventListener("click", runEmpiricalBatch);
  }

  async function init() {
    NODES.forEach((n) => (state.values[n.key] = n.min));
    renderSideSliders();
    renderEmpSliders();
    setupUiControls();
    setupCanvasInteraction();
    requestAnimationFrame(draw3DCage);

    try {
      const boot = await apiGet("/api/bootstrap");
      state.presets = boot.presets || [];
      state.empirical = boot.empirical || {};
      state.fitted = boot.fitted || {};
      if (state.presets.length) {
        const def = state.presets.find((p) => p.id === "gynophobic_break") || state.presets[0];
        selectPreset(def.id);
      }
    } catch (err) {
      $("verdictSurface").textContent = `初始化失败：${err.message}`;
    }
  }

  init();
})();
