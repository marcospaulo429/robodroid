import argparse
import logging
import signal
import threading

import robo_check
import yaml

from .app import load_and_run


def main():
    p = argparse.ArgumentParser(prog="robodroid run")
    p.add_argument("robot_yaml")
    p.add_argument("--adapter", choices=["ros2", "fake", "sim"], help="padrão: o do robot.yaml")
    p.add_argument("--listen", default="127.0.0.1:50051",
                   help="sem autenticação de app nem TLS: só abra para rede confiável")
    p.add_argument("--no-estop-endpoint", action="store_true",
                   help="permite mover sem operador conectado (use só com o robô suspenso)")
    p.add_argument("--skills", action="append", default=[], metavar="PASTA",
                   help="app de skill (pasta com app.yaml) ou pasta com vários; pode repetir")
    a = p.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    done = threading.Event()
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, lambda *_: done.set())
    try:
        rt = load_and_run(a.robot_yaml, adapter_kind=a.adapter, address=a.listen,
                          require_estop=False if a.no_estop_endpoint else None, skill_dirs=a.skills)
    except KeyError as e:
        raise SystemExit(f"{a.robot_yaml}: falta o campo {e}")
    except (OSError, ValueError, yaml.YAMLError, robo_check.Invalid) as e:
        raise SystemExit(f"{a.robot_yaml}: {e}")
    logging.getLogger("robod").info("ouvindo na porta %s", rt.port)
    if rt.estop.required:
        logging.getLogger("robod").info("robô travado até o operador: ./robodroid estop")
    done.wait()
    rt.close()


if __name__ == "__main__":
    main()
