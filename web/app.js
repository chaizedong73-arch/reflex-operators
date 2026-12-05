import * as THREE from "three";
import { OrbitControls } from "/vendor/three/OrbitControls.js";
import { RoomEnvironment } from "/vendor/three/RoomEnvironment.js";

(() => {
  "use strict";

  const $ = (id) => document.getElementById(id);

  // --- Symmetric Dual Tensegrity Geometry Helpers ---
  // Outer C4 chiral tensegrity cage (4 Environment struts) + Inner C5 chiral basket (5 Self struts)
  function buildTensegrityStruts(count, radius, halfHeight, twistDeg, eulerXYZ) {
    const euler = new THREE.Euler(eulerXYZ[0], eulerXYZ[1], eulerXYZ[2], "XYZ");
    const q = new THREE.Quaternion().setFromEuler(euler);
    const twist = (twistDeg * Math.PI) / 180;
    const struts = [];

    for (let i = 0; i < count; i++) {
      const a0 = (i / count) * Math.PI * 2;
      const a1 = a0 + twist;
      const p0 = new THREE.Vector3(
        radius * Math.cos(a0),
        -halfHeight,
        radius * Math.sin(a0)
      ).applyQuaternion(q);
      const p1 = new THREE.Vector3(
        radius * Math.cos(a1),
        halfHeight,
        radius * Math.sin(a1)
      ).applyQuaternion(q);
      struts.push({ p0, p1 });
    }

    // Build triangulated tension cable pairs (top loop, bottom loop, helical tendons)
    const cables = [];
    for (let i = 0; i < count; i++) {
      const next = (i + 1) % count;
      const prev = (i - 1 + count) % count;
      cables.push([struts[i].p0, struts[next].p0]);
      cables.push([struts[i].p1, struts[next].p1]);
      cables.push([struts[i].p0, struts[next].p1]);
      cables.push([struts[i].p0, struts[prev].p1]);
    }
    return { struts, cables };
  }

  const ENV_SHELL = buildTensegrityStruts(4, 2.38, 1.54, 114, [0.34, 0.22, -0.26]);
  const SELF_SHELL = buildTensegrityStruts(5, 1.58, 1.04, 118, [-0.52, -0.35, 0.42]);

  const NODES = [
    // --- Environment (4 symmetrical outer tensegrity struts) ---
    {
      key: "cue_match",
      entity: "env",
      label: "线索撞线",
      min: 0,
      max: 1,
      step: 0.02,
      p0: ENV_SHELL.struts[0].p0,
      p1: ENV_SHELL.struts[0].p1,
    },
    {
      key: "prediction_error",
      entity: "env",
      label: "预期外程度",
      min: 0,
      max: 1,
      step: 0.02,
      p0: ENV_SHELL.struts[1].p0,
      p1: ENV_SHELL.struts[1].p1,
    },
    {
      key: "social_exposure",
      entity: "env",
      label: "旁人注视压力",
      min: 0,
      max: 1,
      step: 0.02,
      p0: ENV_SHELL.struts[2].p0,
      p1: ENV_SHELL.struts[2].p1,
    },
    {
      key: "window_ms",
      entity: "env",
      label: "反应时间余量",
      min: 80,
      max: 500,
      step: 10,
      unit: "ms",
      p0: ENV_SHELL.struts[3].p0,
      p1: ENV_SHELL.struts[3].p1,
    },

    // --- Self (5 symmetrical inner pentagonal tensegrity struts) ---
    {
      key: "arc_sensitivity",
      entity: "self",
      label: "旧伤条件反射",
      min: 0,
      max: 1,
      step: 0.02,
      p0: SELF_SHELL.struts[0].p0,
      p1: SELF_SHELL.struts[0].p1,
    },
    {
      key: "carryover_mood",
      entity: "self",
      label: "前序情绪余波",
      min: 0,
      max: 1,
      step: 0.02,
      p0: SELF_SHELL.struts[1].p0,
      p1: SELF_SHELL.struts[1].p1,
    },
    {
      key: "embodied_skill",
      entity: "self",
      label: "肌肉级硬实力",
      min: 0,
      max: 1,
      step: 0.02,
      p0: SELF_SHELL.struts[2].p0,
      p1: SELF_SHELL.struts[2].p1,
    },
    {
      key: "external_leverage",
      entity: "self",
      label: "身外底牌资源",
      min: 0,
      max: 1,
      step: 0.02,
      p0: SELF_SHELL.struts[3].p0,
      p1: SELF_SHELL.struts[3].p1,
    },
    {
      key: "suppression_gain",
      entity: "self",
      label: "面具压制习惯",
      min: 0,
      max: 1,
      step: 0.02,
      p0: SELF_SHELL.struts[4].p0,
      p1: SELF_SHELL.struts[4].p1,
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

    autoSpin: true,
    showLabels: true,
    hoverNodeKey: null,
    dragNodeKey: null,
    coreMode: "mask", // 'calm' | 'mask' | 'slip'
    filamentsDirty: true,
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

  function computePullWeight(node) {
    const v = nodeNormalized(node);
    const tr = state.latestTrace;
    if (!tr) return 0.25 + v * 0.45;
    if (node.entity === "env") return 0.2 + v * 0.72;
    if (node.key === "suppression_gain") return 0.2 + tr.collision_intensity * 0.78;
    if (node.key === "arc_sensitivity") return 0.2 + tr.reflex_peak * 0.75;
    return 0.18 + v * 0.65;
  }

  // --- Side Sliders & Active Sync ---
  function setActiveNode(key) {
    state.hoverNodeKey = key;
    document.querySelectorAll(".node-slider").forEach((el) => {
      el.classList.toggle("is-active", el.dataset.key === key);
    });
    document.querySelectorAll(".node-tag").forEach((el) => {
      el.classList.toggle("is-active", el.dataset.key === key);
    });
  }

  function renderSideSliders() {
    const buildHtml = (list) =>
      list
        .map(
          (n) => `
          <div class="node-slider" data-key="${n.key}">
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
      const row = document.querySelector(`.node-slider[data-key="${n.key}"]`);
      const el = $(`sl_${n.key}`);
      el.addEventListener("input", () => {
        state.values[n.key] = Number(el.value);
        $(`val_${n.key}`).textContent = formatNodeVal(n, state.values[n.key]);
        state.filamentsDirty = true;
        scheduleRun();
      });
      row.addEventListener("pointerenter", () => setActiveNode(n.key));
      row.addEventListener("pointerleave", () => {
        if (!state.dragNodeKey) setActiveNode(null);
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
      const tagVal = document.querySelector(`.node-tag[data-key="${n.key}"] .node-tag-val`);
      if (tagVal) tagVal.textContent = formatNodeVal(n, state.values[n.key]);
    });
    state.filamentsDirty = true;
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
      state.filamentsDirty = true;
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
    const coreDot = $("legendCoreDot");
    if (tr.window_ms < 240 || tr.reflex_slip) {
      state.coreMode = "slip";
      badge.className = "verdict-badge is-slip";
      badge.textContent = tr.window_ms < 240 ? "来不及压制·惊跳直出" : "冲动越界滑脱";
      coreDot.style.background = "var(--core-slip)";
    } else if (tr.peak_internal_surge >= 0.45 && tr.collision_intensity >= 0.3) {
      state.coreMode = "mask";
      badge.className = "verdict-badge is-mask";
      badge.textContent = "表面压平·内部对撞";
      coreDot.style.background = "var(--core-mask)";
    } else if (tr.peak_internal_surge >= 0.45) {
      state.coreMode = "mask";
      badge.className = "verdict-badge is-mask";
      badge.textContent = "明显波澜";
      coreDot.style.background = "var(--core-mask)";
    } else {
      state.coreMode = "calm";
      badge.className = "verdict-badge is-calm";
      badge.textContent = "稳态未破防";
      coreDot.style.background = "var(--core-calm)";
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

  // --- Three.js PBR Museum-Grade Dual Tensegrity Sculpture ---
  function init3DStage() {
    const canvas = $("cageCanvas");
    const container = $("stageContainer");
    const labelsLayer = $("stageLabels");

    const renderer = new THREE.WebGLRenderer({
      canvas,
      antialias: true,
      alpha: true,
      powerPreference: "high-performance",
    });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.05;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;

    const scene = new THREE.Scene();

    // Softbox architectural studio reflections without external HDR files
    const pmrem = new THREE.PMREMGenerator(renderer);
    const roomEnv = new RoomEnvironment(renderer);
    scene.environment = pmrem.fromScene(roomEnv, 0.04).texture;
    roomEnv.dispose();
    pmrem.dispose();

    const camera = new THREE.PerspectiveCamera(36, 1, 0.1, 100);
    camera.position.set(0.3, 1.55, 7.9);

    const controls = new OrbitControls(camera, canvas);
    controls.enableDamping = true;
    controls.dampingFactor = 0.055;
    controls.enablePan = false;
    controls.minDistance = 4.6;
    controls.maxDistance = 12.5;
    controls.target.set(0, -0.08, 0);

    // Studio key + cool fill + rim lighting
    scene.add(new THREE.AmbientLight(0xffffff, 0.48));

    const keyLight = new THREE.DirectionalLight(0xffffff, 1.45);
    keyLight.position.set(4.8, 8.5, 5.5);
    keyLight.castShadow = true;
    keyLight.shadow.mapSize.set(2048, 2048);
    keyLight.shadow.camera.near = 1;
    keyLight.shadow.camera.far = 24;
    const d = 4.5;
    keyLight.shadow.camera.left = -d;
    keyLight.shadow.camera.right = d;
    keyLight.shadow.camera.top = d;
    keyLight.shadow.camera.bottom = -d;
    keyLight.shadow.bias = -0.0004;
    scene.add(keyLight);

    const fillLight = new THREE.DirectionalLight(0xdbeafe, 0.52);
    fillLight.position.set(-6.0, 1.5, -4.5);
    scene.add(fillLight);

    const rimLight = new THREE.DirectionalLight(0xf3e8ff, 0.35);
    rimLight.position.set(0, -3.5, -5.0);
    scene.add(rimLight);

    // Subtle gallery pedestal shadow floor + faint architectural ring marks
    const floor = new THREE.Mesh(
      new THREE.PlaneGeometry(30, 30),
      new THREE.ShadowMaterial({ opacity: 0.06 })
    );
    floor.rotation.x = -Math.PI / 2;
    floor.position.y = -2.85;
    floor.receiveShadow = true;
    scene.add(floor);

    const floorRingMat = new THREE.MeshBasicMaterial({
      color: 0x94a3b8,
      transparent: true,
      opacity: 0.16,
      side: THREE.DoubleSide,
    });
    [1.45, 2.55].forEach((r) => {
      const ring = new THREE.Mesh(new THREE.RingGeometry(r, r + 0.012, 96), floorRingMat);
      ring.rotation.x = -Math.PI / 2;
      ring.position.y = -2.845;
      scene.add(ring);
    });

    // Main Sculpture Root
    const sculpture = new THREE.Group();
    scene.add(sculpture);

    // Hairline Tensegrity Tension Cables (connecting strut terminals into geometric diamond envelopes)
    const addTensionCables = (cables, colorHex, opacity) => {
      const pts = [];
      cables.forEach(([a, b]) => {
        pts.push(a.x, a.y, a.z, b.x, b.y, b.z);
      });
      const geo = new THREE.BufferGeometry();
      geo.setAttribute("position", new THREE.Float32BufferAttribute(pts, 3));
      const mat = new THREE.LineBasicMaterial({
        color: colorHex,
        transparent: true,
        opacity,
      });
      sculpture.add(new THREE.LineSegments(geo, mat));
    };

    addTensionCables(ENV_SHELL.cables, 0x94a3b8, 0.32);
    addTensionCables(SELF_SHELL.cables, 0xa78bfa, 0.24);

    // Center Result Core: Optical PBR Glass Orb + Glowing Sculpted Nucleus + Dual Armillary Gimbal Rings
    const coreGroup = new THREE.Group();
    sculpture.add(coreGroup);

    const glassOrb = new THREE.Mesh(
      new THREE.SphereGeometry(0.46, 48, 48),
      new THREE.MeshPhysicalMaterial({
        color: 0xffffff,
        metalness: 0.0,
        roughness: 0.05,
        transmission: 0.92,
        thickness: 1.05,
        ior: 1.48,
        clearcoat: 1.0,
        clearcoatRoughness: 0.04,
        transparent: true,
        opacity: 1.0,
      })
    );
    glassOrb.castShadow = true;
    coreGroup.add(glassOrb);

    const nucleusMat = new THREE.MeshStandardMaterial({
      color: 0xd97706,
      emissive: 0xd97706,
      emissiveIntensity: 0.55,
      roughness: 0.25,
      metalness: 0.2,
    });
    const nucleus = new THREE.Mesh(new THREE.IcosahedronGeometry(0.20, 2), nucleusMat);
    coreGroup.add(nucleus);

    const coreHaloMat = new THREE.MeshBasicMaterial({
      color: 0xd97706,
      transparent: true,
      opacity: 0.16,
      depthWrite: false,
    });
    const coreHalo = new THREE.Mesh(new THREE.SphereGeometry(0.32, 32, 32), coreHaloMat);
    coreGroup.add(coreHalo);

    const gimbalMat = new THREE.MeshStandardMaterial({
      color: 0x64748b,
      metalness: 0.82,
      roughness: 0.22,
    });
    const gimbalOuter = new THREE.Mesh(new THREE.TorusGeometry(0.64, 0.0045, 12, 96), gimbalMat);
    gimbalOuter.rotation.set(0.45, 0.2, 0.1);
    coreGroup.add(gimbalOuter);

    const gimbalInner = new THREE.Mesh(new THREE.TorusGeometry(0.55, 0.004, 12, 96), gimbalMat);
    gimbalInner.rotation.set(-0.6, 0.5, 0.35);
    coreGroup.add(gimbalInner);

    // Build 9 Interactive Tensegrity Struts + Terminal Rings ○ + Ceramic Beads ● + Curved Filaments
    const rodMatEnv = new THREE.MeshStandardMaterial({
      color: 0x334155,
      metalness: 0.7,
      roughness: 0.26,
    });
    const rodMatSelf = new THREE.MeshStandardMaterial({
      color: 0x475569,
      metalness: 0.62,
      roughness: 0.32,
    });
    const tipRingMatEnv = new THREE.MeshStandardMaterial({
      color: 0x2563eb,
      metalness: 0.45,
      roughness: 0.3,
    });
    const tipRingMatSelf = new THREE.MeshStandardMaterial({
      color: 0x7c3aed,
      metalness: 0.45,
      roughness: 0.3,
    });

    const tipRingGeo = new THREE.TorusGeometry(0.062, 0.013, 14, 32);
    const beadGeo = new THREE.SphereGeometry(0.092, 32, 32);
    const haloRingGeo = new THREE.TorusGeometry(0.135, 0.01, 12, 36);
    const upVec = new THREE.Vector3(0, 1, 0);

    const nodeRig = {};
    const interactiveTargets = [];
    const billboardRings = [];

    labelsLayer.innerHTML = NODES.map(
      (n) => `
      <div class="node-tag is-${n.entity}" data-key="${n.key}">
        <span class="node-tag-dot"></span>
        <span>${esc(n.label)}</span>
        <span class="node-tag-val">--</span>
      </div>`
    ).join("");

    NODES.forEach((n) => {
      const isEnv = n.entity === "env";
      const diff = new THREE.Vector3().subVectors(n.p1, n.p0);
      const len = diff.length();
      const mid = new THREE.Vector3().addVectors(n.p0, n.p1).multiplyScalar(0.5);
      const dir = diff.clone().normalize();

      // Cylindrical metallic strut
      const rodGeo = new THREE.CylinderGeometry(isEnv ? 0.021 : 0.018, isEnv ? 0.021 : 0.018, len, 20);
      const rodMat = (isEnv ? rodMatEnv : rodMatSelf).clone();
      const rod = new THREE.Mesh(rodGeo, rodMat);
      rod.position.copy(mid);
      rod.quaternion.setFromUnitVectors(upVec, dir);
      rod.castShadow = true;
      rod.userData.nodeKey = n.key;
      sculpture.add(rod);
      interactiveTargets.push(rod);

      // Hollow ring terminals ○ at p0 and p1
      const tipMat = (isEnv ? tipRingMatEnv : tipRingMatSelf).clone();
      [n.p0, n.p1].forEach((pt) => {
        const ring = new THREE.Mesh(tipRingGeo, tipMat);
        ring.position.copy(pt);
        sculpture.add(ring);
        billboardRings.push(ring);
      });

      // Sliding glossy ceramic bead ●
      const beadMat = new THREE.MeshPhysicalMaterial({
        color: isEnv ? 0x2563eb : 0x7c3aed,
        emissive: isEnv ? 0x1d4ed8 : 0x6d28d9,
        emissiveIntensity: 0.08,
        metalness: 0.08,
        roughness: 0.14,
        clearcoat: 1.0,
        clearcoatRoughness: 0.06,
      });
      const bead = new THREE.Mesh(beadGeo, beadMat);
      bead.castShadow = true;
      bead.userData.nodeKey = n.key;
      sculpture.add(bead);
      interactiveTargets.push(bead);

      // Selection halo ring around active bead
      const haloMat = new THREE.MeshBasicMaterial({
        color: isEnv ? 0x2563eb : 0x7c3aed,
        transparent: true,
        opacity: 0.0,
      });
      const halo = new THREE.Mesh(haloRingGeo, haloMat);
      sculpture.add(halo);
      billboardRings.push(halo);

      // Luminous tension filament connecting bead ● to center orb (0,0,0)
      const filamentMat = new THREE.MeshStandardMaterial({
        color: isEnv ? 0x3b82f6 : 0x8b5cf6,
        emissive: isEnv ? 0x2563eb : 0x7c3aed,
        emissiveIntensity: 0.25,
        transparent: true,
        opacity: 0.55,
        roughness: 0.3,
      });
      const filamentMesh = new THREE.Mesh(new THREE.BufferGeometry(), filamentMat);
      sculpture.add(filamentMesh);

      const tagEl = labelsLayer.querySelector(`.node-tag[data-key="${n.key}"]`);
      tagEl.addEventListener("pointerenter", () => setActiveNode(n.key));
      tagEl.addEventListener("pointerleave", () => {
        if (!state.dragNodeKey) setActiveNode(null);
      });

      nodeRig[n.key] = {
        node: n,
        rod,
        rodMat,
        bead,
        beadMat,
        halo,
        haloMat,
        filamentMesh,
        filamentMat,
        tagEl,
        beadPosLocal: new THREE.Vector3(),
      };
    });

    // Update bead positions & curved 3D tension filaments cleanly
    function updateBeadsAndFilaments() {
      NODES.forEach((n) => {
        const rig = nodeRig[n.key];
        const norm = nodeNormalized(n);
        const t = 0.10 + norm * 0.80;
        rig.beadPosLocal.lerpVectors(n.p0, n.p1, t);
        rig.bead.position.copy(rig.beadPosLocal);
        rig.halo.position.copy(rig.beadPosLocal);

        const pull = computePullWeight(n);
        const radius = 0.004 + pull * 0.0085;
        const midCtrl = rig.beadPosLocal
          .clone()
          .multiplyScalar(0.5)
          .add(new THREE.Vector3(0, 0.18 * (n.entity === "env" ? 1 : -1), 0));
        const targetPos = rig.beadPosLocal.clone().normalize().multiplyScalar(0.45);
        const curve = new THREE.QuadraticBezierCurve3(rig.beadPosLocal, midCtrl, targetPos);

        rig.filamentMesh.geometry.dispose();
        rig.filamentMesh.geometry = new THREE.TubeGeometry(curve, 18, radius, 8, false);
        rig.filamentMat.opacity = 0.28 + pull * 0.55;
        rig.filamentMat.emissiveIntensity = 0.15 + pull * 0.5;
      });
      state.filamentsDirty = false;
    }

    // Raycasting for 3D bead hover & direct dragging along any 3D strut
    const raycaster = new THREE.Raycaster();
    const pointerNdc = new THREE.Vector2();
    const tmpV0 = new THREE.Vector3();
    const tmpV1 = new THREE.Vector3();

    function projectToScreen(localVec) {
      const world = localVec.clone().applyMatrix4(sculpture.matrixWorld);
      world.project(camera);
      const rect = canvas.getBoundingClientRect();
      return {
        x: (world.x * 0.5 + 0.5) * rect.width,
        y: (-world.y * 0.5 + 0.5) * rect.height,
        ndcZ: world.z,
      };
    }

    function updatePointerNdc(e) {
      const rect = canvas.getBoundingClientRect();
      pointerNdc.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      pointerNdc.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
      return { x: e.clientX - rect.left, y: e.clientY - rect.top };
    }

    canvas.addEventListener("pointerdown", (e) => {
      updatePointerNdc(e);
      raycaster.setFromCamera(pointerNdc, camera);
      const hits = raycaster.intersectObjects(interactiveTargets, false);
      if (hits.length > 0) {
        const key = hits[0].object.userData.nodeKey;
        if (key) {
          state.dragNodeKey = key;
          setActiveNode(key);
          controls.enabled = false;
          canvas.setPointerCapture(e.pointerId);
          canvas.classList.add("is-dragging");
        }
      }
    });

    canvas.addEventListener("pointermove", (e) => {
      const localXY = updatePointerNdc(e);
      if (state.dragNodeKey) {
        const n = NODES.find((x) => x.key === state.dragNodeKey);
        if (!n) return;
        sculpture.updateMatrixWorld();
        const s0 = projectToScreen(n.p0);
        const s1 = projectToScreen(n.p1);
        const vx = s1.x - s0.x;
        const vy = s1.y - s0.y;
        const len2 = vx * vx + vy * vy;
        if (len2 > 1e-2) {
          const tRaw = ((localXY.x - s0.x) * vx + (localXY.y - s0.y) * vy) / len2;
          const tClamped = Math.max(0, Math.min(1, (tRaw - 0.1) / 0.8));
          const rawVal = n.min + tClamped * (n.max - n.min);
          const stepped = Math.round(rawVal / n.step) * n.step;
          state.values[n.key] = Math.max(n.min, Math.min(n.max, Number(stepped.toFixed(3))));
          syncSlidersFromValues();
          scheduleRun();
        }
        return;
      }

      raycaster.setFromCamera(pointerNdc, camera);
      const hits = raycaster.intersectObjects(interactiveTargets, false);
      const hitKey = hits.length > 0 ? hits[0].object.userData.nodeKey : null;
      if (hitKey !== state.hoverNodeKey) {
        setActiveNode(hitKey);
      }
      canvas.classList.toggle("is-bead-hover", Boolean(hitKey));
    });

    const releaseDrag = (e) => {
      if (state.dragNodeKey) {
        state.dragNodeKey = null;
        controls.enabled = true;
        canvas.classList.remove("is-dragging");
        try {
          canvas.releasePointerCapture(e.pointerId);
        } catch {
          // ignore if not captured
        }
      }
    };
    canvas.addEventListener("pointerup", releaseDrag);
    canvas.addEventListener("pointercancel", releaseDrag);

    // Resize Observer
    function resizeRenderer() {
      const w = container.clientWidth || 720;
      const h = canvas.clientHeight || 660;
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h, false);
    }
    const ro = new ResizeObserver(resizeRenderer);
    ro.observe(container);
    resizeRenderer();

    // Animation loop
    const clock = new THREE.Clock();
    const targetCoreColor = new THREE.Color(0xd97706);

    function animate() {
      requestAnimationFrame(animate);
      const dt = Math.min(clock.getDelta(), 0.05);
      const elapsed = clock.getElapsedTime();

      if (state.autoSpin && !state.dragNodeKey) {
        sculpture.rotation.y += dt * 0.16;
      }

      if (state.filamentsDirty) {
        updateBeadsAndFilaments();
      }

      // Smoothly update Core Color & Breathing Pulse
      if (state.coreMode === "slip") targetCoreColor.setHex(0xdc2626);
      else if (state.coreMode === "calm") targetCoreColor.setHex(0x0d9488);
      else targetCoreColor.setHex(0xd97706);

      nucleusMat.color.lerp(targetCoreColor, 0.1);
      nucleusMat.emissive.lerp(targetCoreColor, 0.1);
      coreHaloMat.color.lerp(targetCoreColor, 0.1);

      const surge = state.latestTrace ? state.latestTrace.peak_internal_surge : 0.45;
      const pulse = 1.0 + Math.sin(elapsed * (2.2 + surge * 3.5)) * (0.04 + surge * 0.08);
      nucleus.scale.setScalar(pulse);
      nucleus.rotation.y += dt * 0.55;
      coreHalo.scale.setScalar(1.0 + Math.sin(elapsed * 2.0) * 0.07 + surge * 0.18);
      gimbalOuter.rotation.z += dt * (0.25 + surge * 0.4);
      gimbalInner.rotation.x -= dt * (0.3 + surge * 0.35);

      controls.update();

      // Billboard hollow ring terminals ○ & active halos cleanly to camera
      billboardRings.forEach((ring) => {
        ring.quaternion.copy(sculpture.quaternion).invert().multiply(camera.quaternion);
      });

      // Highlight hovered/dragged strut + bead
      NODES.forEach((n) => {
        const rig = nodeRig[n.key];
        const active = state.hoverNodeKey === n.key || state.dragNodeKey === n.key;
        rig.bead.scale.setScalar(active ? 1.24 : 1.0);
        rig.beadMat.emissiveIntensity = active ? 0.52 : 0.1;
        rig.haloMat.opacity = active ? 0.85 : 0.0;
        rig.rodMat.emissive.setHex(active ? (n.entity === "env" ? 0x1d4ed8 : 0x6d28d9) : 0x000000);
        rig.rodMat.emissiveIntensity = active ? 0.3 : 0.0;
      });

      renderer.render(scene, camera);

      // Sync crisp HTML micro-pills with depth-aware opacity
      if (state.showLabels) {
        sculpture.updateMatrixWorld();
        const rect = canvas.getBoundingClientRect();
        NODES.forEach((n) => {
          const rig = nodeRig[n.key];
          tmpV0.copy(rig.beadPosLocal).applyMatrix4(sculpture.matrixWorld);
          tmpV1.copy(tmpV0).project(camera);
          const sx = (tmpV1.x * 0.5 + 0.5) * rect.width;
          const sy = (-tmpV1.y * 0.5 + 0.5) * rect.height;
          const depthFactor = Math.max(0, Math.min(1, 1.0 - (tmpV1.z - 0.72) * 3.5));
          const active = state.hoverNodeKey === n.key || state.dragNodeKey === n.key;
          rig.tagEl.style.transform = `translate3d(${sx.toFixed(1)}px, ${(sy - 14).toFixed(1)}px, 0) translate(-50%, -100%)`;
          rig.tagEl.style.opacity = active ? "1" : (0.38 + depthFactor * 0.56).toFixed(2);
        });
      }
    }

    state.resetCamera = () => {
      sculpture.rotation.set(0, 0, 0);
      camera.position.set(0.3, 1.55, 7.9);
      controls.target.set(0, -0.08, 0);
      controls.update();
    };

    updateBeadsAndFilaments();
    animate();
  }

  // --- Secondary Tab: Empirical Validation ---
  function renderEmpSliders() {
    $("empSliders").innerHTML = EMP_SLIDERS.map(
      ([k, lbl, mn, mx, st]) => `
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

    svg.innerHTML = `${grid}${xTicks}<path d="${pathFor(empVals)}" fill="none" stroke="#2563eb" stroke-width="2.2" stroke-dasharray="5 3" /><path d="${pathFor(simVals)}" fill="none" stroke="#d97706" stroke-width="2.5" />${dotsFor(empVals, "#2563eb")}${dotsFor(simVals, "#d97706")}`;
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

    $("btnToggleLabels").addEventListener("click", () => {
      state.showLabels = !state.showLabels;
      $("stageLabels").classList.toggle("is-hidden", !state.showLabels);
      $("btnToggleLabels").textContent = state.showLabels ? "标注：精简" : "标注：隐藏";
    });
    $("btnAutoSpin").addEventListener("click", () => {
      state.autoSpin = !state.autoSpin;
      $("btnAutoSpin").textContent = `缓转：${state.autoSpin ? "开" : "关"}`;
    });
    $("btnResetView").addEventListener("click", () => {
      if (state.resetCamera) state.resetCamera();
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
    init3DStage();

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
