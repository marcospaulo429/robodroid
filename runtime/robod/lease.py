"""Árbitro de leases (core.safety 1.0, itens 2 a 6). Hierarquia: robot ⊃ {base, arm}."""
import dataclasses
import secrets
import threading
import time

RESOURCES = ("robot", "base")


@dataclasses.dataclass
class Lease:
    resource: str
    holder: str
    epoch: int
    token: str
    last_retain: float
    sequence: int = 0
    last_retain_wall: float = 0.0
    stale: bool = False
    parent: "Lease | None" = None       # sub-lease: quem emprestou


def _overlap(a, b):
    return a == b or "robot" in (a, b)


class LeaseManager:
    def __init__(self, timeout_s, clock=time.monotonic):
        self.timeout_s = timeout_s
        self.clock = clock
        self.lock = threading.RLock()
        self.leases = {}            # resource -> Lease
        self.epoch = 0

    def expire(self):
        """Marca leases sem Retain como stale. Devolve os que acabaram de expirar."""
        now = self.clock()
        out = []
        with self.lock:
            for l in self.leases.values():
                was, node, dead = l.stale, l, False
                while node:                  # quem emprestou também precisa estar vivo
                    node.stale = node.stale or now - node.last_retain > self.timeout_s
                    dead, node = dead or node.stale, node.parent
                l.stale = dead
                if dead and not was:
                    out.append(l)
        return out

    def _grant(self, resource, holder):
        for r in [r for r in self.leases if _overlap(r, resource)]:
            del self.leases[r]
        self.epoch += 1
        lease = Lease(resource, holder, self.epoch, secrets.token_hex(16), self.clock(),
                      last_retain_wall=time.time())
        self.leases[resource] = lease
        return lease

    def acquire(self, resource, holder):
        """-> (status, lease | None, dono atual)"""
        if resource not in RESOURCES:
            return "INVALID_RESOURCE", None, ""
        self.expire()
        with self.lock:
            for r, l in self.leases.items():
                if _overlap(r, resource) and not l.stale:
                    return "RESOURCE_ALREADY_CLAIMED", None, l.holder
            return "OK", self._grant(resource, holder), ""

    def take(self, resource, holder):
        """Só o operador; a autorização é checada antes, no servidor."""
        if resource not in RESOURCES:
            return "INVALID_RESOURCE", None
        with self.lock:
            return "OK", self._grant(resource, holder)

    def lend(self, use, holder):
        """Empresta o recurso a uma skill. Quem empresta não comanda até `reclaim`, mas segue dando Retain."""
        status, l = self.authorize(use)
        if not l:
            return status, None
        with self.lock:
            self.epoch += 1
            child = Lease(l.resource, holder, self.epoch, secrets.token_hex(16), self.clock(),
                          last_retain_wall=time.time(), parent=l)
            self.leases[l.resource] = child
            return "OK", child

    def reclaim(self, child):
        """Devolve o recurso a quem emprestou. Sem efeito se o empréstimo já não vale."""
        with self.lock:
            if self.leases.get(child.resource) is child:
                self.leases[child.resource] = child.parent

    def holds(self, lease):
        """`lease` é o dono atual e está vivo?"""
        with self.lock:
            return self.leases.get(lease.resource) is lease and not lease.stale

    def _find(self, use):
        l = self.leases.get(use.resource)
        while l is not None and use.token != l.token:
            l = l.parent
        if l is None:
            return "REVOKED", None
        if use.epoch != l.epoch:
            return "WRONG_EPOCH", None
        return "OK", l

    def retain(self, use):
        self.expire()
        with self.lock:
            status, l = self._find(use)
            if l and l.parent and l.parent.stale:
                return "STALE"
            if l:
                l.last_retain, l.last_retain_wall, l.stale = self.clock(), time.time(), False
            return status

    def give_back(self, use):
        with self.lock:
            status, l = self._find(use)
            if l:
                del self.leases[l.resource]
            return status

    def authorize(self, use):
        """Autoriza um comando de movimento. Comando NÃO renova o lease. -> (status, lease)"""
        self.expire()
        with self.lock:
            status, l = self._find(use)
            if not l:
                return status, None
            if self.leases[l.resource] is not l:
                return "LENT", None
            if l.resource not in ("robot", "base"):
                return "INVALID_RESOURCE", None
            if l.stale:
                return "STALE", None
            if use.sequence < l.sequence:
                return "OLDER", None
            l.sequence = use.sequence
            return "OK", l

    def alive(self, epoch):
        with self.lock:
            return any(l.epoch == epoch and not l.stale for l in self.leases.values())

    def snapshot(self):
        self.expire()
        with self.lock:
            return list(self.leases.values())
