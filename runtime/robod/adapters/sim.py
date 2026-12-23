"""Adaptador único para simuladores: fala com a ponte (bridge/robodroid_bridge.py) que roda dentro deles.

binding: {adapter: custom, options: {kind: sim, address: "127.0.0.1:7200"}}
ROBODROID_BRIDGE sobrepõe o endereço. O modo (lockstep ou realtime) é o da ponte.
"""
import json
import os
import socket
import threading

from . import BASE, Adapter, AdapterLost, NoPath, Odom, Scan


class SimAdapter(Adapter):
    def __init__(self, cfg, options):
        address = os.environ.get("ROBODROID_BRIDGE") or options.get("address", "127.0.0.1:7200")
        host, port = address.rsplit(":", 1)
        self.sock = socket.create_connection((host, int(port)), timeout=float(options.get("timeout_s", 300)))
        self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.io = self.sock.makefile("rwb")
        self.lock = threading.Lock()
        self.lost = False
        self.hello = self._call("hello", role="robod")[0]
        self.lockstep = self.hello["mode"] == "lockstep"
        self.control_hz = float(self.hello["control_hz"])
        self.supports = BASE + tuple(self.hello.get("supports", ()))
        self.state = self.hello["state"]

    def _call(self, op, **params):
        with self.lock:
            if self.lost:
                raise AdapterLost("a ponte do simulador caiu")
            try:
                self.io.write(json.dumps({"op": op, **params}).encode() + b"\n")
                self.io.flush()
                line = self.io.readline()
                reply = json.loads(line) if line else None
                data = self.io.read(reply["nbytes"]) if reply and reply.get("nbytes") else b""
            except (OSError, ValueError) as e:
                self.lost = True
                raise AdapterLost(f"ponte do simulador: {e}") from e
            if reply is None:
                self.lost = True
                raise AdapterLost("a ponte do simulador fechou a conexão")
        if "error" in reply:
            if reply.get("kind") == "no_path":
                raise NoPath(reply["error"])
            if reply.get("kind") == "closed":
                self.lost = True
                raise AdapterLost(reply["error"])
            raise RuntimeError(f"ponte: {reply['error']}")
        return reply["result"], data

    def clock(self):
        return self.state["t"]

    def send(self, base, posture=None):
        body = None
        if posture is not None:
            body = {"height": posture.height, "joints": posture.joints}
        self.state = self._call("step", base=list(base), posture=body)[0]

    def odometry(self):
        s = self.state
        return Odom(*s["pose"], *s.get("vel", (0.0, 0.0, 0.0)), s["t"])

    def map_pose(self):
        return tuple(self.state["pose"]) if self.state.get("localized", True) else None

    def range_scan(self, name):
        s = (self.state.get("scans") or {}).get(name)
        if s is None:
            return None
        return Scan(s["angle_min"], s["angle_increment"], s["ranges"], s.get("t", self.state["t"]), s.get("frame", ""))

    def places(self):
        return {k: tuple(v) for k, v in (self.hello.get("places") or {}).items()}

    def plan(self, start, goal, extra=0.0):
        return [tuple(p) for p in self._call("plan", start=list(start), goal=list(goal), extra=extra)[0]]

    def action_spec(self):
        return self.hello.get("action_spec")

    def joints(self):
        return self.state.get("joints")

    def cameras(self):
        return self.hello.get("cameras") or {}

    def image(self, name):
        info, data = self._call("image", name=name)
        return (info["height"], info["width"], data) if info else None

    def oracle(self, target):
        return bool((self.state.get("oracle") or {}).get(target))

    def close(self):
        self.lost = True
        try:
            self.sock.close()
        except OSError:
            pass
