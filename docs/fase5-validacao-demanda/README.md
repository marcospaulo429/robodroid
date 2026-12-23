# Fase 5 — Validação de demanda

Decisão de origem: [ADR-0012](../adr/0012-validacao-metricas-e-ciclo-de-vida.md). A demanda por
um "Android para robôs" é **hipótese**: a pesquisa da Fase 1 não achou pedido explícito da
comunidade (`pesquisa/10`, A3). Esta fase existe para testar essa hipótese **antes** de construir
qualquer coisa (Fase 6).

## Estado

| Etapa | Estado | Arquivo |
|---|---|---|
| Sinais públicos de demanda (pesquisa de mesa) | feito | [01-sinais-de-demanda.md](01-sinais-de-demanda.md) |
| Roteiro de entrevista (3 grupos) | feito | [02-roteiro-entrevistas.md](02-roteiro-entrevistas.md) |
| Amostra, recrutamento e critério de decisão | feito (critério fixado antes das entrevistas) | [03-plano-e-criterios.md](03-plano-e-criterios.md) |
| Protótipo de papel (`app.yaml` + `robo check`) | feito | [04-prototipo-de-papel.md](04-prototipo-de-papel.md) |
| **Entrevistas** | **pendente: depende do Marcos** | fichas em `data/entrevistas/` (fora do git) |
| Resultados + decisão (ADR-0015) | pendente | `05-resultados.md` |

## O que a pesquisa de mesa já indica (antes das entrevistas)
Detalhes e fontes em [01-sinais-de-demanda.md](01-sinais-de-demanda.md). A evidência é quase
toda de fornecedores e da imprensa setorial. Não achamos nenhuma citação direta de professor
ou de integrador.

- **G1 educação:** a descontinuação de kits é real (EV3 em 2021, Robot Inventor em 2022–23).
  Não achamos relato público do custo de portar atividades. Dor **fraca** em público.
- **G2 AMR:** a dor de frota mista é bem documentada, mas já é atendida no nível da frota
  (VDA 5050, MassRobotics). **Não há sinal** de integradores querendo apps que rodem dentro de
  vários AMRs. É o maior risco para o escopo atual.
- **G3 fabricantes:** quem faz componentes abre drivers para reduzir o custo de integração.
  A resistência de quem faz o robô completo não está documentada.

Consequência para as entrevistas: a pergunta G2-2/G2-3 ("vocês escrevem lógica dentro do robô
ou só mandam missões pela API da frota?") é a **mais importante** da fase. Se a resposta for
"só missões", o resultado provável é "só G1" (ver o critério em 03).

## O que precisa ser feito por uma pessoa
As entrevistas não podem ser feitas pelo assistente. Passos:
1. Fazer 2 entrevistas-piloto e ajustar o roteiro.
2. Recrutar segundo o [plano](03-plano-e-criterios.md) (mínimo 5 G1, 4 G2, 3 G3).
3. Preencher uma ficha por entrevista no mesmo dia.
4. Com as fichas prontas, o assistente consolida `05-resultados.md` e redige o ADR-0015,
   aplicando o critério já fixado.

## Por que o critério foi fixado antes
Para não ajustar a régua ao resultado. Se nenhum grupo atingir o limiar, o escopo é revisto
(por exemplo, só educação) ou o projeto para. A spec v0.1 continua publicada como estudo.
