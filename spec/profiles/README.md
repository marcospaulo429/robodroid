# Perfis — v0.1

Um perfil agrupa capacidades; o app normalmente declara só o perfil (`profile: edu-basic@1`)
e usa `requires` para exceções (ADR-0002). Limite: ~5 perfis no total.

| Perfil | Para quem | Arquivo |
|---|---|---|
| `edu-basic@1` | robôs educacionais, base + sensor de distância | [edu-basic.yaml](edu-basic.yaml) |
| `amr-nav@1` | AMRs com lidar, localização e navegação | [amr-nav.yaml](amr-nav.yaml) |

Próximos candidatos (fora da v0.1): `edu-vision@1` (câmera), `manip-basic@1` (braço + garra).

Regra de evolução: um perfil `@N` nunca muda; mudança = `@N+1`.
