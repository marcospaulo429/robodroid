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
| `core.sensing.camera` | 1.0 | `CameraService` | [core.sensing.camera.md](core.sensing.camera.md) |
| `ext.places` | 1.0 | `PlacesService` | [ext.places.md](ext.places.md) |
| `ext.state.joints` | 1.0 | `JointStateService` | [ext.state.joints.md](ext.state.joints.md) |
| `ext.action.whole_body` | 1.0 | `WholeBodyActionService` | [ext.action.whole_body.md](ext.action.whole_body.md) |
| `ext.skill` | 1.0 | `SkillService` | [ext.skill.md](ext.skill.md) |
| `x.sim.oracle` | — | nenhum: só o runtime o consulta | [ext.skill.md](ext.skill.md) |

Prefixos: `core.` (normativo, na suite), `ext.` (registrado, opcional), `x.<fabricante>.`
(privado). Promoção `x` → `ext` → `core` exige 2 implementações independentes e 1 app
(ADR-0003). Cada ficha MAY ter `ontology_iri` (IEEE 1872.2), sem obrigação.
