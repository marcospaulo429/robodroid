"""Terminal do operador. Enter = PARAR · 'r' + Enter = liberar · Ctrl+C = parar e sair."""
import argparse
import sys
import threading

import grpc

from robodroid.v1 import safety_pb2 as sf, safety_pb2_grpc as sfg

from .app import operator_token
from .estop import answer


def main():
    p = argparse.ArgumentParser(prog="robodroid estop")
    p.add_argument("--address", default="127.0.0.1:50051")
    p.add_argument("--token", help="padrão: .robodroid/operator.token")
    a = p.parse_args()
    md = [("x-operator-token", a.token or operator_token())]
    stub = sfg.EstopServiceStub(grpc.insecure_channel(a.address))
    cfg = sf.EstopEndpointConfig(name="terminal")
    cfg.timeout.FromMilliseconds(900)
    reg = stub.RegisterEndpoint(sf.RegisterEndpointRequest(config=cfg), metadata=md, timeout=3)
    if not reg.endpoint_id:
        sys.exit(f"recusado: {reg.error.message}")
    level = [sf.ESTOP_LEVEL_STOP]
    wake, quit_ = threading.Event(), threading.Event()

    def keys():
        for line in sys.stdin:
            level[0] = sf.ESTOP_LEVEL_NONE if line.strip() == "r" else sf.ESTOP_LEVEL_STOP
            print("LIBERADO" if level[0] == sf.ESTOP_LEVEL_NONE else "PARADO", flush=True)
            wake.set()
        quit_.set()
        wake.set()

    threading.Thread(target=keys, daemon=True).start()
    print(__doc__ + "\nComeça PARADO.", flush=True)
    challenge = reg.first_challenge
    try:
        while not quit_.is_set():
            r = stub.EstopCheckIn(sf.EstopCheckInRequest(
                endpoint_id=reg.endpoint_id, challenge=challenge, response=answer(challenge),
                level=level[0]), metadata=md, timeout=1)
            challenge = r.next_challenge
            wake.wait(0.3)
            wake.clear()
    except KeyboardInterrupt:
        pass
    finally:
        try:
            stub.EstopCheckIn(sf.EstopCheckInRequest(
                endpoint_id=reg.endpoint_id, challenge=challenge, response=answer(challenge),
                level=sf.ESTOP_LEVEL_STOP), metadata=md, timeout=1)
        except grpc.RpcError:
            pass                 # o robod para sozinho pelo timeout
        print("PARADO")


if __name__ == "__main__":
    main()
