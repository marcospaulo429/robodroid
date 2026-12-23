"""Primeiro teste no robô. Sem --move só lê; com --move anda 10 cm e gira 30 graus.

    ./robodroid example teste_ligacao [--move]
"""
import sys

from robodroid_sdk import Robot

with Robot(app_id="teste.ligacao") as robot:
    print("lease ok: tenho o controle da base")
    try:
        scan = robot.scan()
        valid = [r for r in scan.ranges_m if 0.01 < r < float("inf")]
        print(f"sensor de distância ok: {len(scan.ranges_m)} leituras, "
              f"mais perto: {min(valid):.2f} m" if valid else "sensor sem leitura válida")
    except Exception as e:                      # robô sem sensor é permitido
        print("sem sensor de distância:", getattr(e, "code", lambda: e)())
    if "--move" in sys.argv:
        input("Área livre? Enter para andar 10 cm...")
        robot.advance(0.10)
        input("Enter para girar 30 graus...")
        robot.turn(30)
        print("movimento ok")
