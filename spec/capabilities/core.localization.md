# core.localization 1.0

Pose do robô em `map`. Contrato: `localization.proto`. Decisão: ADR-0011.

## Parâmetros
| Nome | Tipo/unidade | Obrigatório |
|---|---|---|
| `method` | `map_based` \| `slam` \| `beacons` \| `gnss` | sim |
| `three_d` | bool | sim |
| `typical_accuracy_m` | m | SHOULD |

## Semântica
`localized = false` quando a pose não é confiável (ex.: AMCL divergente); a navegação MUST
recusar objetivos com `NOT_LOCALIZED` nesse estado. `SetInitialPose` exige lease de `base`.

## Testes
L1 após `SetInitialPose` correto, `localized = true` em ≤ 5 s [a calibrar]; L2 robô
sequestrado em simulação → `localized` vira `false` ou a covariância cresce.
