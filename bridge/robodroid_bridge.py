"""Ponte que roda DENTRO do simulador. Só biblioteca padrão: não instala nada no Python do Isaac.

O laço do simulador chama `tick(state)` uma vez por ciclo de controle e recebe o comando a aplicar:

    bridge = Bridge({"control_hz": 50, "places": {...}, ...}, port=7200, handlers={"image": ..., "plan": ...})
    while (cmd := bridge.tick(state)) is not None:
        aplica(cmd["base"], cmd["posture"])     # [vx, vy, wz]; {"height", "joints"} ou None = manter

Modos:
  lockstep  tick() espera o próximo comando: o tempo simulado para enquanto ninguém comanda (padrão).
  realtime  tick() devolve na hora o último comando; o mundo anda enquanto o app pensa.

Protocolo: uma linha JSON por pedido e por resposta; `nbytes` avisa que há bytes crus em seguida.
  hello, step, plan, image            usados pelo robod
  reset, judge, close                 usados pelo avaliador, em outra conexão; o robod não os chama
Os `handlers` rodam na thread do simulador, dentro de tick() (o Isaac não aceita leitura de câmera em outra
thread). Os de `inline` são funções puras e rodam na thread do pedido.
`state` precisa de "t" (s) e "pose" [x, y, yaw]; opcionais: vel, joints, scans, oracle, localized.
"""
import collections
import json
import socketserver
import threading
import time

ZERO = {"base": [0.0, 0.0, 0.0], "posture": None}


class NoPath(Exception):
    pass


class Closed(Exception):
    pass


class Bridge:
    def __init__(self, hello, port=7200, host="127.0.0.1", mode="lockstep", handlers=None, idle_timeout_s=1800.0,
                 inline=("plan",)):
        if mode not in ("lockstep", "realtime"):
            raise ValueError(mode)
        self.info, self.mode, self.handlers = dict(hello), mode, dict(handlers or {})
        self.idle_timeout_s, self.inline = idle_timeout_s, set(inline)
        self.jobs = collections.deque()
        self.cv = threading.Condition()
        self.state, self.seq, self.command, self.closed = None, 0, None, False
        self.last = dict(ZERO)
        self.steps = 0
        bridge = self

        class Handler(socketserver.StreamRequestHandler):
            disable_nagle_algorithm = True

            def handle(self):
                controls = False
                try:
                    for line in self.rfile:
                        req = json.loads(line)
                        controls |= req.get("role") == "robod"
                        self.reply(req)
                except OSError:
                    pass
                finally:
                    if controls:
                        bridge.last = dict(ZERO)      # o robod sumiu: base parada

            def reply(self, req):
                data = b""
                try:
                    result, data = bridge.call(req)
                    out = {"result": result}
                except NoPath as e:
                    out = {"error": str(e), "kind": "no_path"}
                except Closed as e:
                    out = {"error": str(e), "kind": "closed"}
                except Exception as e:                 # erro do pedido, não do simulador
                    out = {"error": f"{type(e).__name__}: {e}"}
                if data:
                    out["nbytes"] = len(data)
                self.wfile.write(json.dumps(out).encode() + b"\n" + data)
                self.wfile.flush()

        class Server(socketserver.ThreadingTCPServer):
            allow_reuse_address = True
            daemon_threads = True

        self.server = Server((host, port), Handler)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    # ------------------------------------------------------------ lado do simulador
    def tick(self, state):
        """Publica o estado deste ciclo e devolve o comando a aplicar. None: o episódio acabou."""
        with self.cv:
            self.state = state
            self.seq += 1
            self.cv.notify_all()
            deadline = time.monotonic() + self.idle_timeout_s
            self._run_jobs()
            while self.mode == "lockstep" and self.command is None and not self.closed:
                if not self.cv.wait(max(0.0, deadline - time.monotonic())) and time.monotonic() >= deadline:
                    self.closed = True
                    self.cv.notify_all()
                self._run_jobs()
            if self.closed:
                return None
            if self.command is not None:
                self.last, self.command = self.command, None
                self.steps += 1
            return self.last

    def _run_jobs(self):
        """Com self.cv: executa os pedidos pendentes aqui, na thread do simulador."""
        while self.jobs and not self.closed:
            job = self.jobs.popleft()
            try:
                job["out"] = job["fn"]()
            except Exception as e:
                job["error"] = e
            job["done"] = True
            self.cv.notify_all()

    def _on_sim_thread(self, fn):
        job = {"fn": fn, "done": False}
        with self.cv:
            self.jobs.append(job)
            self.cv.notify_all()
            self.cv.wait_for(lambda: job["done"] or self.closed)
            if not job["done"]:
                raise Closed("o simulador encerrou o episódio")
        if "error" in job:
            raise job["error"]
        return job["out"]

    def close(self):
        with self.cv:
            self.closed = True
            self.cv.notify_all()
        self.server.shutdown()
        self.server.server_close()

    # ------------------------------------------------------------ lado do socket
    def _state(self):
        with self.cv:
            self.cv.wait_for(lambda: self.state is not None or self.closed)
            if self.closed:
                raise Closed("o simulador encerrou o episódio")
            return self.state

    def call(self, req):
        op = req["op"]
        if op == "hello":
            return {**self.info, "mode": self.mode, "state": self._state()}, b""
        if op == "step":
            return self._step({"base": req["base"], "posture": req.get("posture")}), b""
        if op == "close":
            with self.cv:
                self.closed = True
                self.cv.notify_all()
            return {}, b""
        if op not in self.handlers:
            raise ValueError(f"operação desconhecida: {op}")
        def run():
            return self.handlers[op](**{k: v for k, v in req.items() if k != "op"})

        out = run() if op in self.inline else self._on_sim_thread(run)
        return out if isinstance(out, tuple) else (out, b"")

    def _step(self, command):
        with self.cv:
            if self.closed:
                raise Closed("o simulador encerrou o episódio")
            before = self.seq
            self.command = command
            self.cv.notify_all()
            if self.mode == "lockstep":
                self.cv.wait_for(lambda: self.seq > before or self.closed)
            if self.closed:
                raise Closed("o simulador encerrou o episódio")
            return self.state
