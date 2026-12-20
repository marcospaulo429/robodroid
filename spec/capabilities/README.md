# Registro de capacidades — v0.1

Cada capacidade tem uma ficha normativa (ADR-0002): nome, versão, semântica, parâmetros com
unidade, erros e testes de conformidade. **Um nome nunca muda de significado.** Mudança
incompatível = nova major.

| Capacidade | Versão | Serviço | Ficha |
|---|---|---|---|
| `core.safety` | 1.0 | `LeaseService`, `EstopService`, `GuardianService` | [core.safety.md](core.safety.md) |
| `core.motion.base` | 1.0 | `MotionBaseService` | [core.motion.base.md](core.motion.base.md) |
| `core.sensing.range` | 1.0 | `RangeSensingService` | [core.sensing.range.md](core.sensing.range.md) |
| `core.localization` | 1.0 | `LocalizationService` | [core.localization.md](core.localization.md) |
| `core.navigation` | 1.0 | `NavigationService` | [core.navigation.md](core.navigation.md) |

Prefixos: `core.` (normativo, na suite), `ext.` (registrado, opcional), `x.<fabricante>.`
(privado). Promoção `x` → `ext` → `core` exige 2 implementações independentes e 1 app
(ADR-0003). Cada ficha MAY ter `ontology_iri` (IEEE 1872.2), sem obrigação.
