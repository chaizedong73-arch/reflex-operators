"""Unit tests for the sub-500ms pre-conscious human reflex operator pipeline."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from reflex_ops import (  # noqa: E402
    DMCParams,
    build_default_pipeline,
    simulate_condition_batch,
    trace_to_prompt_directives,
)
from reflex_ops.models import StimulusEvent  # noqa: E402
from reflex_ops.scenarios import (  # noqa: E402
    make_capability_split_agents,
    make_carryover_collision_scenario,
    make_gynophobic_speaker_scenario,
)


class TestReflexOperators(unittest.TestCase):
    def setUp(self) -> None:
        self.pipe = build_default_pipeline()

    def test_all_pulses_strictly_bounded_within_window(self) -> None:
        agent, _, break_ev = make_gynophobic_speaker_scenario()
        trace = self.pipe.run(agent, break_ev)
        self.assertTrue(trace.pulses)
        self.assertTrue(all(0 <= p.t_ms <= 500 for p in trace.pulses))

    def test_safe_script_vs_unexpected_break_triggers_hidden_collision(self) -> None:
        agent, safe_ev, break_ev = make_gynophobic_speaker_scenario()
        safe_trace = self.pipe.run(agent, safe_ev)
        break_trace = self.pipe.run(agent, break_ev)

        # Safe 5m routine should stay calm with minimal surge
        self.assertEqual(safe_trace.triggered_arcs, [])
        self.assertLess(safe_trace.peak_internal_surge, 0.2)

        # Unexpected movement triggers reflex surge, yet auto-mask flattens surface while leaking micro-glitches
        self.assertIn("异性预期外近身警报", break_trace.triggered_arcs)
        self.assertGreater(break_trace.peak_internal_surge, 0.6)
        self.assertLess(break_trace.surface_disturbance, 0.35)
        self.assertGreater(break_trace.collision_intensity, 0.4)
        self.assertTrue(len(break_trace.micro_leakages) >= 2)
        self.assertLess(break_trace.conscious_awareness, 0.55)

    def test_compressed_150ms_window_bypasses_mask_suppression(self) -> None:
        agent, _, break_ev = make_gynophobic_speaker_scenario()
        blitz = StimulusEvent(
            label="150ms sudden grab",
            features=break_ev.features,
            prediction_error=0.95,
            social_exposure=0.9,
            window_ms=150,
        )
        trace = self.pipe.run(agent, blitz)
        self.assertTrue(all(p.t_ms <= 150 for p in trace.pulses))
        self.assertGreater(trace.surface_disturbance, 0.6)
        self.assertEqual(trace.collision_intensity, 0.0)

    def test_capability_split_embodied_vs_late_leverage(self) -> None:
        agents, pressure_ev = make_capability_split_agents()
        weak, new_card, veteran = [self.pipe.run(a, pressure_ev) for a in agents]

        # Embodied veteran raises firing threshold and stays calm
        self.assertLess(veteran.peak_internal_surge, weak.peak_internal_surge)
        self.assertLess(veteran.next_body.heart_rate_bpm, weak.next_body.heart_rate_bpm)

        # Newly acquired leverage CANNOT stop early somatic ignition (~135ms), only lowers post-stabilization dread
        self.assertEqual(new_card.triggered_arcs, weak.triggered_arcs)
        self.assertGreater(new_card.next_emotion.ease, weak.next_emotion.ease)
        self.assertLess(new_card.next_emotion.dread, weak.next_emotion.dread)

    def test_emotional_carryover_lowers_reflex_threshold(self) -> None:
        calm, bruised, bump = make_carryover_collision_scenario()
        calm_tr = self.pipe.run(calm, bump)
        bruised_tr = self.pipe.run(bruised, bump)

        self.assertGreater(bruised_tr.peak_internal_surge, calm_tr.peak_internal_surge)
        self.assertGreater(bruised_tr.next_emotion.irritability, calm_tr.next_emotion.irritability)

    def test_prompt_directives_block_metacognitive_narration(self) -> None:
        agent, _, break_ev = make_gynophobic_speaker_scenario()
        trace = self.pipe.run(agent, break_ev)
        directives = trace_to_prompt_directives(trace)
        self.assertIn("潜意识反射结算", directives)
        self.assertIn("不可控微泄露", directives)
        self.assertIn("500ms 终点表层余味", directives)

    def test_empirical_dmc_delta_plot_directions_and_fast_caf_dip(self) -> None:
        # Flanker-like sustained pulse (tau=79ms) -> positive-going delta plot (Q90 > Q10)
        flanker_p = DMCParams(amp=11.0, tau_ms=79.0, drift_c=0.54, boundary=57.0, sigma=4.0, t_nd_mean=300.0, t_nd_sd=19.5, early_ctrl_ratio=0.72, mask_ramp_ms=65.0)
        flanker_sim = simulate_condition_batch(flanker_p, n_trials_per_cond=1200, seed=7)
        self.assertGreater(flanker_sim["delta_plot_ms"][-1], flanker_sim["delta_plot_ms"][0])
        caf_f = flanker_sim["by_condition"]["incomp"]["caf_5bins_fast_to_slow"]
        self.assertLess(caf_f[0], caf_f[-1])

        # Simon-like fast-decaying pulse (tau=38ms) -> negative-going delta plot tail (Q90 < Q30)
        simon_p = DMCParams(amp=15.2, tau_ms=38.0, drift_c=0.54, boundary=58.0, sigma=4.2, t_nd_mean=290.0, t_nd_sd=23.5, early_ctrl_ratio=0.78, mask_ramp_ms=95.0)
        simon_sim = simulate_condition_batch(simon_p, n_trials_per_cond=1200, seed=7)
        self.assertLess(simon_sim["delta_plot_ms"][-1], simon_sim["delta_plot_ms"][1])
        caf_s = simon_sim["by_condition"]["incomp"]["caf_5bins_fast_to_slow"]
        self.assertLess(caf_s[0], caf_s[-1])

    def test_pipeline_populates_calibrated_trial_rt_and_dmc_params(self) -> None:
        agent, _, break_ev = make_gynophobic_speaker_scenario()
        trace = self.pipe.run(agent, break_ev, seed=123)
        self.assertIsNotNone(trace.trial_rt_ms)
        self.assertGreater(trace.trial_rt_ms, 200.0)
        self.assertEqual(trace.dmc_params.get("late_onset_ms"), 255.0)

    def test_web_server_http_endpoints(self) -> None:
        import json
        import threading
        import urllib.request
        from http.server import ThreadingHTTPServer

        if str(ROOT) not in sys.path:
            sys.path.insert(0, str(ROOT))
        import web_server  # noqa: E402

        srv = ThreadingHTTPServer(("127.0.0.1", 0), web_server.ReflexHandler)
        port = srv.server_address[1]
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        try:
            base = f"http://127.0.0.1:{port}"
            html = urllib.request.urlopen(base + "/", timeout=5).read().decode("utf-8")
            self.assertIn("cageCanvas", html)
            self.assertIn("0.5秒反应力场", html)

            boot = json.loads(urllib.request.urlopen(base + "/api/bootstrap", timeout=5).read().decode("utf-8"))
            self.assertTrue(boot["ok"])
            self.assertGreaterEqual(len(boot["presets"]), 6)

            req_run = urllib.request.Request(
                base + "/api/run",
                data=json.dumps(boot["presets"][1]["params"]).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            run_res = json.loads(urllib.request.urlopen(req_run, timeout=5).read().decode("utf-8"))
            self.assertTrue(run_res["ok"])
            self.assertIn("directives", run_res)

            req_batch = urllib.request.Request(
                base + "/api/batch",
                data=json.dumps({"dataset": "ulrich2015_flanker", "n_trials": 300, "seed": 7}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            batch_res = json.loads(urllib.request.urlopen(req_batch, timeout=10).read().decode("utf-8"))
            self.assertTrue(batch_res["ok"])
            self.assertIn("dmc_weighted_rmse_ms", batch_res["evaluation"])
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    unittest.main()
