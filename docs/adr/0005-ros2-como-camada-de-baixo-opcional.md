# ADR-0005 — ROS 2 é a camada de baixo de referência, não um requisito do padrão

- Status: aceito (a revisar; topologia e transporte em ADR-0009)
- Data: 2026-12-19
- Perguntas: RQ8 · Hipótese H8 · Atributos: amplitude de hardware, portar fácil

## Contexto
O v2 coloca ROS 2 como "kernel" obrigatório. Mas o padrão deve cobrir kits educacionais sem ROS
(micro:bit, ESP32, LEGO). Evidência (`03-ros2.md`): ROS 2 tem dores conhecidas (descoberta DDS
multicast, executors, curva); Lyrical Luth (LTS, mai/2026, até 2031, Gazebo Jetty) é a distro
vigente; rmw_zenoh não suporta `ROS_AUTOMATIC_DISCOVERY_RANGE`. YARP e ros_control mostram o
custo de prender o contrato a uma pilha.

## Alternativas
| Alternativa | Prós | Contras |
|---|---|---|
| ROS 2 obrigatório (v2) | Reuso enorme (Nav2, MoveIt, ros2_control) | Exclui kits sem ROS; padrão herda dores e ciclo de vida do ROS |
| Sem ROS (contrato próprio até o hardware) | Leve | Reinventa navegação/manipulação; afasta robôs reais |
| ROS 2 como um dos backends, via contrato de adaptador | Reuso onde existe, liberdade onde não | Dois caminhos para manter |

## Decisão
O padrão define o contrato app↔runtime e o contrato runtime↔adaptador. **ROS 2 é o adaptador de
referência** (genérico, guiado pelo `robot.yaml`) e a base recomendada para robôs de aplicação.
Kits sem ROS entram por adaptadores próprios (serial/BLE/Wi-Fi). Capacidades de alto nível
(navigation, arm) podem exigir ROS 2 na implementação de referência, mas isso não aparece no
contrato do app. Distro de referência da PoC: **ROS 2 Lyrical Luth + Gazebo Jetty**.

## Lições que pesaram
Pilhas que viraram o contrato (YARP, ros_control) não saíram do seu nicho de linguagem/middleware.

## Trade-offs aceitos
Navegação e braço sem ROS ficam como implementação do fabricante. Duas famílias de adaptador.

## O que validar depois
Um robô ROS 2 e um kit sem ROS rodando o mesmo app do perfil `edu-basic`.
