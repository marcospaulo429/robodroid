# ext.action.whole_body 1.0

Blocos de ação de corpo inteiro (base, altura e juntas), para VLAs e skills. Contrato:
`ext/v1/whole_body.proto`. Decisão: ADR-0016.

## Parâmetros
| Nome | Tipo/unidade | Obrigatório |
|---|---|---|
| `embodiment` | texto (ex.: `g1_dex3`) | sim |
| `rate_hz` | Hz | sim |

## Semântica
- Exige lease de `robot`.
- MUST executar um passo por ciclo de controle. `step_dt_s` diferente de `1/rate_hz` →
  `INVALID_ARGUMENT`: reamostrar em silêncio mudaria a política.
- Todo passo passa pelo guardião, que pode cortar nos limites. `steps_limited` conta os cortes: num
  experimento, valor > 0 significa que não foi a ação da política que rodou.
- Grupo ou altura ausente = manter. Bloco esgotado sem sucessor = base parada e postura mantida
  (**nunca** juntas em zero: num humanoide isso é um movimento, não uma parada).

## Testes
W1 passos chegam ao atuador sem alteração dentro dos limites; W2 NaN, grupo ou tamanho errado e
`dt` errado são recusados sem mover; W3 app morto entre blocos → base para e postura fica;
W4 lease só de `base` → `LEASE_NOT_OWNER`.
