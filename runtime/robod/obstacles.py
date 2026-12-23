"""Parada por obstáculo: o corpo do robô (retângulo do manifesto + margem) contra os pontos do sensor de distância.

Só geometria, em Python puro e sem estado (a não ser em `Contact`). As regras são as da guarda do Mobi
(akc-harness, robots/mobi/perception.py `_check_exact` e drive.py `_stalled`), agora com os números no manifesto:
  reta     freia proporcionalmente e recusa quando nem na velocidade mínima daria para parar
  de lado  a mesma regra, no eixo y (robôs holonômicos)
  giro     gira o retângulo em torno do centro de giro; recusa se tocaria algo dentro do horizonte
  contato  comandado e sem sair do lugar
"""
import dataclasses
import math

STEP = math.radians(2.0)
EPS = 0.005


@dataclasses.dataclass
class Body:
    x: tuple                       # (atrás, frente) no base_link, m
    y: tuple                       # (direita, esquerda)
    center: tuple = (0.0, 0.0)     # em torno de que ponto o robô gira
    margin_m: float = 0.08
    reaction_s: float = 0.25       # do comando às rodas; a idade da leitura é somada
    brake_mps2: float = 0.6
    slow_m: float = 0.5            # começa a reduzir a esta distância antes de precisar parar
    min_scale: float = 0.3
    turn_horizon_s: float = 0.6
    min_points: int = 2            # um ponto isolado é ruído


def from_manifest(robot):
    """Body, ou None se o manifesto não pede parada por obstáculo. ValueError se pede e faltam dados."""
    cfg = robot["safety"].get("obstacle_stop")
    if cfg is None:
        return None
    geometry = robot.get("geometry") or {}
    polygon = geometry.get("footprint_m") or []
    xs, ys = sorted({p[0] for p in polygon}), sorted({p[1] for p in polygon})
    if len(polygon) != 4 or len(xs) != 2 or len(ys) != 2:
        raise ValueError("safety.obstacle_stop exige geometry.footprint_m como retângulo alinhado ao base_link (4 pontos)")
    if not robot["capabilities"].get("core.sensing.range"):
        raise ValueError("safety.obstacle_stop exige core.sensing.range")
    if "core.sensing.range" not in (robot["safety"].get("sensor_staleness_s") or {}):
        raise ValueError("safety.obstacle_stop exige safety.sensor_staleness_s.core.sensing.range")
    return Body(tuple(xs), tuple(ys), tuple(geometry.get("turn_center_m") or (0.0, 0.0)), **cfg)


def scan_points(scan, mount=(0.0, 0.0, 0.0)):
    """Leitura polar -> [(x, y)] no base_link. Leituras não finitas ou <= 0 são "sem retorno"."""
    mx, my, yaw = mount
    out = []
    for i, r in enumerate(scan.ranges):
        if r is None or not math.isfinite(r) or r <= 0:
            continue
        a = scan.angle_min + i * scan.angle_increment + yaw
        out.append((mx + r * math.cos(a), my + r * math.sin(a)))
    return out


def _gap(points, axis, forward, body):
    """Distância livre do corpo ao obstáculo mais próximo na faixa que ele varre em linha reta. None = nada."""
    along, across = (body.x, body.y) if axis == 0 else (body.y, body.x)
    m, gaps = body.margin_m, []
    for p in points:
        a, b = p[axis], p[1 - axis]
        if not across[0] - m <= b <= across[1] + m:
            continue
        if forward and a > 0:
            gaps.append(max(a - along[1], 0.0))
        elif not forward and a < 0:
            gaps.append(max(along[0] - a, 0.0))
    return sorted(gaps)[body.min_points - 1] if len(gaps) >= body.min_points else None


def _inside(x, y, body, m):
    return body.x[0] - m <= x <= body.x[1] + m and body.y[0] - m <= y <= body.y[1] + m


def _turn_free(points, left, need, body):
    """True se o corpo gira `need` rad sem tocar em nada."""
    cx, cy = body.center
    reach = max(math.hypot(x - cx, y - cy) for x in body.x for y in body.y) + body.margin_m * math.sqrt(2) + 1e-6
    near = []
    for x, y in points:
        if math.hypot(x - cx, y - cy) <= reach:
            # quem já está na margem (não no corpo) não pode impedir de girar para longe: só conta se tocar o corpo
            close = _inside(x, y, body, body.margin_m) and not _inside(x, y, body, 0.0)
            near.append((x - cx, y - cy, 0.0 if close else body.margin_m))
    if len(near) < body.min_points:
        return True
    sign, k = (1.0 if left else -1.0), 0
    while max(0.0, (k - 1) * STEP) < need and k <= int(math.pi / STEP):
        a = -sign * k * STEP                        # girar o corpo de +t = girar os pontos de -t
        co, si = math.cos(a), math.sin(a)
        hits = sum(_inside(co * x - si * y + cx, si * x + co * y + cy, body, m) for x, y, m in near)
        if hits >= body.min_points:
            return False
        k += 1
    return True


def check(points, vx, vy, wz, age, body):
    """-> (fator de velocidade em [0, 1], motivo). 0 = proibido."""
    scale, age = 1.0, max(0.0, age)
    for axis, v, names in ((0, vx, ("à frente", "atrás")), (1, vy, ("à esquerda", "à direita"))):
        if abs(v) <= EPS:
            continue
        gap = _gap(points, axis, v > 0, body)
        if gap is None:
            continue

        def stop(speed):
            return body.margin_m + speed * (body.reaction_s + age) + speed ** 2 / (2 * body.brake_mps2)

        low, high = stop(abs(v) * body.min_scale), stop(abs(v)) + body.slow_m
        if gap < low:
            return 0.0, f"obstáculo {names[v < 0]} a {gap:.2f} m do corpo"
        if gap < high:
            scale = min(scale, body.min_scale + (1 - body.min_scale) * (gap - low) / max(high - low, 1e-6))
    if abs(wz) > EPS and not _turn_free(points, wz > 0, abs(wz) * (body.turn_horizon_s + age), body):
        return 0.0, f"girar para a {'esquerda' if wz > 0 else 'direita'} tocaria em um obstáculo"
    return scale, ""


class Contact:
    """O robô está comandado há 2,5 s e andou (ou girou) menos de 5% do que devia."""

    WINDOW, MIN_SPAN, FRACTION = 3.0, 2.5, 0.05

    def __init__(self):
        self.track, self.key = [], None

    def update(self, t, odom, out, dt):
        """Uma vez por ciclo, com a saída aplicada. -> motivo, ou None"""
        key = tuple((v > EPS) - (v < -EPS) for v in out)
        if key != self.key or not any(key):          # parou ou mudou de sentido: recomeça a contar
            self.key, self.track = key, []
        if not any(key) or odom is None:
            return None
        last = self.track[-1] if self.track else (t, 0, 0, 0, 0.0, 0.0)
        self.track.append((t, odom.x, odom.y, odom.theta, last[4] + math.hypot(out[0], out[1]) * dt,
                           last[5] + abs(out[2]) * dt))
        while self.track[-1][0] - self.track[0][0] > self.WINDOW:
            self.track.pop(0)
        a, b = self.track[0], self.track[-1]
        if b[0] - a[0] < self.MIN_SPAN:
            return None
        moved, want = math.hypot(b[1] - a[1], b[2] - a[2]), b[4] - a[4]
        turn = b[3] - a[3]
        turned, want_turn = abs(math.atan2(math.sin(turn), math.cos(turn))), b[5] - a[5]
        no_turn = want_turn < 0.05 or turned < self.FRACTION * want_turn
        if want > 0.03 and moved < self.FRACTION * want and no_turn:
            return f"andou {moved:.2f} m de {want:.2f} m esperados"
        if want <= 0.03 and want_turn > 0.05 and turned < self.FRACTION * want_turn:
            return f"girou {math.degrees(turned):.0f} de {math.degrees(want_turn):.0f} graus esperados"
        return None
