#!/usr/bin/env bash
# Cria o ambiente e gera o código Python a partir dos .proto. Rodar uma vez por máquina.
set -euo pipefail
cd "$(dirname "$0")"
PY=${PYTHON:-/usr/bin/python3}          # o ROS 2 precisa do Python do sistema, não o do conda
"$PY" -m venv --system-site-packages .venv
.venv/bin/pip install -q "grpcio>=1.60" "grpcio-tools>=1.60" pyyaml
rm -rf runtime/gen && mkdir -p runtime/gen
.venv/bin/python -m grpc_tools.protoc -Ispec/proto \
  --python_out=runtime/gen --grpc_python_out=runtime/gen spec/proto/robodroid/v1/*.proto \
  spec/proto/robodroid/ext/v1/*.proto
echo "pronto. Teste com: ./robodroid test"
