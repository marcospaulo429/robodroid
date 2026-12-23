#!/usr/bin/env python3
"""Verificador de bancada do `robo check` (spec/check.md, v0.1).

Não é a implementação de referência (Fase 6): serve para testar se a especificação é
inequívoca, rodando os casos rotulados à mão em conformance/check-cases.yaml.

Limitação: a validação de esquema aqui é estrutural (campos obrigatórios e regras de
coerência), não JSON Schema completo.

Uso:
  python3 -I tools/robo_check.py APP.yaml ROBOT.yaml      # um par
  python3 -I tools/robo_check.py --cases                  # todos os casos rotulados
"""
import copy
import pathlib
import re
import sys

import yaml

SPEC = pathlib.Path(__file__).resolve().parent.parent

CAP_RE = re.compile(r"^(core|ext)\.[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)*$"
                    r"|^x\.[a-z][a-z0-9_-]*\.[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)*$")
VER_RE = re.compile(r"^\d+\.\d+$")
CMP_RE = re.compile(r"(==|!=|>=|<=|>|<)\s*([^\s]+)")
IN_RE = re.compile(r"^\s*in\s*\[([^\]]*)\]\s*$")

# Passo 4 de check.md: parâmetros limitados por safety.limits.
CAPPED = {
    ("core.motion.base", "max_vx_mps"): "max_speed_mps",
    ("core.motion.base", "max_reverse_vx_mps"): "max_speed_mps",
    ("core.motion.base", "max_vy_mps"): "max_speed_mps",
    ("core.navigation", "max_speed_mps"): "max_speed_mps",
    ("core.motion.base", "max_wz_radps"): "max_angular_radps",
}
LEASE_NEEDS = {"base": "core.motion.base", "arm": "core.manipulation.arm",
               "gripper": "core.manipulation.gripper", "head": "core.motion.head"}


class Invalid(Exception):
    pass


# ---------------------------------------------------------------- validação estrutural
def validate_app(app):
    for k in ("schema", "id", "version", "entrypoint"):
        if k not in app:
            raise Invalid(f"app: falta '{k}'")
    if app["schema"] != "robodroid.org/app/v1":
        raise Invalid("app: schema")
    if "profile" not in app and "requires" not in app:
        raise Invalid("app: declare 'profile' ou 'requires'")
    for sec in ("requires", "optional"):
        for name in (app.get(sec) or {}):
            if not CAP_RE.match(name):
                raise Invalid(f"app.{sec}: nome inválido '{name}'")


def validate_robot(robot):
    for k in ("schema", "identity", "capabilities", "safety", "binding", "lifecycle"):
        if k not in robot:
            raise Invalid(f"robot: falta '{k}'")
    if robot["schema"] != "robodroid.org/robot/v1":
        raise Invalid("robot: schema")
    caps = robot["capabilities"]
    for name, val in caps.items():
        if not CAP_RE.match(name):
            raise Invalid(f"robot.capabilities: nome inválido '{name}'")
        for inst in (val if isinstance(val, list) else [val]):
            if not VER_RE.match(str(inst.get("version", ""))):
                raise Invalid(f"robot.capabilities.{name}: versão")
    if "core.navigation" in caps:
        for dep in ("core.localization", "core.motion.base"):
            if dep not in caps:
                raise Invalid(f"robot: core.navigation exige {dep}")
    mb = caps.get("core.motion.base")
    if isinstance(mb, dict):
        if mb.get("can_rotate_in_place") and mb.get("min_turn_radius_m", 0) != 0:
            raise Invalid("robot: can_rotate_in_place exige min_turn_radius_m = 0")
        if mb.get("holonomic") is False and mb.get("max_vy_mps", 0) not in (0, None):
            raise Invalid("robot: não holonômico com max_vy_mps > 0")


# ---------------------------------------------------------------- restrições
def parse_value(tok, is_version=False):
    # check.md: o tipo vem do parâmetro; só `version` é comparado como versão.
    if tok in ("true", "false"):
        return tok == "true"
    if is_version:
        if tok.isdigit():                      # "<2" = "<2.0"
            return (int(tok), 0)
        if not VER_RE.match(tok):
            raise Invalid(f"versão inválida: {tok!r}")
        return tuple(int(x) for x in tok.split("."))
    try:
        return float(tok)
    except ValueError:
        return tok


def to_version(v):
    return tuple(int(x) for x in str(v).split("."))


def normalize(constraint, is_version=False):
    """Constraint (str, número ou bool) -> lista de (op, valor) ou ('in', [..])."""
    if isinstance(constraint, bool) or isinstance(constraint, (int, float)):
        return [("==", constraint)]
    s = str(constraint)
    m = IN_RE.match(s)
    if m:
        return [("in", [x.strip() for x in m.group(1).split(",") if x.strip()])]
    if is_version and VER_RE.match(s.strip()):      # atalho "1.2"
        return [(">=", parse_value(s.strip(), True))]
    pairs = [(op, parse_value(v, is_version)) for op, v in CMP_RE.findall(s)]
    if not pairs:
        raise Invalid(f"restrição inválida: {constraint!r}")
    return pairs


def add_version_ceiling(pairs):
    if any(op in ("<", "<=") for op, _ in pairs):
        return pairs
    lows = [v for op, v in pairs if op in (">=", ">", "==") and isinstance(v, tuple)]
    if not lows:
        return pairs
    return pairs + [("<", (min(lows)[0] + 1, 0))]


def satisfies(actual, pairs):
    for op, want in pairs:
        if op == "in":
            if str(actual) not in want:
                return False
            continue
        a = actual
        if isinstance(want, bool) or isinstance(a, bool):
            if op == "==" and a is not want:
                return False
            if op == "!=" and a is want:
                return False
            if op not in ("==", "!="):
                return False
            continue
        try:
            if isinstance(want, tuple):
                a = to_version(a)
            elif isinstance(want, float):
                a = float(a)
        except (TypeError, ValueError):
            return False
        ok = {"==": a == want, "!=": a != want, ">=": a >= want,
              "<=": a <= want, ">": a > want, "<": a < want}[op]
        if not ok:
            return False
    return True


# ---------------------------------------------------------------- check
def load_profiles(dirpath):
    out = {}
    for f in pathlib.Path(dirpath).glob("*.yaml"):
        p = yaml.safe_load(f.read_text())
        out[f"{p['id']}@{p['version']}"] = p
    return out


def as_constraints(spec):
    if isinstance(spec, dict):
        return dict(spec)
    return {"version": spec}


def effective(robot, cap, inst):
    inst = dict(inst)
    limits = robot.get("safety", {}).get("limits", {}) or {}
    for (c, param), lim in CAPPED.items():
        if c == cap and param in inst and lim in limits:
            inst[param] = min(inst[param], limits[lim])
    return inst


def finding(capability, param, required, actual):
    what = f"{capability}.{param}" if param else capability
    return {"capability": capability, "param": param, "required": str(required), "actual": actual,
            "message": f"{what}: o app exige {required}, o robô tem {actual}"}


def eval_capability(robot, name, cons):
    """Devolve lista de achados (vazia = satisfeita)."""
    caps = robot["capabilities"]
    if name not in caps:
        return [finding(name, "", cons.get("version", "presente"), "ausente")]
    raw = caps[name]
    instances = raw if isinstance(raw, list) else [raw]
    instances = [effective(robot, name, i) for i in instances]
    count_pairs = normalize(cons["count"]) if "count" in cons else [(">=", 1.0)]
    per_param = {}
    good = 0
    for inst in instances:
        bad = []
        for param, c in cons.items():
            if param == "count":
                continue
            if param == "features":
                missing = [f for f in c if f not in (inst.get("features") or [])]
                if missing:
                    bad.append(("features", ",".join(missing)))
                continue
            pairs = normalize(c, is_version=(param == "version"))
            if param == "version":
                pairs = add_version_ceiling(pairs)
            if param not in inst:
                bad.append((param, "não declarado"))
            elif not satisfies(inst[param], pairs):
                bad.append((param, inst[param]))
        if not bad:
            good += 1
        for p, a in bad:
            per_param.setdefault(p, a)
    if satisfies(float(good), count_pairs):
        return []
    if not per_param:  # todas as instâncias passam, mas faltam instâncias
        return [finding(name, "count", cons["count"], good)]
    return [finding(name, p, cons[p], a) for p, a in per_param.items()]


def check(app, robot, profiles):
    try:
        validate_app(app)
        validate_robot(robot)
    except Invalid as e:
        return "INVALID_MANIFEST", [{"message": str(e)}], []

    findings, warnings = [], []
    required = {}
    if "profile" in app:
        prof = profiles.get(app["profile"])
        if prof is None:
            findings.append(finding(f"profile:{app['profile']}", "", "conhecido", "desconhecido"))
        else:
            for n, c in prof["requires"].items():
                required.setdefault(n, []).append(as_constraints(c))
    for n, c in (app.get("requires") or {}).items():
        required.setdefault(n, []).append(as_constraints(c))

    for name, cons_list in required.items():
        merged_findings = []
        for cons in cons_list:                      # interseção: todas valem
            merged_findings += eval_capability(robot, name, cons)
        findings += merged_findings
        if name.startswith("x."):
            warnings.append("vendor_capability")

    opt = []
    for name, c in (app.get("optional") or {}).items():
        for f in eval_capability(robot, name, as_constraints(c)):
            f["optional"] = True
            opt.append(f)

    for res in app.get("leases") or []:
        need = LEASE_NEEDS.get(res)
        if need and need not in robot["capabilities"]:
            findings.append(finding(need, "", f"lease '{res}'", "ausente"))

    if (app.get("network") or {}).get("internet") == "required":
        warnings.append("internet_required")

    if findings:
        verdict = "INCOMPATIBLE"
    elif opt:
        verdict = "COMPATIBLE_DEGRADED"
    else:
        verdict = "COMPATIBLE"
    return verdict, findings + opt, warnings


# ---------------------------------------------------------------- casos rotulados
def deep_merge(base, patch):
    out = copy.deepcopy(base)
    for k, v in patch.items():
        if v is None:
            out.pop(k, None)
        elif isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def run_cases():
    doc = yaml.safe_load((SPEC / "conformance/check-cases.yaml").read_text())
    profiles = load_profiles(SPEC / doc["profiles_dir"])
    tp = fp = fn = tn = 0
    errors = 0
    for case in doc["cases"]:
        app = case.get("app_inline") or yaml.safe_load((SPEC / case["app"]).read_text())
        robot = yaml.safe_load((SPEC / case["robot"]).read_text())
        if case.get("robot_patch"):
            robot = deep_merge(robot, case["robot_patch"])
        verdict, findings, warnings = check(app, robot, profiles)
        ok = verdict == case["expected"]
        for ef in case.get("findings") or []:
            if not any(all(f.get(k) == v for k, v in ef.items()) for f in findings):
                ok = False
        for w in case.get("warnings") or []:
            if w not in warnings:
                ok = False
        exp_c = case["expected"].startswith("COMPATIBLE")
        got_c = verdict.startswith("COMPATIBLE")
        tp += exp_c and got_c
        fp += (not exp_c) and got_c
        fn += exp_c and not got_c
        tn += (not exp_c) and not got_c
        errors += not ok
        mark = "ok  " if ok else "FAIL"
        print(f"{mark} {case['id']:4} esperado={case['expected']:20} obtido={verdict}")
        if not ok:
            for f in findings:
                print("       ", f)
    print(f"\ncasos={len(doc['cases'])} falhas={errors} | "
          f"compatível: VP={tp} FP={fp} FN={fn} VN={tn}  (FP = falso 'compatível')")
    return 1 if errors or fp else 0


def main(argv):
    if argv[1:] == ["--cases"]:
        return run_cases()
    if len(argv) != 3:
        print(__doc__)
        return 2
    app = yaml.safe_load(pathlib.Path(argv[1]).read_text())
    robot = yaml.safe_load(pathlib.Path(argv[2]).read_text())
    verdict, findings, warnings = check(app, robot, load_profiles(SPEC / "profiles"))
    print(verdict)
    for f in findings:
        print(" -", f)
    for w in warnings:
        print(" ! aviso:", w)
    return 0 if verdict.startswith("COMPATIBLE") else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
