"""E-stop por software: endpoints do operador com desafio/resposta (core.safety item 9)."""
import dataclasses
import secrets
import threading
import time

MASK = (1 << 64) - 1


def answer(challenge):
    return ~challenge & MASK


@dataclasses.dataclass
class Endpoint:
    name: str
    timeout_s: float
    category: int
    challenge: int
    last_checkin: float
    stopped: bool = True      # começa parado até o primeiro check-in válido com NONE
    reason: str = "ENDPOINT_COMMAND"


class Estop:
    def __init__(self, required=False, default_category=2, clock=time.monotonic):
        self.required = required
        self.default_category = default_category
        self.clock = clock
        self.lock = threading.Lock()
        self.endpoints = {}

    def register(self, name, timeout_s, category):
        timeout_s = min(max(timeout_s or 1.0, 0.1), 5.0)
        ch = secrets.randbits(64)
        with self.lock:
            # mesmo nome substitui o anterior (reconexão do operador)
            self.endpoints = {k: e for k, e in self.endpoints.items() if e.name != name}
            eid = secrets.token_hex(8)
            self.endpoints[eid] = Endpoint(name, timeout_s, category or self.default_category,
                                           ch, self.clock())
        return eid, ch

    def checkin(self, eid, challenge, response, release):
        """-> (ok, próximo desafio). Resposta errada não renova nem libera."""
        with self.lock:
            e = self.endpoints.get(eid)
            if e is None:
                return False, 0
            if challenge != e.challenge or response != answer(challenge):
                return False, e.challenge
            e.challenge = secrets.randbits(64)
            e.last_checkin = self.clock()
            e.stopped = not release
            e.reason = "ENDPOINT_COMMAND"
            return True, e.challenge

    def status(self):
        """-> (parado, categoria, causas)"""
        now = self.clock()
        with self.lock:
            cats, causes = [], set()
            for e in self.endpoints.values():
                if now - e.last_checkin > e.timeout_s and not e.stopped:
                    e.stopped, e.reason = True, "ENDPOINT_TIMEOUT"   # trava até o operador liberar
                if e.stopped:
                    cats.append(e.category)
                    causes.add(e.reason)
            if self.required and not self.endpoints:
                cats.append(self.default_category)
                causes.add("ENDPOINT_TIMEOUT")
        return bool(cats), min(cats) if cats else None, sorted(causes)
