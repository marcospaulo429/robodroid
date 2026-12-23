"""Minimal client of the G1-Factory GR00T N1.7 policy server (ZMQ REQ + msgpack_numpy).

Same wire format as ``Isaac-GR00T/gr00t/policy/server_client.py`` (endpoints get_action / reset / ping), without
importing the gr00t package, so it runs inside Isaac Sim's Python.
"""

import msgpack
import msgpack_numpy as mnp
import numpy as np
import zmq


class Gr00tClient:
    def __init__(self, host="127.0.0.1", port=5555, timeout_ms=60000):
        self._ctx = zmq.Context()
        self._sock = self._ctx.socket(zmq.REQ)
        self._sock.setsockopt(zmq.RCVTIMEO, timeout_ms)
        self._sock.setsockopt(zmq.SNDTIMEO, timeout_ms)
        self._sock.connect(f"tcp://{host}:{port}")
        self.calls = 0

    def call(self, endpoint, data=None):
        req = {"endpoint": endpoint}
        if data is not None:
            req["data"] = data
        self._sock.send(msgpack.packb(req, default=mnp.encode))
        msg = self._sock.recv()
        if msg == b"ERROR":
            raise RuntimeError("GR00T server error")
        return msgpack.unpackb(msg, object_hook=mnp.decode, raw=False)

    def ping(self):
        return self.call("ping")

    def reset(self):
        return self.call("reset", {})

    def get_action(self, rgb, state, instruction):
        """rgb: (H, W, 3) uint8; state: {group: (1, 1, d) float32}. Returns {key: (1, 40, d)}."""
        obs = {
            "video": {"ego_view": np.ascontiguousarray(rgb, dtype=np.uint8)[None, None]},
            "state": state,
            "language": {"annotation.human.task_description": [[instruction]]},
        }
        out = self.call("get_action", {"observation": obs})
        self.calls += 1
        return out[0] if isinstance(out, (list, tuple)) else out
