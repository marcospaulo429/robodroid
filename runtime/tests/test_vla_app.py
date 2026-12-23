"""apps/vla_g1factory e apps/release_g1 inteiros, com um servidor GR00T de mentira que fala o protocolo de verdade."""
import os
import threading
import unittest

import test_sim
from test_sim import ROOT, Sim

try:
    import msgpack
    import msgpack_numpy as mnp
    import numpy as np
    import zmq
except ImportError:
    zmq = None

INSTRUCTION = "Walk to the console and press the red button"


class FakeGr00t:
    """O bloco leva o braço direito até `arm` (o botão do simulador de mentira aperta em 0,5 rad)."""

    def __init__(self, arm):
        self.arm, self.calls, self.observations = arm, [], []
        self.sock = zmq.Context.instance().socket(zmq.REP)
        self.port = self.sock.bind_to_random_port("tcp://127.0.0.1")
        self.quit = False
        self.thread = threading.Thread(target=self.loop, daemon=True)
        self.thread.start()

    def loop(self):
        while not self.quit:
            if not self.sock.poll(50):
                continue
            req = msgpack.unpackb(self.sock.recv(), object_hook=mnp.decode, raw=False)
            self.calls.append(req["endpoint"])
            out = {}
            if req["endpoint"] == "get_action":
                self.observations.append(req["data"]["observation"])
                n = len(self.observations)
                out = {g: np.zeros((1, 40, 7), np.float32) for g in ("left_arm", "right_arm", "left_hand", "right_hand")}
                out["right_arm"][0, :, 0] = np.linspace((n - 1) * self.arm / 3, n * self.arm / 3, 40)
                out["navigate_command"] = np.zeros((1, 40, 3), np.float32)
                out["base_height_command"] = np.full((1, 40, 1), 0.7, np.float32)
                out = [out, {}]
            self.sock.send(msgpack.packb(out, default=mnp.encode))
        self.sock.close(0)

    def close(self):
        self.quit = True
        self.thread.join(timeout=2)


@unittest.skipUnless(zmq, "pip install -r apps/vla_g1factory/requirements.txt")
class VlaApp(Sim):
    def setUp(self):
        self.addCleanup(setattr, test_sim, "APPS", test_sim.APPS)
        test_sim.APPS = ROOT / "apps"
        self.server = FakeGr00t(arm=0.9)
        self.addCleanup(self.server.close)
        os.environ["GR00T_ADDRESS"] = f"127.0.0.1:{self.server.port}"
        self.addCleanup(os.environ.pop, "GR00T_ADDRESS")

    def test_navigate_skill_release(self):
        with self.boot(button="button_console") as robot:
            self.assertEqual({s.name for s in robot.skills()}, {"factory_task", "release"})
            robot.go_to("button_console")
            before = len(self.sim.commands)
            r = robot.run_skill("factory_task", "button_console")
            self.assertEqual(r.message, "button_console feito")
            self.assertEqual(self.server.calls, ["reset"] + ["get_action"] * 2)      # 0,5 rad cai no segundo bloco
            obs = self.server.observations[0]
            self.assertEqual(obs["language"]["annotation.human.task_description"], [[INSTRUCTION]])
            self.assertEqual(obs["video"]["ego_view"].shape, (1, 1, 480, 640, 3))
            self.assertEqual({k: v.shape for k, v in obs["state"].items()},
                             {"left_arm": (1, 1, 7), "right_arm": (1, 1, 7), "left_hand": (1, 1, 7),
                              "right_hand": (1, 1, 7), "waist": (1, 1, 3)})
            steps = self.sim.commands[before:]
            self.assertGreaterEqual(len(steps), 50 + 40)
            self.assertTrue(all(abs(p["height"] - 0.7) < 1e-6 for _, p in steps[50:90]))
            robot.run_skill("release")
            self.assertEqual(self.sim.held["joints"]["right_arm"], [0.0] * 7)
            robot.go_to("table")                                                     # o controle voltou

    def test_server_down_is_a_failed_skill(self):
        with self.boot(button="button_console") as robot:
            robot.go_to("button_console")
            os.environ["GR00T_ADDRESS"] = "endereco-invalido"
            with self.assertRaisesRegex(test_sim.RobotError, "sem reportar"):
                robot.run_skill("factory_task", "button_console")
            robot.advance(-0.2)
