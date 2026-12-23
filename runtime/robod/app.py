"""Monta o robod a partir do robot.yaml."""
import logging
import os
import pathlib
import secrets

from . import activities, adapters, config, estop, guardian, lease, server, skills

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
                 require_estop=None, skill_dirs=()):
        log = logging.getLogger("robod")
        self.cfg = cfg
        kind = adapter_kind or cfg.robot["binding"]["adapter"]
        if require_estop is None:     # sem botão físico, exige um operador presente
            require_estop = not cfg.robot["safety"]["hardware_estop"]["present"]
        self.adapter = adapters.create(kind, cfg)
        cfg.restrict(self.adapter.supports)
        if cfg.skipped:
            log.warning("declaradas e NÃO disponíveis (não serão anunciadas): %s",
                        ", ".join(cfg.skipped))
        self.leases = lease.LeaseManager(cfg.lease_timeout_s)
        self.estop = estop.Estop(required=require_estop, default_category=cfg.stop_category)
        self.guardian = guardian.Guardian(cfg, self.adapter, self.leases, self.estop)
        self.activities = activities.Activities(cfg, self.adapter, self.guardian, self.leases)
        self.guardian.activities = self.activities
        self.skills = skills.Skills(cfg, self.adapter, self.guardian, self.activities, self.leases, skill_dirs)
        self.guardian.after_tick = self.skills.after_tick
        core = server.Core(cfg, self.adapter, self.leases, self.estop, self.guardian,
                           self.activities, token or operator_token(), self.skills)
        self.server, self.port = server.serve(core, address)
        self.skills.address = f"127.0.0.1:{self.port}"
        self.guardian.start()

    def close(self):
        self.skills.close()
        self.activities.preempt()
        self.server.stop(0.5)
        self.guardian.shutdown()
        self.adapter.close()


def load_and_run(path, **kw):
    return Runtime(config.load(path), **kw)
