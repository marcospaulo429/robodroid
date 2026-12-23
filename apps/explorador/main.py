"""Anda para a frente; se tiver algo a menos de 60 cm, vira. Ctrl+C para."""
import math
import time

from robodroid_sdk import Robot, RobotError

PERTO_M, VEL_MPS = 0.6, 0.10


def distancia_a_frente(scan):
    """Menor distância num cone de 60° à frente, ou None se o sensor não vê nada válido."""
    frente = []
    for i, r in enumerate(scan.ranges_m):
        a = scan.angle_min_rad + i * scan.angle_increment_rad
        a = math.atan2(math.sin(a), math.cos(a))          # aceita 0..360 e -180..180
        if abs(a) <= math.radians(30) and r > 0.01:       # NaN e 0 ficam de fora; inf = livre
            frente.append(r)
    return min(frente, default=None)


def main():
    with Robot(app_id="org.exemplo.explorador") as robot:
        while True:
            d = distancia_a_frente(robot.scan())
            if d is None:
                robot.stop()                              # sem informação, não anda
            elif d < PERTO_M:
                robot.stop()
                robot.turn(45)
            else:
                robot.drive(vx=VEL_MPS)                   # vale 0,5 s; o laço renova
            time.sleep(0.1)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("parado")
    except RobotError as e:
        raise SystemExit(f"o robô recusou: {e}")
