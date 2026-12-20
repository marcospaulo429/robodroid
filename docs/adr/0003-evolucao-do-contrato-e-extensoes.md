# ADR-0003 — Evolução só aditiva, extensões com promoção, versão do padrão em major.minor

- Status: aceito (a revisar)
- Data: 2026-12-19
- Perguntas: RQ6, RQ7 · Atributos: evolução sem quebra, implementações independentes

## Contexto
Meta: app de 2027 roda em robô de 2035. Evidência: Viam usa `buf breaking` no CI mas permite
quebrar com um rótulo e põe um `extra` (Struct sem tipo) em todo request; Player marcou interfaces
como DEPRECATED e quebrou compatibilidade em releases; YARP remove devices depreciados após
alguns releases; OpenXR tem registro XML com extensões KHR/EXT/vendor e `promotedto`; AIDL
estável do Android congela versões. Ver `02-viam.md`, `01-hal-historica.md`, `07-…`.

## Alternativas
| Alternativa | Quem | Prós | Contras |
|---|---|---|---|
| Versões com quebra (semver major frequente) | Player, VDA 5050 1.x→2.x | Liberdade de redesenho | Apps antigos morrem; fragmentação |
| Só aditivo + campo livre `extra` | Viam | Flexível | `extra` vira canal sem contrato; quebra ainda possível via rótulo |
| Só aditivo + extensões registradas + promoção | OpenXR, Vulkan, AIDL estável | Estável e extensível com rastreio | Exige registro e disciplina |

## Decisão
1. IDL pública (`.proto`) **só cresce por adição** dentro de um major; campos removidos ficam
   `reserved`; checagem automática de quebra no CI **sem exceção por rótulo**.
2. **Sem campo `extra` livre.** O que é específico de fabricante vai numa extensão
   `x.<vendor>.*` registrada, com esquema.
3. Extensões seguem o ciclo `x.<vendor>` → `ext` → `core`, com `promoted_to`/`deprecated_since`.
   Promover a `core` exige **duas implementações independentes e um app real**.
4. Padrão versionado em `major.minor`; o major aparece no pacote da IDL (`robodroid.v1`).
   Um major convive com o anterior por um **tempo mínimo de suporte declarado** (proposta: 5 anos).
5. `robot.yaml` e `app.yaml` têm `schema` obrigatório (lição do OM1) e esquema publicado
   (JSON Schema), validado por ferramenta — no estilo devicetree bindings do Zephyr.

## Lições que pesaram
Player quebrou compatibilidade em minor; Viam deixa escapar quebras; VDA 5050 2.0 exigiu migração
de toda a frota. OpenXR mostrou que dá para crescer anos sem quebrar.

## Trade-offs aceitos
Erros de desenho ficam para sempre dentro de um major. Mitigação: período "provisório"
(`ext`) antes de virar `core`.

## O que validar depois
Rodar a checagem de quebra entre versões na PoC; contar mudanças de esquema por robô novo.
