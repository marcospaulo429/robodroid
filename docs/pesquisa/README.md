# Pesquisa — Fases 1 e 2 (índice)

Todos os arquivos foram produzidos em 2026-12-19, apenas com leitura de código (clones em
`data/repos/`, fora do git) e fontes web. **Nenhum código foi executado.**
Itens marcados **[a confirmar]** não foram verificados na fonte primária.

| Arquivo | Tema | RQs | Itens [a confirmar] | Observação |
|---|---|---|---|---|
| [01-hal-historica.md](01-hal-historica.md) | HALs históricas: Player/Stage, YARP, Android HAL/Treble | RQ1, RQ5, RQ6 | 18 | Android sem navegação; Player/YARP lidos em código |
| [02-viam.md](02-viam.md) | Viam: API, config, sessões, licença | RQ1, RQ3, RQ6 | 10 | concorrente mais próximo |
| [03-ros2.md](03-ros2.md) | ros2_control, Nav2, twist_mux como camada de baixo | RQ2, RQ3, RQ8 | 10 | arquivo:linha dos clones |
| [04-capacidades-e-apps.md](04-capacidades-e-apps.md) | capabilities (ROS 1), ROCon, SkiROS2, RMF, VDA 5050 | RQ1, RQ5, RQ6 | 7 | |
| 05 | — | — | — | não produzido; tema absorvido por 06 e 08 |
| [06-runtimes-ia-locomocao.md](06-runtimes-ia-locomocao.md) | movimento L0/L1/L2, dora, copper-rs, LeRobot, OM1 | RQ1, RQ2, RQ8 | 9 | |
| [07-padroes-abertos-analogos.md](07-padroes-abertos-analogos.md) | OpenXR, Vulkan, Matter, Zephyr, VDA 5050: extensões, versões, conformidade, governança | RQ6, RQ7 | 17 | maior parte sem navegação |
| [08-seguranca.md](08-seguranca.md) | Spot leases/E-Stop, Simplex/RTA, normas, isolamento | RQ3 | 17 | normas só por resumo público |
| [09-educacao-e-nao-ros.md](09-educacao-e-nao-ros.md) | Open Roberta, robôs sem ROS, microcontroladores | RQ8 | 16 | Open Roberta lido em código |
| [10-comunidade-e-metricas.md](10-comunidade-e-metricas.md) | dores reais, robôs que morreram, métricas de portabilidade | RQ4, RQ6, RQ9 | 11 | Reddit bloqueado; Discourse e HN usados |
| [11-verificacoes-seguranca.md](11-verificacoes-seguranca.md) | lease e e-stop do Spot, buf breaking/lint, heartbeat do Viam | RQ2, RQ3 | 2 | Keepalive do Spot e padrão do Viam [a confirmar] |

**Total: 115 itens [a confirmar].** Os de maior peso nas decisões estão listados em
`docs/fase3-arquitetura.md`, seção 7.

## Limitações conhecidas
- O Reddit bloqueou o acesso automatizado (old.reddit, `.json` e busca). Não há citações do
  Reddit; a dor de usuário vem do ROS Discourse e do HN.
- ros.org/reps e docs.ros.org bloquearam o acesso (proteção anti-bot); REPs foram citadas de
  memória e marcadas.
