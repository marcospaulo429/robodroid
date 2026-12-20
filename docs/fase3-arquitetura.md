# Fase 3 — Síntese da arquitetura proposta (Robodroid v1, rascunho)

Data: 2026-12-19. Base: `docs/fase0-enquadramento.md`, `docs/pesquisa/` (índice em
`pesquisa/README.md`) e ADRs 0001–0012 (`docs/decisoes.md`).
**Nada aqui foi validado na prática.** Tudo é hipótese a testar na Fase 4 em diante, pelo
protocolo do ADR-0012.

## 1. O que é o Robodroid
Um **padrão aberto** (especificação + suite de conformidade) para que o mesmo app rode em robôs
de corpos diferentes. `robod`, `robo-sdk` e a CLI `robo` são **implementações de referência**,
não o padrão (ADR-0001).

## 2. Arquitetura em camadas

```
┌──────────────────────────────────────────────────────────────┐
│ Apps (Python/JS/qualquer linguagem; LLM/VLA também são apps) │  ADR-0010
│   app.yaml: requires/optional com faixas de versão e parâmetros│  ADR-0002
├──────────────── contrato robodroid.v1 (protobuf) ─────────────┤  ADR-0003
│   bindings: gRPC | Connect/JSON/WebSocket | ferramentas MCP    │  ADR-0009/0010
├──────────────────────────────────────────────────────────────┤
│ Runtime (robod de referência)                                  │
│   gerenciador de apps · check de compatibilidade (antes)       │
│   árbitro com leases (heartbeat) · serviços de capacidade      │  ADR-0004
│   movimento L0 velocidade · L1 manobras · L2 intenção          │  ADR-0008
├──────────────────────────────────────────────────────────────┤
│ Guardião: ÚNICO publicador para atuadores; envelope, prazos    │  ADR-0004
│   de validade de sensores, categorias de parada               │
├──────────────────────────────────────────────────────────────┤
│ Adaptador (binding do robot.yaml): ROS 2 de referência,        │  ADR-0005/0011
│   ou serial/BLE/Zenoh/micro-ROS/firmware próprio               │
├──────────────────────────────────────────────────────────────┤
│ Robô + E-STOP DE HARDWARE (fora do software, obrigatório)      │
└──────────────────────────────────────────────────────────────┘
```

Topologias: **T1** tudo embarcado; **T2** runtime num host e adaptador remoto (robôs
educacionais com microcontrolador); **T3** app no navegador (SHOULD). Funciona offline
(ADR-0012).

## 3. Decisões principais (resumo dos ADRs)
| ADR | Decisão em uma linha |
|---|---|
| 0001 | A especificação é o produto. |
| 0002 | Capacidades `core.` / `ext.` / `x.vendor.` com versão major.minor, parâmetros tipados com unidade e ficha normativa; perfis (edu-basic, edu-vision, amr-nav, manip-basic). |
| 0003 | Contrato só aditivo, sem campo `extra` livre; extensão promovida com 2 implementações + 1 app; 5 anos de suporte por major. |
| 0004 | E-stop de hardware → guardião único publicador → árbitro com leases → app isolado; aviso explícito de não certificação. |
| 0005 | ROS 2 Lyrical + Gazebo Jetty como adaptador de referência; não obrigatório. |
| 0006 | Suite de conformidade em 3 níveis (estático, comportamental, segurança) + selo. |
| 0007 | Apache-2.0 (código) + CC-BY 4.0 (texto), RFC público, DCO, fundação neutra depois (proposto). |
| 0008 | Movimento: L0 velocidade com envelope; L1 manobras com pose final garantida; L2 intenção exige navegação + localização. |
| 0009 | Protobuf; gRPC e Connect/JSON normativos; topologias T1/T2/T3. |
| 0010 | IA é app; capacidades viram ferramentas MCP filtradas pelo manifesto; segurança fora do prompt. |
| 0011 | `robot.yaml` em seções (identidade, capacidades, segurança, binding, geometria via URDF/SDF); REP-103/105. |
| 0012 | Validação por M1–M9 com baseline ROS 2; offline-first; plano de fim de vida; validar demanda. |

## 4. Diferencial (revisto após a pesquisa)
A ideia "um SDK com abstração por capacidade" **já existe** (Viam, YARP, Player, capabilities do
ROS 1). O que nenhum deles combina:

1. **Compatibilidade paramétrica antes de instalar**: `robo check` compara faixas de versão e
   parâmetros (envelope, carga, alcance), não só nomes. Viam não tem checagem app×robô
   (`pesquisa/02`); capabilities do ROS 1 e ROCon só casavam nomes (`pesquisa/04`).
2. **Segurança obrigatória e fora do app**: guardião único publicador + leases com heartbeat
   (modelo Spot). No Viam a sessão é opt-in e não há e-stop no contrato (`pesquisa/02`, `08`).
3. **Conformidade testável com selo**, como OpenXR/Vulkan/Android CTS (`pesquisa/07`).
4. **Governança aberta e licença permissiva** (o runtime do Viam é AGPL e de uma empresa só).
5. **Educação e aplicação real no mesmo contrato**, via perfis e topologia T2.

## 5. Comparação
| Critério | Robodroid (proposto) | Viam | ROS 2 direto | YARP | ROCon (morto) |
|---|---|---|---|---|---|
| Abstração por capacidade | sim, versionada e paramétrica | sim (tipos de componente) | não (tópicos/mensagens) | sim (interfaces de device) | parcial |
| Check antes de instalar | sim | não | não | não (descobre em runtime) | por nome |
| Segurança no contrato | guardião + leases obrigatórios | sessão opt-in | por pacote (twist_mux, collision_monitor) | não | não |
| Conformidade | suite + selo | não | não | não | não |
| Licença / governança | Apache, fundação (proposto) | AGPL núcleo, empresa | Apache, OSRA | BSD, IIT | — |
| Offline | MUST | parcial (nuvem central) | sim | sim | sim |

Fontes nas colunas: `pesquisa/01–04`, `07`. Itens de governança do Viam e do ROCon têm
[a confirmar] nesses arquivos.

## 6. Delta em relação aos requisitos do v2
**Novos**
- Capacidades com versão e parâmetros tipados; perfis (ADR-0002).
- Leases com heartbeat e arbitragem explícita (ADR-0004); categorias de parada.
- Suite de conformidade e selo (ADR-0006).
- Bindings gRPC + Connect/JSON; topologias T1/T2/T3 (ADR-0009).
- Movimento em camadas L0/L1/L2 e `core.localization` (ADR-0008, 0011).
- Ferramentas MCP derivadas do manifesto (ADR-0010).
- Offline-first, plano de fim de vida e validação de demanda (ADR-0012).
- Aviso de não certificação (ADR-0004).

**Alterados**
- `robot.yaml`: separa binding (tópicos) do que o app vê; geometria por URDF/SDF (ADR-0011).
- ROS 2 deixa de ser "o kernel" e vira adaptador de referência (ADR-0005).
- `robo-sdk` Python deixa de ser o centro: qualquer linguagem via contrato (ADR-0009).
- Os 5 robôs do v2 viram corpos de teste; a v1 do padrão foca nos perfis edu-basic e amr-nav.

**Mantidos**: CLI `robo check/install/run --sim/stop/logs/info`, segurança fora do app,
simulação no Gazebo para a PoC.

## 7. Questões em aberto e [a confirmar] de maior peso
Decisões do Marcos:
1. Quem ocupa os primeiros assentos de governança e quando procurar uma fundação (ADR-0007).
2. Quando abrir o repositório (antes ou depois da PoC).
3. Perfis da v1: proposta edu-basic + amr-nav; manip-basic na v1.1?
4. Nome final do padrão (marca "Android" é da Google; "Robodroid" pode ter conflito [a confirmar]).

Verificações pendentes que podem mudar um ADR:
- Timeout padrão e semântica exata do lease e do E-Stop do Spot no código `bosdyn`
  (`pesquisa/08`) → ADR-0004.
- Ferramenta e regras de checagem de quebra de protobuf (`buf breaking`) → ADR-0003.
- Programa de conformidade do OpenXR/Khronos (taxas, processo) → ADR-0006/0007.
- Oferta de licença comercial do Viam RDK (AGPL) → diferencial da seção 4.
- Datas e causas do fim de Jibo, Anki, Kuri e Moxie → ADR-0012.
- Ausência de dados do Reddit: a dor de usuário precisa de entrevistas (ADR-0012).

## 8. Próximos passos (Fase 4 em diante)
| Fase | Entregável | Critério de saída |
|---|---|---|
| 4 — Especificação v0.1 | `.proto` de `core.base`, `core.localization`, `core.safety`; JSON Schema de `robot.yaml` e `app.yaml`; fichas de 2 perfis; conjunto de teste rotulado do `check` (M4) | revisão interna; `buf lint` sem erro |
| 5 — Validação de demanda | entrevistas com 3 grupos + protótipo de papel | dor confirmada ou escopo revisto |
| 6 — Referência mínima | `robod` (check, árbitro, guardião), adaptador ROS 2, SDK Python; TurtleBot3 no Gazebo Jetty | M4, M7, M9 |
| 7 — Portabilidade | 2º e 3º corpos (Ackermann/omni e braço ou quadrúpede), 2–3 apps, baseline ROS 2 | M1–M3, M6 |
| 8 — Usuários e hardware | SUS e tempo até o primeiro app; 1 robô educacional e 1 de aplicação reais; suite nível 1–2 | M2, M8; RFC público |
