# 02 — Análise do Viam (concorrente mais próximo)

Fontes locais: `data/repos/viam-rdk` (6525de9, AGPL-3.0), `viam-api` (54d52b4, Apache-2.0), `viam-python-sdk` (ff549bc, Apache-2.0). Web: docs.viam.com, HN. Itens marcados [a confirmar] não foram verificados.

## 1. Modelo de recursos e API da base
- Tudo é "resource" identificado por API (tipo) + modelo + nome. Componentes: `viam-rdk/components/` (arm, base, board, camera, motor, gripper, sensor, movementsensor, servo, generic...). Serviços: `viam-api/proto/viam/service/` (motion, navigation, slam, vision, mlmodel, shell, discovery...).
- Base: `viam-api/proto/viam/component/base/v1/base.proto:12-75` define MoveStraight, Spin, SetPower, SetVelocity, Stop, IsMoving, DoCommand, GetStatus, GetGeometries, Get3DModels, GetProperties. SetVelocity usa Vector3 linear (mm/s) e angular (graus/s) (`base.proto:~125`); MoveStraight (mm, mm/s) e Spin (graus, graus/s) são bloqueantes (`viam-rdk/components/base/base.go:132-141`).
- GetProperties devolve só `TurningRadiusMeters`, `WidthMeters`, `WheelCircumferenceMeters` (`components/base/properties.go:7-30`). O comentário diz que raio 0 vale para diferencial/omni/mecanum e raio não nulo para Ackermann/crab/4WS. A única implementação wheeled retorna raio 0.0 (`components/base/wheeled/wheeled_base.go:559`). Grep por "ackermann" no rdk: sem implementação de base Ackermann encontrada (grep sem resultado em .go/.md). Pernas: não há componente de base com pernas nem de quadrúpede no rdk (lista de `components/`). Ou seja, a base é uma abstração de corpo rígido planar de diferencial; Ackermann só é "sinalizado" por uma propriedade, sem semântica de restrição (ex.: como SetVelocity se comporta se vy != 0 num carro) [a confirmar na doc].
- Cada método tem `extra` (Struct) para argumentos fora do contrato.

## 2. Evolução dos protos
- Pacotes versionados `viam.component.base.v1`; todas as requisições têm `google.protobuf.Struct extra = 99` (`base.proto:86,99,108,121,134`), a válvula de escape para parâmetros específicos de driver (sem tipo, sem checagem).
- Buf: `viam-api/buf.yaml` com lint STANDARD (exceções) e `breaking: use FILE` (exceto EXTENSION_NO_DELETE, FIELD_SAME_DEFAULT). CI roda buf-breaking contra main, pulável com o label "allow breaking" (`.github/workflows/pullrequest.yml:38-40`). Ou seja, quebra é possível por decisão de PR; não há política pública de depreciação/compat nos arquivos lidos [a confirmar].
- Funções Go marcadas `Deprecated` (ex.: `FromDependencies`, `base.go:157`) mostram quebras suaves na SDK.

## 3. Configuração do robô
- JSON único: `config.Config` com Modules, Remotes, Components, Services, Processes, Packages, Jobs... (`viam-rdk/config/config.go:31-45`). Cada recurso: `name`, `api`, `model`, `attributes`, `depends_on`, `frame` (`resource/config.go:49-66`).
- Model triplet `namespace:família:nome` (`resource/model.go:80-122`), ex. `rdk:builtin:wheeled`.
- Validate() do recurso retorna dependências obrigatórias e opcionais (`resource/config.go:260-352`): resolução de grafo de dependências em tempo de configuração.
- Frame system: `frame` por recurso (`LinkConfig`) forma a árvore de referenciais usada por motion/motionplan.
- Portar para outro corpo = trocar o `model` e `attributes` de componentes (é a ideia de "portar só com config", mas só quando existe um modelo para aquele hardware com a mesma API).

## 4. Módulos, registro, ciclo de vida
- Módulo = executável separado falando gRPC por socket Unix (TCP opcional) com o viam-server (`config/module.go:33-63`: executable_path, type local/registry, module_id, env, first_run_timeout). Código: `viam-rdk/module/`, `module/modmanager/`.
- Registro de modelos via SDK; ciclo: construtor, `Reconfigure(ctx, deps, conf)`, `Close(ctx)` (`resource/resource.go:85-91`). Testes de módulo travado/crash existem (`module/testmodule_crash`, `testmodule_hang`).
- Registro público com `meta.json` e CLI (`cli/app.go:4021`); versão fixada na config (`"version": "1.9.0"`, docs.viam.com/reference/viam-server/). Campos do meta.json: [a confirmar].
- Módulos rodam como processos com os privilégios do viam-server; não achei sandbox além de `-untrusted-env` (bloqueia processes/shell; docs.viam.com/reference/viam-server/).

## 5. Requisitos do app e checagem antes de instalar
- Não encontrei equivalente a app.yaml com requires/optional nem checagem app x robô antes de instalar. O que existe: (a) dependências entre recursos (`depends_on`, obrigatórias/opcionais) checadas em tempo de configuração do robô, não de aplicativo; (b) módulo do registro declara modelos que implementa. O "app" no Viam é um script SDK que descobre falhas em runtime (erro de chamada a recurso inexistente). Existe a noção de "applications" no meta.json do registro (apps web hospedados) [a confirmar]; nada sobre requisitos de capacidade. Conclusão: lacuna confirmada em nível de código; verificar docs do registry antes de afirmar em público.

## 6. Segurança
- Sessões: `viam-rdk/session/doc.go` (leitura integral do cabeçalho). Cliente abre sessão (StartSession/SendSessionHeartbeat em robot.proto), envia header `viam-sid`; janela default 2 s, configurável de 30 ms a 1 min; quando expira o servidor faz Stop em recursos "safety monitored" usados por aquela sessão e em mais nenhum. Marcação por método via extensão proto `common.v1.safety_heartbeat_monitored` (`viam-api/proto/viam/common/v1/common.proto:229-232`), usada em 23 ocorrências (ex.: gantry, button, switch, testecho). Sessão é opt-in no protocolo ("se o SDK não abre sessão e desconecta, o servidor não para nada", doc.go).
- Observação: o grep mostrou a marcação em button/gantry/switch; confirmar se base/motor/arm estão marcados [a confirmar; amostra do grep limitada a 6 linhas].
- Limites de velocidade/torque/zona no sistema: não encontrei guardião central. Limites ficam em atributos de cada driver (ex.: max_rpm) e no motionplan (colisão, obstáculos).
- E-stop: grep por estop/emergency em rdk/api: nenhum e-stop de protocolo (só aparições irrelevantes em código de malha). O Stop de `local_robot.go:405-420` itera Actuators e chama Stop (usado no encerramento/parada geral).
- Posse de recursos: não há lock/exclusividade entre apps; qualquer cliente autenticado pode chamar qualquer recurso. Sessões protegem só contra desaparecimento do cliente. O próprio módulo roda sem barreira (pode comandar hardware direto).
- Autenticação: tokens/segredo no `/etc/viam.json`; TLS via gRPC.

## 7. Transporte e nuvem
- gRPC (+ WebRTC para NAT traversal e streaming, `gostream/`), gRPC-web. Viam-server busca config a cada 15 s quando online, e usa cópia local em cache que não expira se offline (docs.viam.com/reference/viam-server/). Do v1.14.0 também guarda token em `~/.viam/grpc/`.
- Offline funciona para operar; configuração remota, fragments, dados, ML training, registro e teleop dependem da nuvem Viam (cloud app é fechado). Funcionário no HN: nuvem opcional, consumo pago (https://news.ycombinator.com/item?id=33171076).

## 8. Licença, governança, negócio
- RDK: AGPL-3.0 (`viam-rdk/LICENSE`). API e Python SDK: Apache-2.0. A AGPL é barreira para fabricantes que embarcam o servidor em produto fechado (sem licença comercial) [a confirmar oferta de licença dupla].
- Governança: empresa única (Viam Inc., fundador Eliot Horowitz ex-MongoDB, https://thestack.technology/viam-robotics-revolution-eliot-horowitz/). Os protos evoluem por PR interno; não vi comitê, RFC ou conformance suite. Um "padrão" de fato, não aberto de direito.
- Negócio: plataforma de nuvem (config remota, dados, ML, fleet, registro) cobrada por uso.

## 9. Críticas
- HN "Viam: Modern robotics platform" (https://news.ycombinator.com/item?id=33171076, 43 pts): contingencies (7 anos de robôs) não via o caso de uso real e dizia que a indústria valoriza confiabilidade e custo; throwaway2016a teme "bricked IoT" se a empresa fechar; ducktective resumiu como "ROS as-a-web-service"; contingencies notou exigência de internet. Resposta da Viam: internet opcional, config em cache.
- Reddit: old.reddit.com bloqueado para o fetch (erro do cliente); não coletado [a confirmar].
- Agregador rfp.wiki (baixa confiança, 30%): curva de aprendizado de conceitos (fragments, frames), rollout/rollback parcialmente manual, quase sem reviews de terceiros (https://www.rfp.wiki/artificial-intelligence/robotics-ai-development-platforms/viam).
- Observações próprias do código: `extra` sem tipo, sessão opt-in, base sem Ackermann/pernas.

## 10. O que o Viam já cobre dos 5 diferenciais do v2
| Diferencial | Viam | Evidência |
|---|---|---|
| 1. Abstração por capacidade | Parcial. Abstração por tipo de componente/API (base, arm...), não por capacidade declarada com semântica/limites; base rígida planar | `base.proto`, `properties.go` |
| 2. Compatibilidade app x robô antes de instalar | Não (só deps entre recursos na config e erro em runtime) | `resource/config.go:260-352`; [a confirmar docs registry] |
| 3. Portar só com config | Parcial/forte quando existe modelo da mesma API: troca `model`+`attributes`. Falha para corpos que a API não representa (pernas, Ackermann) | `config.go`, `model.go` |
| 4. Segurança no sistema, fora do app | Parcial: heartbeat de sessão no servidor, opt-in, marcação por método. Sem e-stop, sem limites centrais, sem posse exclusiva; módulos sem sandbox | `session/doc.go`, `common.proto:229` |
| 5. Aberto / educação | Parcial: código aberto mas AGPL no núcleo, governança de empresa única, nuvem fechada; educação é alvo secundário (makers via Raspberry Pi, [a confirmar]) | LICENSE, HN |

## O que copiar
- Heartbeat de sessão com janela configurável e "para só o que aquela sessão usou"; marcação de método seguro na própria definição do contrato (opção proto).
- Model triplet namespace:família:nome; `Validate()` devolvendo deps obrigatórias e opcionais; Reconfigure/Close como ciclo de vida.
- Config em cache que não expira (offline-first); buf breaking no CI.
- Módulos como processos isolados por gRPC.

## O que evitar
- `extra` (Struct sem tipo) como válvula de escape: vira contrato implícito; preferir extensões tipadas e versionadas.
- Sessão opt-in: o guardião deve atuar mesmo sem cooperação do app.
- Propriedade única "raio de giro" para cobrir Ackermann/pernas.
- Núcleo AGPL e governança de empresa única; dependência de nuvem para o fluxo normal.
- Escape de quebra por label de PR sem política de compatibilidade formal.

## Referências
- `viam-rdk/session/doc.go`, `session/context.go:27-79`, `components/base/{base.go,properties.go}`, `resource/{config.go,model.go,resource.go}`, `config/{config.go,module.go}`, `robot/impl/local_robot.go:405-420`
- `viam-api/buf.yaml`, `.github/workflows/pullrequest.yml:38`, `proto/viam/component/base/v1/base.proto`, `proto/viam/common/v1/common.proto:229`
- https://docs.viam.com/reference/viam-server/ ; https://news.ycombinator.com/item?id=33171076 ; https://www.rfp.wiki/artificial-intelligence/robotics-ai-development-platforms/viam ; https://thestack.technology/viam-robotics-revolution-eliot-horowitz/
