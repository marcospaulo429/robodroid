# ADR-0002 — Capacidades nomeadas, versionadas e parametrizadas; perfis por cima

- Status: aceito (a revisar)
- Data: 2026-12-19
- Perguntas: RQ1, RQ5 · Hipótese H3 · Atributos: portabilidade, evolução, simplicidade

## Contexto
O v2 usa capacidades como strings booleanas (`sensing.range`). A pesquisa mostrou:
ninguém versiona capacidades com semântica de compatibilidade (osrf/capabilities só versiona o
formato do YAML; rocon usa versão do pacote; SkiROS2 não versiona); nenhum dos repositórios
analisados tem requisitos paramétricos; Android tem features booleanas + `required`, e só
`glEsVersion` é paramétrico; Matter tem *clusters* com `revision` e *feature bits* e *device
types* (perfis). Ver `docs/pesquisa/04-capacidades-e-apps.md` e `07-padroes-abertos-analogos.md`.

## Alternativas consideradas
| Alternativa | Quem fez | Prós | Contras |
|---|---|---|---|
| String booleana | v2, Android uses-feature | Simples | Não distingue ultrassom de 15° de LiDAR 360°; compatibilidade falsa |
| Tipo de mensagem como interface | osrf/capabilities, rocon | Casa com ROS | Só assinatura, sem faixas nem semântica; preso ao ROS 1 |
| Ontologia formal (OWL) | SkiROS2, IEEE 1872.2, Capability/Skill I4.0 | Semântica rica, raciocínio | Pesado para professores e fabricantes de kit; baixa adoção fora da academia |
| Nome + versão + parâmetros tipados + perfis | Matter (clusters/device types), Vulkan profiles | Expressivo e ainda declarativo | Exige registro e revisão de nomes |

## Decisão
1. Capacidade = **nome estável** (`core.motion.base`, `core.sensing.range`, extensões
   `ext.*` e `x.<fabricante>.*`) + **versão `major.minor`** + **parâmetros tipados com unidade**
   (`fov_deg`, `max_range_m`, `payload_kg`, `holonomic: bool`…) + **feature flags**.
2. Cada capacidade tem uma **ficha normativa** no registro: semântica, unidades SI, referencial
   (REP-103), parâmetros, erros, testes de conformidade. Um nome nunca muda de significado.
3. App declara `requires`/`optional` com **faixas de versão** e **restrições de parâmetros**
   (`core.sensing.range: {version: ">=1.0 <2", fov_deg: ">=180"}`). `required` é o padrão.
4. **Perfis** nomeados (ex.: `edu-basic`, `edu-vision`, `amr-nav`, `manip-basic`) agrupam
   capacidades; o app normalmente declara um perfil, e `requires` fica para exceções.
   Começar com no máximo ~5 perfis.
5. `ontology_iri` opcional em cada ficha, para alinhar com IEEE 1872.2 / I4.0 sem obrigar ninguém.

## Lições que pesaram
- Bluetooth/OpenGL: opcionalidade demais sem perfis fragmentou o ecossistema.
- Player: gaveta "opaque" virou lixeira de coisas sem padrão → extensões `x.<vendor>` rastreadas.
- rocon: curinga `rocon:/` em tudo tornou a compatibilidade inútil.

## Trade-offs aceitos
Mais complexo que strings; precisa de governança de nomes (ADR-0007). Professores não veem
isso: usam perfis.

## O que validar depois
Matriz apps × robôs sem falso positivo (métrica do v2); estabilidade do esquema após o 3º robô.
