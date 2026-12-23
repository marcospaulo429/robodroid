# Fase 5 — Plano de recrutamento e critério de decisão

Decisão de origem: [ADR-0012](../adr/0012-validacao-metricas-e-ciclo-de-vida.md). A Fase 6
(protótipo + conformidade) **só começa** depois que este critério for aplicado e registrado em
ADR.

## 1. Amostra

| Grupo | Meta | Mínimo | Perfis desejados |
|---|---|---|---|
| G1 professores e makers | 8 | 5 | ensino médio/técnico, graduação (disciplina de robótica), clube/olimpíada (OBR, FLL), maker |
| G2 integradores de AMR/AGV | 6 | 4 | integrador de intralogística, time interno de automação de fábrica/armazém, startup de AMR que integra terceiros |
| G3 fabricantes | 4 | 3 | kit educacional, AMR, robô de serviço; de preferência 1 nacional |

Com 5 a 8 entrevistas por grupo os temas costumam saturar. Pare de recrutar num grupo quando
3 entrevistas seguidas não trouxerem um tema novo.

Evite viés: no máximo 2 entrevistados da mesma organização, e no máximo metade da amostra vinda
da rede pessoal. Inclua quem **não** usa ROS.

## 2. Onde recrutar
- G1: professores de robótica de institutos federais e universidades, comunidades da OBR e
  FIRST/FLL, grupos de makers e Arduino, ROS Discourse (categoria de educação).
- G2: LinkedIn (cargos "integrador AMR", "engenheiro de intralogística"), feiras (por exemplo
  Intralogistica, ROSCon), associações (ABRIA e similares).
- G3: contato direto com fabricantes de kits e AMR, palestrantes de ROSCon e ROS-Industrial.

Mensagem-modelo (curta, sem vender):
> "Oi, [nome]. Estou pesquisando como equipes lidam com software para robôs de modelos
> diferentes (trocar de kit, frota mista, portar código). Não estou vendendo nada. Você toparia
> 30 min de conversa sobre a sua experiência? Posso compartilhar o resumo anônimo depois."

## 3. Pontuação de dor (por entrevista)

| Nota | Significado | Evidência exigida |
|---|---|---|
| 0 | não reconhece a dor | — |
| 1 | reconhece, mas é rara ou barata | relato sem custo |
| 2 | dor real e recorrente | relato concreto **com custo** (horas, R$, aula perdida) nos últimos 12 meses |
| 3 | dor que a pessoa já tentou resolver | 2 + já gastou tempo ou dinheiro numa solução **ou** ofereceu compromisso (piloto, robô, revisão) |

Compreensão do protótipo, medida à parte: o cartão A foi entendido sem ajuda (sim/parcial/não)?

## 4. Critério de decisão (definido ANTES das entrevistas)

Um grupo **mostra demanda** se:
- ≥ 50% das entrevistas do grupo têm nota ≥ 2, **e**
- pelo menos 1 entrevista tem nota 3.

| Resultado | Decisão |
|---|---|
| G1 e G2 mostram demanda | Seguir com o escopo atual (educação + AMR) para a Fase 6 |
| Só G1 | Revisar o escopo para **educação primeiro**: perfis `edu-*`, `amr-nav` congelado |
| Só G2 | Revisar o escopo para **AMR primeiro**; avaliar complementar VDA 5050 em vez de concorrer |
| Nenhum grupo | **Parar ou repensar**: novo ADR; a spec v0.1 fica como estudo publicado |
| G3 com nota média < 1 e objeção forte de responsabilidade | Mesmo com demanda, a Fase 6 precisa de um adaptador feito por terceiros (sem depender do fabricante) |

Sinais de alerta independentes da nota:
- Mais da metade **não entende** o cartão A sem ajuda → o formato do `app.yaml` volta para
  revisão antes da Fase 6.
- O cartão C aparece como "engana" em ≥ 30% das entrevistas → o check precisa mostrar a
  estratégia de execução (por exemplo, "curva de 3 pontos") como aviso, não como "compatível"
  puro.

## 5. Registro e análise
- Uma ficha por entrevista (modelo em [02-roteiro-entrevistas.md](02-roteiro-entrevistas.md))
  em `data/entrevistas/`. Fica **fora do git**, porque tem dados pessoais. Só o resumo anônimo
  vai para `docs/`.
- Ao final, preencher `05-resultados.md`: a tabela grupo × nota, os temas com contagem, as
  citações anônimas e a decisão aplicada.
- A decisão vira **ADR-0015**, com o status do ADR-0012 atualizado.

## 6. Cronograma sugerido
| Semana | Atividade |
|---|---|
| 1 | Recrutar (enviar ~3× a meta: cerca de 25 G1, 18 G2, 12 G3) e fazer 2 entrevistas-piloto para ajustar o roteiro |
| 2–4 | Entrevistas, com as fichas preenchidas no mesmo dia |
| 5 | Análise, `05-resultados.md` e ADR-0015 |
