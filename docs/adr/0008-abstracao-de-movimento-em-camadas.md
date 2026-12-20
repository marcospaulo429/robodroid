# ADR-0008 — Movimento em três camadas: velocidade com envelope, manobras com objetivo, intenção

- Status: aceito (a revisar; hipótese central a validar na PoC)
- Data: 2026-12-19
- Perguntas: RQ2 · Hipótese H2 · Atributos: portabilidade (prioridade 1), simplicidade

## Contexto
No v2, o app "desviar" usa `turn(90)`, que um Ackermann não executa → `UNSUPPORTED_MOTION`, o que
contradiz "zero linhas em quatro bases". Evidência (`06-runtimes-ia-locomocao.md`, `02-viam.md`,
`03-ros2.md`, `01-hal-historica.md`):
- Viam: base planar com SetVelocity/MoveStraight/Spin; só expõe raio de giro em GetProperties,
  sem semântica de restrição — **o mesmo problema, não resolvido**.
- Spot SDK: velocidade e objetivo de pose SE2 no mesmo builder; o robô resolve a marcha.
- Nav2: troca planner/modelo de movimento por cinemática (Smac Hybrid-A*, MPPI Ackermann/Omni,
  rotation shim).
- Myro/Pyro e kits educacionais: verbos de alto nível (`forward`, `turn`).
- LeRobot/UniCon: nível de junta/ação → código preso ao corpo.

## Alternativas
| Alternativa | Quem | Prós | Contras |
|---|---|---|---|
| Só velocidade do corpo | v2, Viam SetVelocity, Unitree Move | Universal para corpos planares | `turn(90)` impossível em Ackermann; app precisa conhecer cinemática |
| Só intenção (go_to) | Nav2, OM1 | Independe do corpo | Exige mapa/localização; ruim para educação e reação rápida |
| App adapta pelo manifesto | — | Explícito | Quebra a promessa de "zero linhas" |
| Camadas com semântica de objetivo | Spot (velocidade + pose SE2) | "zero linhas" para manobras | Serviço por cinemática é mais complexo |

## Decisão
`core.motion.base` tem três camadas:
- **L0 — velocidade do corpo com envelope** `set_velocity(vx, vy, wz)`, garantida em todo corpo
  planar. O serviço **projeta** o pedido no envelope declarado (`holonomic`, `can_rotate_in_place`,
  `min_turn_radius_m`, limites) e devolve o comando aplicado com `limited=true` e o motivo.
  Comando expira (watchdog do guardião).
- **L1 — manobras com semântica de objetivo** `turn_by(θ)`, `turn_to(heading)`, `advance(d)`,
  `go_to_pose(x, y, θ)` locais. Garante a **pose final** (com tolerância declarada), não o
  caminho. O resultado informa a estratégia (`in_place`, `three_point`, `arc`, `gait`). Sem espaço
  → erro tipado `NEEDS_CLEARANCE`. São ações longas (objetivo/progresso/cancelamento).
- **L2 — intenção** `go_to`, `follow_path`: só com `core.navigation` + `core.localization`
  declarados.
L0 e L1 fazem parte do perfil mínimo; L2 é capacidade separada. O SDK educacional expõe L1 com
nomes simples (`forward`, `turn`).

## Por quê
Mantém "zero linhas" para o que importa (a pose final), deixa a cinemática dentro do serviço
(como Spot/Nav2) e não esconde a diferença: o resultado diz como foi feito.

## Lições que pesaram
Viam e o v2 caíram no mesmo buraco (velocidade sem semântica de objetivo). Abstração em junta
(LeRobot/UniCon) prende ao corpo. Linguagem natural (OM1) é imprecisa para controle.

## Trade-offs aceitos
"Zero linhas" vale se o app não presumir que `turn` não desloca o robô; a especificação deixa isso
escrito. Implementar L1 para Ackermann (curva de 3 pontos) e pernas exige trabalho no adaptador
de referência.

## O que validar depois
"Desviar" e "ir até X" nas quatro bases, zero diff; taxa de `NEEDS_CLEARANCE`; erro de pose final.
