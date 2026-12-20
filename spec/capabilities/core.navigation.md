# core.navigation 1.0

L2, intenção (ADR-0008). Contrato: `navigation.proto`. Recurso de lease: `base`.
MUST: o robô que declara `core.navigation` também declara `core.localization` e
`core.motion.base`.

## Parâmetros
| Nome | Tipo/unidade | Obrigatório |
|---|---|---|
| `dynamic_obstacles` | bool (desvia de obstáculos não mapeados) | sim |
| `max_speed_mps` | m/s | sim |
| `features` | `follow_path` | opcional |

## Semântica
`StartGoTo` leva o robô à pose em `map` por um caminho escolhido pelo robô, desviando de
obstáculos se `dynamic_obstacles`. Comandos passam pelo guardião como qualquer outro
(o planejador não é exceção). Recuperações são reportadas em `recoveries`.

## Testes
N1 objetivo alcançável → `SUCCEEDED` dentro da tolerância; N2 objetivo dentro de obstáculo →
`GOAL_UNREACHABLE`; N3 lease perdido no meio → `PREEMPTED` e parada; N4 sem localização →
`NOT_LOCALIZED`.
