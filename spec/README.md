# Especificação Robodroid v0.1 (rascunho)

Status: **rascunho da Fase 4**. Nada foi implementado nem testado em robô. Decisões que
originaram cada parte: `docs/adr/` (índice em `docs/decisoes.md`).

## Linguagem normativa
MUST, MUST NOT, SHOULD, SHOULD NOT e MAY têm o sentido do RFC 2119 / RFC 8174. Textos em
português; identificadores em inglês.

## Aviso de segurança (normativo, ADR-0004)
> Este padrão e suas implementações de referência não são segurança funcional certificada e não
> declaram conformidade com IEC 61508, ISO 13849, ISO 10218, ISO/TS 15066, ISO 13482, ISO 3691-4
> nem IEC 61800-5-2. O guardião é uma camada de mitigação em software; a segurança de pessoas
> depende de e-stop e proteções de hardware certificados e da avaliação de risco do
> fabricante/integrador.

## Estrutura
| Caminho | Conteúdo | ADR |
|---|---|---|
| `proto/robodroid/v1/` | contrato (protobuf, pacote `robodroid.v1`) | 0003, 0009 |
| `schema/robot.schema.json` | esquema do `robot.yaml` | 0011 |
| `schema/app.schema.json` | esquema do `app.yaml` | 0002 |
| `check.md` | algoritmo normativo do `robo check` e gramática das restrições | 0002 |
| `capabilities/` | fichas normativas das capacidades `core.*` | 0002 |
| `profiles/` | perfis `edu-basic@1` e `amr-nav@1` | 0002 |
| `examples/` | manifestos de 4 robôs e 4 apps | — |
| `conformance/check-cases.yaml` | conjunto rotulado para a métrica M4 | 0006, 0012 |

## Contrato
| Arquivo | Serviço | Capacidade |
|---|---|---|
| `common.proto` | — | tipos, erros, `LeaseUse` |
| `runtime.proto` | `RuntimeService` | sempre presente |
| `safety.proto` | `LeaseService`, `EstopService`, `GuardianService` | `core.safety` (sempre presente) |
| `motion_base.proto` | `MotionBaseService` | `core.motion.base` (L0 + L1) |
| `sensing_range.proto` | `RangeSensingService` | `core.sensing.range` |
| `localization.proto` | `LocalizationService` | `core.localization` |
| `navigation.proto` | `NavigationService` | `core.navigation` (L2) |

Regras do contrato:
- MUST: só mudanças aditivas dentro de `v1`; campo removido vira `reserved`.
  Checagem automática com `buf breaking` na categoria `FILE` (`buf.yaml`).
- MUST: `buf lint` com o conjunto `STANDARD` sem erros.
- MUST NOT: campos livres (`google.protobuf.Struct`, `Any`) no contrato público.
- Bindings normativos (ADR-0009): gRPC e Connect (JSON sobre HTTP). Ações longas usam
  `Start*` (unário) + `Watch*` (server streaming) + `Cancel*`, que funcionam nos dois.
- Todo comando que move ou altera o robô leva `LeaseUse`.

## Ainda não coberto na v0.1
Braço (`core.manipulation.arm`), câmera (`core.sensing.camera`), áudio, gerenciamento de apps
(install/run/stop/logs) e o mapeamento das capacidades para ferramentas MCP (ADR-0010).
Ver `docs/fase4-especificacao.md`.
