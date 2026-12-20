# core.sensing.range 1.0

Distâncias (lidar 2D, sonar, ToF, IR). Contrato: `sensing_range.proto`. Várias instâncias
permitidas (lista com `name` no `robot.yaml`).

## Parâmetros
| Nome | Tipo/unidade | Obrigatório |
|---|---|---|
| `kind` | `lidar_2d` \| `sonar` \| `tof` \| `infrared` | sim |
| `fov_deg` | graus | sim |
| `min_range_m`, `max_range_m` | m | sim |
| `beams` | inteiro | sim |
| `rate_hz` | Hz | sim |
| `frame` | texto (referencial) | sim |

## Semântica
Feixes em ordem anti-horária a partir de `angle_min_rad`; `NaN` = sem leitura; `+inf` =
além do alcance. `header.stamp` é o instante da medida. Se o sensor for crítico
(`safety.sensor_staleness_s`), o guardião usa o mesmo carimbo de tempo.

## Testes
R1 taxa medida ≥ 90 % de `rate_hz`; R2 número de feixes = `beams`; R3 objeto a 1 m em
simulação medido com erro ≤ resolução declarada [a calibrar].
