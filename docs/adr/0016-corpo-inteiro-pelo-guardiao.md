# ADR-0016 — Ações de corpo inteiro passam pelo guardião

- Status: proposto
- Data: 2026-12-23

## Contexto
Um VLA de humanoide emite, a cada passo, velocidade da base, altura e alvos de juntas. O contrato v0.1 só
tinha a base. Era preciso levar essas ações sem criar um segundo caminho até o atuador.

## Alternativas consideradas
| Alternativa | Prós | Contras |
|---|---|---|
| Canal direto do VLA ao controlador | nenhuma cópia, latência mínima | dois escritores no atuador; e-stop e lease deixam de valer |
| Um passo por chamada | simples | a política pensa em blocos; a latência entra em cada passo |
| Blocos pelo guardião (**escolhida**) | um só escritor; os mesmos limites para todos | o guardião pode alterar a ação |

## Decisão
`ext.action.whole_body`: blocos de passos, um por ciclo, executados pelo guardião. Os cortes são contados em
`steps_limited`. Parada de humanoide = base a zero e postura mantida.

## Por quê
O guardião continua sendo o único que escreve no atuador (ADR-0004), e a contagem de cortes torna visível
quando o que rodou não foi a ação da política.

## Trade-offs aceitos
- No manifesto do G1 simulado, os limites de aceleração são altos de propósito (não rampam). Um valor físico
  mudaria a ação com que a política foi avaliada.
- Não há fila de blocos: entre um e outro a base recebe zero (em lockstep o tempo para, e isso não aparece).

## Consequências e o que validar depois
- Medir em tempo real o custo da base a zero entre blocos.
- No robô real, a parada de categoria 0 em humanoide de pé derruba o robô. Precisa de decisão própria.
