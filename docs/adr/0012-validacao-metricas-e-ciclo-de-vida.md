# ADR-0012 — Validação por métricas, offline-first e plano de fim de vida

- Status: aceito (a revisar)
- Data: 2026-12-19
- Perguntas: RQ8, RQ9 · Hipóteses H1–H8 · Atributos: todos (é o critério de aceite da PoC)

## Contexto
As fases 0–3 decidiram a arquitetura **sem validação prática**. Cada ADR traz uma seção
"O que validar"; falta um protocolo único que diga quando uma decisão se confirma ou cai.
Evidências (`docs/pesquisa/10-comunidade-e-metricas.md`, `09-educacao-e-nao-ros.md`):
- Não há demanda explícita comprovada por um "Android para robôs": tópico do ROS Discourse de
  2019 com 1 resposta e OM1 com 1 ponto no HN. A **demanda é hipótese**, não fato.
- Robôs que dependiam da nuvem morreram com ela: Jibo, Anki (Vector/Cozmo), Kuri e Moxie
  (detalhes em `10`; datas [a confirmar] em parte).
- Lojas de apps de robô (ROCon, lojas de fabricantes) falharam por falta de massa crítica e
  de app que justificasse a plataforma (`01`, `04`).
- Avaliações de middleware na literatura medem LOC, tempo de integração e latência, mas
  raramente comparam com um baseline nem fazem repetições controladas (`10`).

## Alternativas
| Alternativa | Prós | Contras |
|---|---|---|
| A. Validar só por demonstração (vídeo do mesmo app em 5 robôs) | barato, comunicável | não falsifica nada; esconde o custo de portar |
| B. Métricas M1–M9 com baseline ROS 2 direto e protocolo fixo | comparável, publicável, falsificável | mais trabalho; exige 3+ corpos e 2–3 apps |
| C. Esperar adoção (estrelas, downloads) | sinal real de mercado | lento; não diz por que falhou |

## Decisão
**B**, com sinais de adoção (C) como complemento a partir da Fase 6.

### Métricas
| ID | Métrica | Hipótese/ADR que testa | Critério inicial de sucesso |
|---|---|---|---|
| M1 | LOC alteradas no app ao trocar de corpo | H2, ADR-0002/0008 | 0 linhas para apps em L1/L2 |
| M2 | Tempo para integrar um robô novo (adaptador + manifesto) | ADR-0011, portar fácil | ≤ 1 dia-pessoa para base diferencial com ROS 2 |
| M3 | % do código do app reaproveitado entre corpos | H2 | ≥ 95 % |
| M4 | Precisão/recall do `robo check`; **falso "compatível" é o erro grave** | H3, ADR-0002 | 0 falsos "compatível" no conjunto de teste |
| M5 | Cobertura de capacidades do perfil (ISO/IEC 25010, completude funcional) | ADR-0002 | perfis edu-basic e amr-nav cobertos |
| M6 | Latência p50/p95/p99 comando→atuador vs ROS 2 direto | H8, ADR-0009 | overhead p95 ≤ 10 ms em T1 [meta a calibrar] |
| M7 | Bloqueios corretos/indevidos do guardião (injeção de falhas) | H1/H6, ADR-0004 | 100 % das violações injetadas bloqueadas; parada dentro do prazo declarado |
| M8 | SUS e tempo até o primeiro app (desenvolvedor novo) | simplicidade | SUS ≥ 68; primeiro app em ≤ 30 min |
| M9 | Instalações incompatíveis bloqueadas antes de instalar | H3 | 100 % |

### Protocolo
- 3 corpos no mínimo (diferencial, Ackermann ou omni, e braço ou quadrúpede), 2–3 apps
  (um L0, um L1, um L2).
- Baseline: o mesmo app escrito direto em ROS 2.
- 10 repetições por condição; relatar mediana e IQR; ordem contrabalançada nos testes com
  pessoas (M8).
- Conjunto de teste do `check` (M4) construído **antes** da implementação, com pares
  app×robô rotulados à mão, incluindo casos de fronteira (envelope no limite, versão minor).
- Simulação primeiro (Gazebo Jetty); hardware real em pelo menos um corpo educacional e um
  de aplicação antes de declarar v1.

### Ciclo de vida e offline
- **Offline-first (MUST):** check, instalação de pacote local, execução e guardião funcionam
  sem rede externa. Nuvem, loja e telemetria são opcionais.
- **Plano de fim de vida (MUST no manifesto do fabricante, SHOULD no padrão):** o
  fabricante declara o que continua funcionando se ele deixar de existir; o adaptador de
  referência e o formato do pacote são abertos para que terceiros mantenham o robô.
- **Validação de demanda (antes da Fase 6):** entrevistas com pelo menos 3 grupos
  (professores e makers, integradores de AMR, fabricantes) e um protótipo de papel do
  `app.yaml`/`check`. Se nenhum grupo mostrar dor que o padrão resolve, o escopo é revisto
  (por exemplo, só educação).

## Por quê
Um padrão sem métrica vira opinião. O baseline ROS 2 responde à pergunta que a comunidade fará
("por que não usar ROS 2 direto?"). Falso "compatível" é o erro que destrói a confiança no
`check`, por isso tem critério zero.

## Lições
- Jibo, Anki, Kuri e Moxie: dependência de nuvem do fabricante transforma o fim da empresa no
  fim do robô.
- Lojas de apps sem massa crítica morrem: validar demanda antes de construir loja.
- Avaliações sem baseline (comum na literatura de middleware) não convencem.

## Trade-offs
- Protocolo B custa mais que um demo e atrasa a primeira divulgação.
- Metas numéricas iniciais (M2, M6, M8) são chutes informados; serão calibradas na Fase 4.
- Exigir offline limita recursos que dependem de nuvem (mapas compartilhados, LLM remoto), que
  ficam como capacidades opcionais.

## O que validar
As próprias metas: se M6 ou M2 ficarem muito acima do critério, revisar ADR-0009 ou ADR-0011.

## Referências
`docs/pesquisa/10-comunidade-e-metricas.md`, `09-educacao-e-nao-ros.md`, `04-capacidades-e-apps.md`;
ISO/IEC 25010; Brooke, SUS (1996); Wohlin et al., *Experimentation in Software Engineering*.
