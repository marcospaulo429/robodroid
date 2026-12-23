# ADR-0018 — Ponte única de simulador, dois relógios e juiz

- Status: proposto
- Data: 2026-12-23

## Contexto
Os simuladores (Isaac Sim e Arena) têm Python e laços próprios e rodam mais devagar que o tempo real. O `robod`
usava o relógio de parede em tudo.

## Alternativas consideradas
| Alternativa | Prós | Contras |
|---|---|---|
| Um adaptador por simulador no `robod` | controle total | cada novo simulador mexe no runtime |
| ROS 2 em cada simulador | padrão conhecido | instalação pesada; sem passo travado |
| Ponte de um arquivo + um adaptador `sim` (**escolhida**) | só biblioteca padrão dentro do simulador | protocolo próprio |

## Decisão
- `bridge/robodroid_bridge.py` roda no laço do simulador; `adapters/sim.py` fala com ela.
- Relógio do robô: validade de comando, idade de sensor, manobras e tempos limite. Relógio de parede: leases e e-stop,
  que servem para notar que um cliente morreu.
- `lockstep`: o tempo simulado só anda quando há comando (reprodutível). `realtime`: o mundo não espera (mede latência).
- Só o runtime lê o juiz do simulador (`x.sim.oracle`), e só para encerrar skills que o declaram.

## Por quê
O mesmo runtime vale para robô e simulador; o resultado em lockstep não depende da velocidade da máquina.

## Trade-offs aceitos
- Em lockstep, a latência da política não aparece. Resultado em lockstep não prevê o robô real.
- O juiz é informação privilegiada; por isso aparece em `uses_oracle`.

## Consequências e o que validar depois
- Comparar as mesmas tarefas em lockstep e em tempo real.
- Substituir o juiz por um verificador visual antes do robô real.
