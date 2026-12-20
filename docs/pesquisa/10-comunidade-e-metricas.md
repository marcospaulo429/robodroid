# 10 - Dores da comunidade (RQ9, RQ6) e métricas de portabilidade (RQ4)

Data: 2026-12-19. Regra: tudo com fonte; o que não foi verificado vai como [a confirmar].

## Limitações de acesso (registradas)
- reddit.com (`search.json`) retornou página "Blocked"; WebSearch com `site:reddit.com` não devolveu nenhum thread do Reddit. **Nenhuma citação do Reddit** neste documento. [a confirmar] se vale tentar outro caminho.
- Funcionaram: ROS Discourse (`search.json`, `t/<id>.json`), HN Algolia e WebSearch/WebFetch genéricos.
- Android@Home, Google Cloud Robotics 2011, Cellbots, Romo: buscas **não retornaram** post-mortems verificáveis. Não afirmo causas de fracasso desses quatro; ver lacunas.

## Tarefa A - Dores reais

### A1. ROS 2: curva de aprendizado e DDS
- "ROS2-Wifi default setup is not great and gives a bad experience to users without a strong DDS/networking background." (smac, Nav2) - https://discourse.openrobotics.org/t/13460
- "The newcomers not only have to go through the steep learning curve of understanding ROS2 but also they will inevitably have problems with DDS. Even if their code is formally correct, the system might not perform." (msadowski) - https://discourse.openrobotics.org/t/26637
- "...is an example of why I wouldn't recommend migrating an existing code base to ROS2." (v-lopez, sobre a migração ROS 1 para ROS 2 do time Bit-Bots) - https://discourse.openrobotics.org/t/26637
- Contraponto: um usuário discorda que ROS tenha curva íngreme ("That's simply wrong from my point of view") - https://discourse.openrobotics.org/t/3161 (post 9).

Reforça: **a PoC não deve exigir que o desenvolvedor de app toque em DDS/rede**; a camada de app precisa de defaults funcionais. Reforça o requisito de isolamento entre app e middleware.

### A2. Ensino com ROS 2 (robótica educacional)
- "Most students or people who used ROS for the first time have difficulties to find out what the problem is if their robot is not doing what they expected." (professor, com cursos em ROS 1 e 2) - https://discourse.openrobotics.org/t/44012
- Workshop no ROSCon UK 2025: "Between complex tooling, steep learning curves, and the constant juggle between theory and hands-on work, teaching robotics..." - https://discourse.openrobotics.org/t/50587
- "University: should we switch teaching f[rom ROS to ...]" (trecho truncado no resultado; Wi-Fi como "biggest show stopper") - https://discourse.openrobotics.org/t/13460 (post 24). [a confirmar o texto completo]

Reforça: diagnóstico/erros legíveis (o verificador de compatibilidade deve dar mensagem acionável, não só "incompatível"). Reforça manifesto + checagem *antes* de instalar.

### A3. Portar entre robôs / abstração de hardware / "Android para robôs"
- Sim, houve a ideia no ROS Discourse: "an Android os variant that includes ROS as an extension to the android framework. Something like Android TV, Android auto or Android things but dedicated to robotics." (2019). A única resposta: "I like the idea and interested in your progress." Sem debate técnico. - https://discourse.openrobotics.org/t/7686
- Arm (2024-25): "Is this the Android Moment for Mobile Robots?"; nota que mesmo sistemas baseados em ROS usam formatos incompatíveis. É material de fornecedor. - https://newsroom.arm.com/blog/robot-operating-system-iot-r2c2
- OpenMind/OM1 ("Building Android for Robots") foi postado no HN com 1 ponto e sem comentários relevantes recuperados. - https://news.ycombinator.com/item?id=44787291
- LeRobot no HN: usuários combinam LeRobot para políticas com "the vendor SDKs for the hardware", ou seja, a abstração cobre aprendizado, não o hardware. - https://news.ycombinator.com/item?id=48594959
- Viam: só achei post do próprio funcionário ("I work at Viam"); **nenhuma reação crítica independente encontrada**. [a confirmar] - https://news.ycombinator.com/item?id=35376137

Reforça: o problema é reconhecido (portar entre robôs), mas **não há demanda comunitária visível por "Android de robôs"**: sinal fraco de adoção. Contradiz a premissa de que a comunidade pede isso; é hipótese a validar com entrevistas (RQ9 segue parcialmente aberta).

### A4. Robôs/kits que morrem
- "the robots would soon be bricked, unable to perform even basic functions." (Moxie, 2024) - https://sixdegreesofrobotics.substack.com/p/what-happens-when-robots-die-the (também https://www.axios.com/2024/12/10/moxie-kids-robot-shuts-down)
- Anki: "When the cloud services powering their personalities were shut off, they lost core functionality." - mesma fonte.
- "Not every robot can last forever, but every robot should leave behind a plan." (proposta de padrões de fim de vida) - mesma fonte.
- Lista de encerramentos: Jibo, Kuri, Anki, Keecker, Moxie - https://spectrum.ieee.org/anki-jibo-and-kuri-what-we-can-learn-from-social-robotics-failures ; https://www.therobotreport.com/keecker-consumer-robotics-shuts-down/
- Não encontrei relatos de professores sobre troca de kit/lock-in educacional. [a confirmar]

Reforça: requisito de **operação offline / sem dependência de nuvem do fornecedor** e de plano de fim de vida; reforça o manifesto aberto como seguro contra abandono.

### A5. Por que "robot app store"/plataforma falhou (RQ6)
- IEEE Spectrum sobre a "estratégia iPhone": "In my view, this strategy was doomed to failure from the beginning"; "Robots are not cellular phones, email, or Web browsing." Argumento: falta o "killer app"; Jibo e Kuri apostaram em um único diferencial. - https://spectrum.ieee.org/why-the-pursuit-of-a-killer-app-for-home-robots-is-fraught-with-peril
- Robohub 2012: "robotics does not yet have critical mass to jump start this" (Markus Waibel, sobre app store/RoboEarth); robôs com plataformas diferentes. - https://robohub.org/is-2012-the-year-that-robot-applications-take-root/
- Android@Home, Google Cloud Robotics 2011, Cellbots, Romo: [a confirmar] causas; sem fonte verificada. Romo: só achei notícia de 2013 (pedido de 10.000 unidades) - https://www.therobotreport.com/romo-on-the-move/ - e nada sobre o fim.

Reforça: começar por **nicho com apps reais** (educação/pesquisa, mesmo app em 2-3 corpos), não por loja; chicken-and-egg exige apps de referência feitos pelo próprio projeto.

### Mapa para requisitos
| Tema | Efeito |
|---|---|
| DDS/rede difícil | reforça abstração que esconde middleware |
| Diagnóstico ruim p/ iniciantes | reforça verificação pré-instalação com erros claros |
| Kits morrem / nuvem some | reforça offline-first, manifesto aberto, fim de vida |
| Sem demanda explícita por "Android de robôs" | enfraquece premissa; validar com usuários |
| App store falhou (sem killer app, sem massa crítica) | reforça PoC pequena com apps de referência |

## Tarefa B - Métricas de portabilidade e avaliação (RQ4)

### O que a literatura oferece
- ISO/IEC 25010: característica "Portabilidade" com subcaracterísticas adaptabilidade, instalabilidade e substituibilidade (edição 2011). A revisão de 2023 reorganizou (usa "Flexibility"). [a confirmar nomes exatos na norma, paga]. É o arcabouço de classificação, não fornece métricas numéricas.
- Reusabilidade em robótica: artigo de 2018 propõe adaptar métricas de CBSE/SOA, observando que não havia métricas específicas de robótica - https://link.springer.com/10.1007/978-3-319-78452-6_12
- Reuso no ROS: Estefo et al. 2019 (JSS), 19 entrevistas, grupo focal, survey com 119 pessoas - https://repositorio.uchile.cl/xmlui/handle/2250/171676?show=full ; 25% dos pacotes com vários launchfiles têm conteúdo duplicado - https://www.dcc.uchile.cl/TR/2015/TR_DCC-20150811-004.pdf
- Survey de robótica de serviço: 78,2% citam problemas técnicos (granularidade, interfaces incompatíveis) como razão para não reusar; 56% falta de documentação - https://arxiv.org/pdf/2006.10608
- R-HAL (XBot): validação em COMAN, WALK-MAN, KUKA LWR, CENTAURO; relata ganhos em "code compatibility, reuse and portability" e sem overhead computacional adicional. A avaliação é qualitativa/demonstrativa, sem LOC no resumo - https://ieeexplore.ieee.org/document/8329900 . [a confirmar] se o texto completo traz números.
- UniCon: não localizei fonte. [a confirmar] antes de citar.
- Latência de middleware: Maruyama et al. 2016, "Exploring the performance of ROS2" (EMSOFT) [a confirmar link]; Kronauer et al., "Latency analysis of ROS2 multi-node systems" (2021), arXiv 2101.02074 [a confirmar]; Macenski et al., "Robot Operating System 2: Design, architecture, and uses in the wild", Science Robotics 2022 [a confirmar DOI].
- Usabilidade: SUS (Brooke, 1996) e NASA-TLX são padrão para estudos com usuários; não achei estudo específico em robótica educacional sobre portabilidade. [a confirmar]

### Conjunto proposto para a PoC
Desenho: 2-3 apps de referência (ex.: seguir linha/navegar, pegar-e-colocar simples, telepresença) x 3 corpos (ex.: simulado A, simulado B, 1 físico barato). Baseline: o mesmo app escrito direto em ROS 2 por corpo.

| # | Métrica | Como medir | Base |
|---|---|---|---|
| M1 | Esforço de port: LOC alteradas/adicionadas (app vs. adaptador) ao mudar de corpo | `git diff --stat`, separar app, adaptador, manifesto; alvo: app = 0 | R-HAL (reuso/portabilidade), CBSE |
| M2 | Tempo de integração de um corpo novo | cronometrar um dev: escrever manifesto + adaptador até app rodar | estudo de usuário |
| M3 | Taxa de reuso: % do código do app inalterado entre corpos | LOC inalteradas / LOC totais | reusabilidade CBSE |
| M4 | Acurácia do verificador de compatibilidade | matriz app x corpo com rótulo verdadeiro por execução real: precisão/recall, falsos "compatível" (crítico) | desenho próprio |
| M5 | Cobertura de capacidades: % de capacidades exigidas atendidas por corpo | do manifesto | ISO 25010 adaptabilidade |
| M6 | Sobrecarga de latência da abstração vs. ROS 2 direto | ida-e-volta sensor-comando, p50/p95/p99, N>=1000 amostras, mesma máquina | Kronauer 2021, Maruyama 2016 |
| M7 | Violações de segurança bloqueadas pelo guardião / escapes | injetar comandos fora do envelope; taxa de bloqueio e latência de intervenção | RQ de segurança (08-seguranca.md) |
| M8 | Usabilidade para dev e professor | SUS + tempo-para-primeiro-app, n pequeno (5-8), tarefas fixas | Brooke 1996 |
| M9 | Falhas de instalação evitadas | instalações bloqueadas corretamente / total incompatíveis | M4 |

Protocolos: (1) repetir cada medição 10x e reportar mediana e IQR; (2) fixar versões e publicar scripts; (3) o port do baseline e do padrão feito pela mesma pessoa em ordem contrabalançada para limitar viés de aprendizado; (4) reportar limites: n pequeno, corpos poucos, sem generalização estatística.

## Lacunas para a próxima rodada
1. Reddit inacessível; tentar entrevistas diretas ou outro canal.
2. Post-mortem de Android@Home, Google Cloud Robotics 2011, Cellbots, Romo.
3. Texto completo de R-HAL (LOC?) e identificar "UniCon".
4. Confirmar links de Maruyama, Kronauer, Macenski e ISO 25010:2023.
