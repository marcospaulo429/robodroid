# Fase 5 — Sinais públicos de demanda (G1, G2, G3)

Data: 2026-12-19. Objetivo: calibrar o roteiro de entrevistas. A demanda é **hipótese** (ver `docs/pesquisa/10-comunidade-e-metricas.md`, A3–A5).

**Método e limites.** Cerca de 11 buscas/fetches. Os resultados vieram de buscador (resumos), não de leitura integral das páginas, salvo o post do Rambling Brick. Reddit: `old.reddit.com` bloqueado pela ferramenta de fetch ("unable to fetch"); a busca web não devolveu nenhuma thread do Reddit. The Robot Report (artigo de interop MassRobotics) devolveu HTTP 403. **Nenhum relato de professor no Reddit/HN foi obtido.** Quase tudo sobre G2/G3 é material de fornecedor ou imprensa setorial. Convenção: **[Fato]** = dito pela fonte; **[Interp.]** = nossa leitura; **[a confirmar]** = não verificado na fonte primária.

---

## G1 — Professores e makers

### Sinais a favor
- **[Fato]** A LEGO Education aposentou o EV3 em junho de 2021. Depois de acabar o estoque, as escolas não compram mais kits. O conteúdo ficaria no ar por 2 anos de manutenção e depois iria para uma página de "produtos aposentados"; o software EV3-G perdeu suporte. Fontes: [FAQ de aposentadoria do EV3 (LEGO Education)](https://community.legoeducation.com/blogs/36/95), [TCEA](https://blog.tcea.org/the-ev3-robot-retires/). Se as lições já migraram para a página de aposentados: [a confirmar].
- **[Fato]** O Robot Inventor (51515) saiu do portfólio no fim de 2022 ([Gizmodo](https://gizmodo.com/lego-is-discontinuing-mindstorms-buildable-robot-kits-1849712177), [Engadget](https://www.engadget.com/lego-discontinue-mindstorms-robotics-kits-by-end-of-year-081535123.html)). A página da LEGO diz que ele "retired" em 2023 e que o hub ainda pode ser programado no app SPIKE ([LEGO](https://www.lego.com/en-gb/service/help-topics/article/about-mindstorms-robot-inventor)).
- **[Fato, parcial]** Segundo o resumo da busca, os programas do Robot Inventor e do SPIKE não são diretamente compatíveis, apesar de hubs parecidos. Não confirmei isso na fonte primária: [a confirmar].
- **[Fato]** A Carnegie Mellon Robotics Academy publicou um guia para professores de EV3 na transição ([CMU](https://www.cmu.edu/roboticsacademy/news/cmra-news-2021/ev3_teacher_help.html)) e um guia de compatibilidade do currículo entre kits ([CMU](https://www.cmu.edu/roboticsacademy/roboticscurriculum/Lego%20Curriculum/rcf-compatibility-guide.html)). [Interp.] Há custo real de transição, grande o bastante para uma universidade produzir material de apoio.
- **[Fato]** Blog de fã: com a saída do Robot Inventor, "there will be only one option on the shelves: SPIKE PRIME" ([Rambling Brick](https://ramblingbrick.com/2022/11/07/cancelling-lego-mindstorms-is-a-sad-thing-but-is-it-a-bad-thing/)). Marcado como "sad", mas não necessariamente ruim.

### Sinais contra
- **[Fato]** Na reação no Hacker News à notícia da descontinuação, os 5 itens achados têm 1 a 3 pontos e 0 a 1 comentário ([HN 33366295](https://news.ycombinator.com/item?id=33366295), [33374520](https://news.ycombinator.com/item?id=33374520), [33378726](https://news.ycombinator.com/item?id=33378726)). [Interp.] Quase nenhum debate público sobre perda de material.
- **[Fato]** Na prática, a LEGO migrou os professores para outro produto da própria marca (SPIKE), com ponte de software (hub programável no app SPIKE). [Interp.] A dor é de marca única e foi mitigada pelo próprio fornecedor; isso não pede um padrão entre marcas.
- **[Fato]** Fontes de ensino dizem que não é preciso seguir as lições ao pé da letra e que se adaptam todo ano ([Edutopia](https://www.edutopia.org/article/hands-on-robotics-activities-elementary-students/)). [Interp.] Professores já adaptam à mão; o custo é aceito como normal.
- **[Fato]** Fornecedores de kits vendem currículo embutido (Sphero, VEX) ([Sphero](https://sphero.com/blogs/news/5-things-to-look-for-in-a-classroom-robotics-solution)). [Interp.] Quem compra kit compra o ecossistema fechado; o professor pode preferir isso à portabilidade.
- **Lacuna.** Não encontrei relato público de professor com turma mista de marcas e o custo de portar atividades (G1b). O resultado confirma o que o doc 10 já registrava: "Não encontrei relatos de professores sobre troca de kit/lock-in educacional".

---

## G2 — Integradores de AMR/AGV

### Sinais a favor
- **[Fato]** "Since robot operating systems are proprietary to the manufacturer, adding another manufacturer's robot to a facility with existing AMRs can create problems with logistics and communications." ([Automate/A3](https://www.automate.org/robotics/industry-insights/solving-robot-interoperability-issues-in-industry-4-0-manufacturing/boa)). Fonte de associação do setor.
- **[Fato]** A KION diz que frotas mistas de fabricantes diferentes causam problemas de comunicação, inclusive colisões ([KION](https://www.kiongroup.com/en/Newsroom/Stories/Automation/AGV-Mesh-Up-Joint-interface-for-different-automated-guided-vehicles-(AGVs).html?storyid=38208)). Caso de frota mista num só site, sob um único controle: [Kollmorgen](https://www.kollmorgen.com/en-us/case-studies/one-site-two-fleets-vda-5050-middle) (estudo de fornecedor).
- **[Fato]** Há plataformas de orquestração multi-frota; a SVT Robotics afirma que, sem projetos de interface sob medida, é mais rápido adotar sistemas novos ([MMH](https://www.mmh.com/article/the_robotics_second_wave), [SDCExec/Interact Analysis](https://www.sdcexec.com/home/article/22766281/interact-analysis-benefits-of-multifleet-amr-orchestration-software)). [Interp.] A dor é paga hoje; já existe mercado de software que a resolve no nível de frota.
- **[Fato]** Adoção de VDA 5050: MiR lançou adaptador ([MiR](https://mobile-industrial-robots.com/blog/mir-expands-with-vda5050)); a versão 3.0.0 saiu em março de 2026 ([idealworks](https://www.idealworks.com/news/vda5050-300-release-march-2026)). A MassRobotics (2021) e a VDA 5050 são consideradas complementares; um robô pode usar ambas ([MiR](https://mobile-industrial-robots.com/blog/interoperability-the-vda5050-standard-and-mir-s-approach), [Robotics247](https://www.robotics247.com/article/what_is_massrobotics_amr_interoperability_standard)).
- **[Fato, vendor]** A OTTO afirma +46% de operações híbridas AMR+AGV ([OTTO](https://ottomotors.com/blog/mixed-vendor-fleet-management-flexibility/)). Número não verificado: [a confirmar].

### Sinais contra
- **Escopo dos padrões.** **[Fato]** VDA 5050 resolve a comunicação entre o controle mestre de frota e os veículos; o MassRobotics foca em compartilhar dados básicos (status, posição) ([IFR](https://ifr.org/post/vda-5050-explained), resumo da busca sobre BlueBotics). Nenhum define como um app roda dentro do robô. **[Interp.]** Isso prova que o problema de "frota" tem padrão e solução; o problema de "app portável no robô" não aparece em nenhuma fonte achada.
- **[Fato]** Críticas moderadas à VDA 5050: espaço para interpretação, complexidade de implantação real ([Kollmorgen](https://www.kollmorgen.com/en-us/case-studies/one-site-two-fleets-vda-5050-middle)), e nem todo AGV/AMR suporta o padrão. Não achei crítica independente: os fornecedores dominam as fontes.
- **[Fato]** "publishing a standard does not automatically make systems interoperable" ([Automate](https://www.automate.org/robotics/industry-insights/solving-robot-interoperability-issues-in-industry-4-0-manufacturing/boa)); padrões podem ficar obsoletos antes de adotados.
- **Sinal ausente (G2c).** A busca por integradores querendo "escrever um app e rodar em vários AMRs" não achou nada direto. Os integradores aparecem como quem integra via API de frota ou via orquestradores, não como quem desenvolve apps embarcados. **[Interp.]** Evidência contra, ou ao menos de ausência, para o caso de uso central do robodroid em logística.

---

## G3 — Fabricantes

### Sinais a favor (aderir/abrir)
- **[Fato]** A Schunk (garras) justifica o ROS assim: cada fabricante de robô tem API proprietária e um middleware padrão reduz o trabalho de integração; relata altos downloads dos componentes abertos ([Hannover Messe](https://www.hannovermesse.de/en/news/news-articles/schunk-s-ros-strategy)).
- **[Fato]** A Robotiq assumiu e publicou um pacote oficial ROS 2 e um SDK C++ depois de a comunidade manter os drivers; a razão declarada é que "physical AI" exige mais que drivers mantidos em horas vagas (fonte: resumo de busca; link primário não confirmado: [a confirmar]).
- **[Fato]** A Intrinsic abriu partes da plataforma, incluindo drivers ROS, para acelerar IA em robótica industrial (resumo de busca; [a confirmar] a fonte primária).
- **[Interp.]** Quem fabrica **componentes** (garra, braço) ganha com a abertura porque precisa ser compatível com os robôs dos outros. Quem fabrica o **robô completo** tem menos motivo.

### Sinais contra (resistir)
- **[Fato, vendor]** A Roboteon diz que os fabricantes de hardware "are not much interested in making it easy or even possible" de adicionar robôs de outro OEM ([Roboteon via buscador; Robotics Tomorrow](https://www.roboticstomorrow.com/article/2026/01/avoiding-vendor-lock-in-with-warehouse-robotics/25978)). Fonte com interesse próprio.
- **[Fato]** Automate: há o "fear ... that competitive advantage will be lost", e clientes adiam decisões esperando ver quem sobrevive ([Automate](https://www.automate.org/robotics/industry-insights/the-robot-industry-is-finally-getting-a-common-language)).
- **Lacunas.** Não achei fonte sobre o custo de certificação/conformidade de padrões de interface, nem evidência direta de fabricantes de robôs completos bloqueando interoperabilidade. Os exemplos que eu tinha em mente (Unitree, Franka, Kinova, Universal Robots) não foram cobertos pela busca; **motivos desses fabricantes: [a confirmar]**.

---

## Tabela: hipótese → evidência → força

| Hipótese | Evidência pública | Força |
|---|---|---|
| H1. Kits educacionais morrem e professores perdem material | EV3 (2021) e Robot Inventor (2022-23) aposentados; CMU criou guias de transição. Sem relato direto de professores sobre perda de código | Média (fato do evento, fraca para a dor) |
| H2. Professores sofrem para portar atividades entre marcas | Nada direto. Fontes dizem que professores adaptam lições normalmente | Fraca |
| H3. Frotas mistas causam dor a integradores/clientes | Várias fontes de associação e fornecedores (KION, Automate, OTTO); sem pesquisa independente | Média |
| H4. Já existe solução para a dor de frota (VDA 5050, MassRobotics, orquestradores) | Padrões publicados, adaptadores da MiR, VDA 5050 v3.0.0 (2026) | Forte (contra o diferencial do robodroid no nível de frota) |
| H5. Integradores querem escrever apps que rodem em vários AMRs | Nenhuma evidência direta | Fraca (ausência) |
| H6. Fabricantes de componentes aderem a interfaces abertas | Schunk, Robotiq, Intrinsic | Média |
| H7. Fabricantes de robô completo resistem por lock-in | Afirmações de fornecedor concorrente e do Automate; sem caso documentado | Fraca a média |
| H8. Custo de certificação é barreira para fabricantes | Sem fonte | Fraca (sem dados) |

---

## Conclusões por grupo
- **G1:** o evento (descontinuação) é real; a dor expressa pelos professores e o custo de portar entre marcas **não aparecem em fonte pública**. Pode ser dor latente, ou inexistente.
- **G2:** a dor de frota mista é bem documentada e **já tem padrões e produtos**. O robodroid só se justifica se o app **no robô** for um problema distinto, e isso não tem sinal público.
- **G3:** fabricantes de componentes têm incentivo para abrir; fabricantes de robô completo, incentivo contrário. Sem dado sobre custo de certificação.

## Perguntas que a entrevista precisa responder (a evidência pública não responde)
**Professores/makers (G1)**
1. Quando um kit foi aposentado ou trocado, quanto código e quantas atividades você refez? Quantas horas?
2. Você já teve turma com robôs de marcas diferentes? O que fez com as atividades? Pagaria/esperaria por "mesma atividade nos dois"?
3. A aposentadoria do EV3/Robot Inventor mudou sua decisão de compra? Você teme a próxima?
4. Prefere o ecossistema fechado com currículo pronto ou portabilidade? O que você abriria mão?

**Integradores (G2)**
5. Você escreve lógica própria que roda no robô (comportamentos, UI, integração com periféricos) ou só envia missões pela API/VDA 5050 da frota? Qual a proporção do esforço de um projeto?
6. Quanto do projeto é refeito ao trocar de fabricante de AMR? O que exatamente (mapa, missão, periféricos, segurança)?
7. VDA 5050/MassRobotics já cobrem o que você precisa? Onde falham na prática?
8. Um app portável no robô mudaria sua escolha de fornecedor ou seu preço? Quem pagaria?

**Fabricantes (G3)**
9. O que você perderia ao publicar um manifesto de capacidades e aceitar apps de terceiros? Há exigência de cliente por isso hoje?
10. Qual o custo (pessoas, meses) de certificar/implementar um padrão como VDA 5050? Valeu a pena?
11. Quem decide: produto, comercial ou engenharia? O que faria você aderir (clientes exigindo, licença, selo)?
12. Por que abrir (ou não abrir) SDK/drivers? O que mudou nas vendas ou no suporte depois?

**Transversal:** quem pagaria por isso e qual alternativa (ROS, Viam, fornecedor único) a pessoa usaria sem o robodroid?
