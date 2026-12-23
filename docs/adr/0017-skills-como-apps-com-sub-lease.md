# ADR-0017 — Skills são apps, com lease emprestado

- Status: proposto
- Data: 2026-12-23

## Contexto
Um agente (o harness) alterna navegação e skills aprendidas. A skill precisa comandar o robô sem que o agente
perca o controle dele, e sem que os dois comandem ao mesmo tempo.

## Alternativas consideradas
| Alternativa | Prós | Contras |
|---|---|---|
| O agente devolve o lease e a skill pega | sem conceito novo | entre os dois, qualquer um pega; ninguém responde pela skill |
| VLA dentro do `robod` | sem processo extra | dependências de ML no processo de segurança; contraria o ADR-0010 |
| Sub-lease para um processo filho (**escolhida**) | dono único e cancelável; falha isolada | mais estados no lease |

## Decisão
`ext.skill`: o runtime inicia o app declarado em `app.yaml`, empresta o lease e o recupera em qualquer fim. O
dono recebe `LEASE_LENT` se tentar comandar no meio. Trocar de VLA é trocar de pasta de app.

## Por quê
Mantém IA como app (ADR-0010) e dá ao agente uma ação única, `run_skill`, igual em qualquer robô.

## Trade-offs aceitos
- Um processo por execução: a partida custa a carga do Python, não a do modelo (que fica num servidor).
- O contador de tentativas vive no `robod`: um episódio novo exige um `robod` novo.

## Consequências e o que validar depois
- Medir o tempo de partida com dependências reais.
- Sem autenticação de app, um processo local malicioso ainda pode se passar por outro (lacuna do ADR-0014).
