"""ext.skill: skills são apps (scripted ou VLA) que o runtime inicia em outro processo.

O dono do robô empresta o lease; a skill comanda pelo mesmo contrato e pelo mesmo guardião. Acabou, caiu, travou
ou foi cancelada: o processo é encerrado, a base para, a postura fica e o lease volta a quem emprestou.
"""
import json
import logging
import math
import os
import pathlib
import secrets
import subprocess
import sys
import threading
import time

import robo_check
import yaml

from .adapters import wrap

log = logging.getLogger("robod.skills")
ROOT = pathlib.Path(__file__).resolve().parents[2]
ORACLE = "x.sim.oracle"


class Skill:
    def __init__(self, folder, app):
        s = app["skill"]
        self.folder, self.app, self.name, self.kind = folder, app, s["name"], s["kind"]
        self.description = s.get("description", app.get("name", ""))
        self.timeout_s = float(s["timeout_s"])
        self.stall_s = float(s.get("stall_s", 120))
        self.uses_oracle = s.get("termination", "app") == ORACLE
        self.max_attempts = s.get("max_attempts")
        self.at_target = s.get("at_target")
        self.targets = dict(s.get("targets") or {})


class Run:
    def __init__(self, skill, target, parent, lease, now):
        self.id = secrets.token_hex(8)
        self.skill, self.target, self.parent, self.lease = skill, target, parent, lease
        self.started, self.last_activity = now, time.monotonic()
        self.state, self.error, self.message = "RUNNING", None, ""
        self.steps_done = self.steps_limited = 0
        self.process = None
        self.done = threading.Event()


class Skills:
    def __init__(self, cfg, adapter, guardian, activities, leases, folders):
        self.cfg, self.adapter, self.guardian = cfg, adapter, guardian
        self.activities, self.leases = activities, leases
        self.address = ""
        self.lock = threading.RLock()
        self.current, self.runs, self.attempts = None, {}, {}
        activities.on_chunk = self._on_chunk
        self.catalog = {}
        if "ext.skill" in cfg.robot["capabilities"]:
            self._load(folders)
            if not self.catalog:
                cfg.drop("ext.skill")

    def _load(self, folders):
        profiles = robo_check.load_profiles(ROOT / "spec" / "profiles")
        for folder in map(pathlib.Path, folders):
            for manifest in [folder / "app.yaml"] if (folder / "app.yaml").exists() else sorted(folder.glob("*/app.yaml")):
                app = yaml.safe_load(manifest.read_text())
                if "skill" not in app:
                    continue
                verdict, findings, _ = robo_check.check(app, self.cfg.robot, profiles)
                if verdict not in ("COMPATIBLE", "COMPATIBLE_DEGRADED"):
                    log.warning("skill %s recusada: %s", app.get("id"), "; ".join(f["message"] for f in findings))
                    continue
                skill = Skill(manifest.parent.resolve(), app)
                if skill.uses_oracle and ORACLE not in self.adapter.supports:
                    log.warning("skill %s recusada: exige o juiz do simulador (%s)", app["id"], ORACLE)
                    continue
                if skill.targets and skill.at_target:
                    skill.targets = {k: v for k, v in skill.targets.items() if k in self.adapter.places()}
                    if not skill.targets:
                        continue
                self.catalog[skill.name] = skill

    # ------------------------------------------------------------ início
    def _refuse(self, skill, target):
        """-> (código, mensagem) ou None"""
        if skill.targets and target not in skill.targets:
            return "INVALID_ARGUMENT", f"alvo '{target}' inválido; há: {', '.join(skill.targets)}"
        if skill.uses_oracle and self.adapter.oracle(target):
            return "FAILED_PRECONDITION", f"{target} já foi feito"
        if skill.max_attempts and self.attempts.get((skill.name, target), 0) >= skill.max_attempts:
            return "FAILED_PRECONDITION", f"{target} já foi tentado {skill.max_attempts} vezes"
        if skill.at_target:
            pose, goal = self.adapter.map_pose(), self.adapter.places()[target]
            if pose is None:
                return "NOT_LOCALIZED", ""
            d = math.hypot(goal[0] - pose[0], goal[1] - pose[1])
            a = math.degrees(abs(wrap(goal[2] - pose[2])))
            if d > skill.at_target["xy_m"] or a > skill.at_target["theta_deg"]:
                return "FAILED_PRECONDITION", f"o robô não está em {target} ({d:.2f} m, {a:.0f} graus); vá até lá antes"
        return None

    def start(self, use, name, target, authorize):
        """-> (código | None, mensagem, Run | None)"""
        with self.lock:
            err, parent = authorize(use)
            if err:
                return err, "", None
            skill = self.catalog.get(name)
            if skill is None:
                return "UNSUPPORTED", f"skill '{name}' não existe", None
            need = "robot" if "robot" in (skill.app.get("leases") or []) else "base"
            if need == "robot" and parent.resource != "robot":
                return "LEASE_NOT_OWNER", "a skill precisa do lease 'robot'", None
            blocked = self.guardian.blocked()
            if blocked:
                return blocked, "", None
            refusal = self._refuse(skill, target)
            if refusal:
                return (*refusal, None)
            self.activities.preempt()
            status, lease = self.leases.lend(use, f"skill:{name}")
            if not lease:
                return "LEASE_NOT_OWNER", status, None
            self.attempts[name, target] = self.attempts.get((name, target), 0) + 1
            run = Run(skill, target, parent, lease, self.adapter.clock())
            self.current, self.runs[run.id] = run, run
            env = dict(os.environ, ROBODROID_ADDRESS=self.address, ROBODROID_SKILL=json.dumps({
                "goal": run.id, "target": target, "instruction": skill.targets.get(target, ""),
                "resource": lease.resource, "epoch": lease.epoch, "token": lease.token,
                "lease_timeout_s": self.cfg.lease_timeout_s}))
            env["PYTHONPATH"] = os.pathsep.join([str(ROOT / "sdk/python"), str(ROOT / "runtime/gen"),
                                                 *filter(None, [env.get("PYTHONPATH")])])
            entry = skill.app["entrypoint"]["command"]
            run.process = subprocess.Popen([sys.executable, str(skill.folder / entry)], env=env)
        threading.Thread(target=self._watch, args=(run,), daemon=True).start()
        return None, "", run

    # ------------------------------------------------------------ durante
    def _on_chunk(self, goal):
        run = self.current
        if run and goal.epoch == run.lease.epoch:
            run.steps_done += goal.steps_done
            run.steps_limited += goal.steps_limited
            run.last_activity = time.monotonic()

    def after_tick(self):
        """No laço do guardião, a cada ciclo: juiz do simulador e tempo limite no relógio do robô."""
        run = self.current
        if run is None:
            return
        if self.guardian.lost:
            self._finish(run, "FAILED", "UNAVAILABLE", "o robô sumiu")
        elif run.skill.uses_oracle and self.adapter.oracle(run.target):
            self._finish(run, "SUCCEEDED", None, f"{run.target} feito")
        elif self.adapter.clock() - run.started > run.skill.timeout_s:
            self._finish(run, "FAILED", "TIMEOUT", f"{run.target or run.skill.name} não terminou em {run.skill.timeout_s:g} s")

    def _watch(self, run):
        """Fora do laço: processo, empréstimo e e-stop. Relógio de parede."""
        grace = 0
        while not run.done.wait(0.05):
            code = run.process.poll()
            if code is not None:
                grace += 1                       # dá tempo a um ReportSkill que chegou junto com a saída
                if grace > 4:
                    self._finish(run, "FAILED", "INTERNAL", f"o app da skill saiu com código {code} sem reportar")
            elif not self.leases.holds(run.lease):
                self._finish(run, "PREEMPTED", "LEASE_STALE", "o lease da skill ou de quem a chamou caiu")
            elif self.guardian.blocked() == "ESTOPPED":
                self._finish(run, "PREEMPTED", "ESTOPPED", "")
            elif time.monotonic() - run.last_activity > run.skill.stall_s and self.activities.current is None:
                self._finish(run, "FAILED", "TIMEOUT", f"a skill ficou {run.skill.stall_s:g} s sem comandar")

    # ------------------------------------------------------------ fim
    def _finish(self, run, state, error=None, message=""):
        with self.lock:
            if run.done.is_set() or run.state != "RUNNING":
                return
            run.state, run.error, run.message = state, error, message
        self.activities.preempt()
        self.guardian.stop()
        with self.lock:
            self.leases.reclaim(run.lease)
            self.current = None
        if run.process and run.process.poll() is None:
            run.process.kill()
        log.info("skill %s[%s]: %s %s %s", run.skill.name, run.target, state, error or "", message)
        run.done.set()

    def _owned(self, lease, use):
        return lease.token == use.token and lease.epoch == use.epoch

    def report(self, use, goal_id, success, message):
        run = self.runs.get(goal_id)
        if not run or not self._owned(run.lease, use):
            return False
        self._finish(run, "SUCCEEDED" if success else "FAILED", None if success else "INTERNAL", message)
        return True

    def cancel(self, use, goal_id):
        run = self.runs.get(goal_id)
        if not run or not self._owned(run.parent, use):
            return False
        self._finish(run, "CANCELLED", "CANCELLED", "")
        return True

    def close(self):
        if self.current:
            self._finish(self.current, "CANCELLED", "CANCELLED", "o robod está fechando")
