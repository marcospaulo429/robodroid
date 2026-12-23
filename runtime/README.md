# robod — o "Android para Robôs" rodando no robô

`robod` fica entre o app e o robô. O app fala o contrato [`robodroid.v1`](../spec/proto) (gRPC);
o `robod` fala com o hardware pelo adaptador ROS 2. A segurança fica no `robod`, não no app.

```
app ──gRPC──> robod [ lease · e-stop · guardião ] ──ROS 2──> cmd_vel / odom / scan
```

**Estado:** testado com robô simulado em software e com um nó ROS 2 (Humble) que imita a base.
**Ainda não testado em robô real.**

## Tutoriais

- [Ligar um robô novo](../docs/tutoriais/novo-robo.md)
- [Criar um app](../docs/tutoriais/novo-app.md)

## Limites que você precisa saber

- **O e-stop por software não é um dispositivo de segurança certificado.** Tenha como cortar a
  energia na mão.
- O driver da sua base precisa parar sozinho se `cmd_vel` sumir (watchdog). Se o `robod` ou o
  computador travar, é ele que para o robô. Teste: mate o `robod` com o robô suspenso.
- **Parada por obstáculo é opcional** (`safety.obstacle_stop` no manifesto) e só vê o que o sensor vê. Sem ela, o
  guardião só para se o sensor parar de mandar dados.
- Não há autenticação de app nem TLS. Por padrão o `robod` só aceita conexões da própria
  máquina; `--listen 0.0.0.0:50051` abre para a rede (só em rede confiável).
- Implementado: `core.safety`, `core.motion.base`, `core.sensing.range` em qualquer adaptador. Com o
  adaptador de simulador, também `core.localization`, `core.navigation`, `core.sensing.camera`, `ext.places`,
  `ext.state.joints`, `ext.action.whole_body` e `ext.skill`. **Não** implementado: `go_to_local_pose` e
  navegação pelo ROS 2 (Nav2). O `robod` não anuncia o que não executa.
- Outro hardware sem ROS 2: escreva um adaptador em `robod/adapters/` (ver a classe `Adapter`).

## Simuladores

O simulador importa [`bridge/robodroid_bridge.py`](../bridge/robodroid_bridge.py) (um arquivo, só biblioteca
padrão) e chama `tick(estado)` a cada ciclo. Para experimentar sem simulador:

```
PYTHONPATH=bridge python3 bridge/fake_sim.py --port 7200
./robodroid run robots/g1-weg.robot.yaml --adapter sim --skills apps
```

`lockstep` (padrão) para o tempo simulado enquanto ninguém comanda; `realtime` deixa o mundo andar.
Um `robod` por episódio. `ROBODROID_BRIDGE=host:porta` troca o endereço da ponte.
