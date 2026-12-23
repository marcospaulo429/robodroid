"""Monta o robod a partir do robot.yaml."""
import logging
import os
import pathlib
import secrets
import time

from . import adapters, config, estop, guardian, lease, maneuvers, server

ROOT = pathlib.Path(__file__).resolve().parents[2]
TOKEN_FILE = ROOT / ".robodroid" / "operator.token"


def operator_token():
    if os.environ.get("ROBODROID_OPERATOR_TOKEN"):
        return os.environ["ROBODROID_OPERATOR_TOKEN"]
    if not TOKEN_FILE.exists():
        TOKEN_FILE.parent.mkdir(exist_ok=True)
        fd = os.open(TOKEN_FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(secrets.token_hex(24))
    return TOKEN_FILE.read_text().strip()


class Runtime:
    def __init__(self, cfg, adapter_kind=None, address="127.0.0.1:50051", token=None,
                 require_estop=None):
        log = logging.getLogger("robod")
        self.cfg = cfg
        kind = adapter_kind or cfg.robot["binding"]["adapter"]
        if require_estop is None:     # sem botão físico, exige um operador presente
            require_estop = not cfg.robot["safety"]["hardware_estop"]["present"]
        if cfg.skipped:
            log.warning("declaradas e NÃO implementadas (não serão anunciadas): %s",
                        ", ".join(cfg.skipped))
        self.adapter = adapters.create(kind, cfg, time.monotonic)
        self.leases = lease.LeaseManager(cfg.lease_timeout_s)
        self.estop = estop.Estop(required=require_estop, default_category=cfg.stop_category)
        self.guardian = guardian.Guardian(cfg, self.adapter, self.leases, self.estop)
        self.maneuvers = maneuvers.Maneuvers(cfg, self.adapter, self.guardian, self.leases)
        core = server.Core(cfg, self.adapter, self.leases, self.estop, self.guardian,
                           self.maneuvers, token or operator_token())
        self.guardian.start()
        self.server, self.port = server.serve(core, address)

    def close(self):
        self.maneuvers.preempt()
        self.server.stop(0.5)
        self.guardian.shutdown()
        self.adapter.close()


def load_and_run(path, **kw):
    return Runtime(config.load(path), **kw)
