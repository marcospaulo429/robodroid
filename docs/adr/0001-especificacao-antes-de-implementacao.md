# ADR-0001 — O produto é a especificação; o robod é só a implementação de referência

- Status: aceito (proposto pelo Claude, a revisar com o Marcos)
- Data: 2026-12-19
- Perguntas: RQ1, RQ6, RQ7 · Atributos: evolução sem quebra, implementações independentes

## Contexto
O objetivo é um padrão aberto mundial. O v2 descreve sobretudo um software (robod, CLI, SDK).
Plataformas que eram um software e não uma especificação morreram com o software ou com a
empresa: Player (sem release desde 2017), MRDS (descontinuado pela Microsoft), Android Things
(descontinuado), rocon (ROS 1, parado em 2017). Ver `docs/pesquisa/01-hal-historica.md`,
`04-capacidades-e-apps.md`, `07-padroes-abertos-analogos.md`.

## Alternativas consideradas
| Alternativa | Quem fez | Prós | Contras / o que deu errado |
|---|---|---|---|
| Plataforma = um software (como Viam, Player) | Viam, Player, MRDS | Rápido de começar | Contrato preso à implementação/linguagem (YARP, ros_control em C++); se a empresa/grupo para, o ecossistema para. Viam: governança de empresa única, AGPL no runtime |
| Especificação + implementação de referência + suite de conformidade | OpenXR, Vulkan, Android (CDD/CTS), Matter | Várias implementações (Python agora, Rust depois, embarcado); neutralidade | Mais trabalho de redação; precisa de governança |
| Extensão de um padrão existente (VDA 5050, Viam API) | — | Adoção herdada | VDA 5050 é frota/AGV, não app; Viam não tem compatibilidade app×robô e é de uma empresa |

## Decisão
O entregável principal é a **Especificação Robodroid** (texto normativo com MUST/SHOULD,
esquemas e IDL) acompanhada de três artefatos: implementação de referência (`robod`), SDK de
referência e **suite de conformidade**. Nenhum comportamento existe só no código.

## Por quê
Atende "implementações independentes" e "evolução sem quebra". É o que separa padrões que
sobreviveram (OpenXR, Vulkan, USB) dos que morreram com seu runtime (Player, MRDS).

## Lições que pesaram
- Player/MRDS/CARMEN: contrato acoplado ao software e a um mantenedor.
- YARP/ros_control: contrato em C++ impede outras linguagens.
- Android Things: dependência de um único fornecedor.

## Trade-offs aceitos
Escrever especificação é mais lento que escrever código. Mitigação: a especificação nasce
junto com a PoC (cada RF/RS vira cláusula normativa + teste de conformidade).

## O que validar depois
Uma segunda implementação mínima (ex.: mock em outra linguagem) passa a mesma suite.
