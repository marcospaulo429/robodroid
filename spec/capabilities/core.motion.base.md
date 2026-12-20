# core.motion.base 1.0

Base móvel planar. Contrato: `motion_base.proto`. Decisão: ADR-0008. Recurso de lease: `base`.
Referencial: `base_link` (x à frente, y à esquerda, z para cima); odometria em `odom` (REP-105).

## Parâmetros
| Nome | Tipo/unidade | Obrigatório |
|---|---|---|
| `locomotion` | `differential` \| `ackermann` \| `omni` \| `legged` \| `tracked` \| `other` | sim |
| `holonomic` | bool | sim |
| `can_rotate_in_place` | bool | sim |
| `min_turn_radius_m` | m (0 se gira no lugar) | sim |
| `max_vx_mps` | m/s | sim |
| `max_reverse_vx_mps` | m/s (0 = sem ré) | sim |
| `max_vy_mps` | m/s | se `holonomic` |
| `max_wz_radps` | rad/s | sim |
| `max_linear_accel_mps2` | m/s² | sim |
| `max_angular_accel_radps2` | rad/s² | sim |
| `l1_tolerance_xy_m` | m | sim |
| `l1_tolerance_theta_rad` | rad | sim |

Coerência (MUST, senão o manifesto é inválido): `can_rotate_in_place` ⇒
`min_turn_radius_m == 0`; `holonomic: false` ⇒ `max_vy_mps` ausente ou 0.

## Semântica
- **L0 `SetVelocity`** (MUST): o pedido é **projetado** no envelope, nesta ordem: descartar
  `vy` se não holonômico → `wz` compatível com o raio mínimo dado `vx` → ré → velocidade
  máxima → aceleração → limites do guardião. A resposta traz `applied`, `limited` e os
  motivos. Corpo sem giro no lugar e `vx == 0`, `wz != 0` → `applied.wz = 0`,
  `NO_ROTATE_IN_PLACE`.
- **L1 `StartManeuver`** (MUST: `turn_by`, `turn_to`, `advance`; SHOULD: `go_to_local_pose`):
  garante a pose final dentro de `l1_tolerance_*`, não o caminho. Informa a estratégia.
  Se a manobra exige espaço que o robô sabe não ter → `NEEDS_CLEARANCE` na aceitação ou
  durante a execução. Uma manobra por vez; nova manobra ou `SetVelocity` preempta a atual.
  Variante do `oneof` que o robô não conhece ou não implementa → `UNSUPPORTED` (MUST),
  nunca ignorar em silêncio.
- **`Stop`**: parada controlada; não exige ser dono do lease.
- **Odometria** (MUST): `WatchOdometry` ≥ 10 Hz.

## Erros
`LEASE_*`, `ESTOPPED`, `SAFETY_BLOCKED`, `NEEDS_CLEARANCE`, `INVALID_ARGUMENT`.

## Testes de conformidade (nível 2)
| ID | Caso | Esperado |
|---|---|---|
| B1 | `vy = 0.2` em diferencial | `applied.vy = 0`, `NON_HOLONOMIC` |
| B2 | `vx = 0, wz = 1` em Ackermann | `applied.wz = 0`, `NO_ROTATE_IN_PLACE` |
| B3 | `vx = 2 × max` | `applied.vx = max`, `SPEED` |
| B4 | `turn_by(π/2)` | erro final ≤ tolerância; estratégia `in_place` (diff) ou `three_point`/`arc` (Ackermann) |
| B5 | `advance(1.0)` | erro final ≤ tolerância |
| B6 | `turn_by(π)` em corredor estreito com Ackermann | `NEEDS_CLEARANCE` ou sucesso, nunca colisão |
| B7 | cancelar manobra | `CANCELLED`, robô parado |
