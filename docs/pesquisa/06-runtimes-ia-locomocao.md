# 06 - Abstração de movimento (RQ2) e runtimes novos/IA (RQ1, RQ8)

Convenção: fonte entre parênteses. `[a confirmar]` = não verificado nesta sessão. Nenhum código dos repos foi executado; só leitura/grep e web.

## A. Nível de abstração do movimento (RQ2, H2)

### A.1 O que as APIs reais fazem
| Fonte | Nível | Observações |
|---|---|---|
| Spot SDK (`bosdyn.client.robot_command`, dev.bostondynamics.com) | Velocidade E objetivo de pose, no mesmo builder | `synchro_velocity_command(v_x, v_y, v_rot, params, body_height, locomotion_hint, frame_name)`: velocidade 2D no frame do corpo. `synchro_se2_trajectory_point_command(goal_x, goal_y, goal_heading, frame_name, params, ...)`: vai a uma pose SE2 (frame mundo ou corpo). `params` = MobilityParams (inclui velocity limit máximo, segundo o binding TS do proto `mobility_command`; hint de locomoção `HINT_AUTO` por padrão). O próprio SDK fixa um limite de taxa (slew) no código: 4 em x/y e 2,0 angular. Lição: o robô resolve a marcha; o app dá só o objetivo e os limites. Não houve confirmação do conteúdo completo de `mobility_params` (página truncada) [a confirmar]. |
| Unitree (`SportClient.Move(vx, vy, vyaw)`) | Só velocidade do corpo | Fonte secundária (tutorial classmethod.jp; CSDN); não achei referência oficial. Faixas citadas (x [-2.5,3.8] m/s, y ±1.0, yaw ±4 rad/s) e "comando vale ~1 s, mande stop" são [a confirmar]. Existe um wrapper ROS 2 comunitário com campo `distance` (go2 ros2 sdk) [a confirmar]. Crítica: o limite e a validade do comando não vêm declarados de forma máquina-legível. |
| Viam base (docs/pesquisa/02-viam.md) | Velocidade + primitivas bloqueantes | `MoveStraight(mm, mm/s)`, `Spin(graus, graus/s)`, `SetVelocity`. `GetProperties` só traz raio de giro, largura, circunferência da roda. Raio ≠ 0 sinaliza Ackermann, sem semântica definida para `Spin` ou `vy`. Nenhuma base Ackermann ou com pernas no rdk. Ou seja: Viam tem exatamente o problema H2 e não o resolve. |
| Nav2 (`data/repos/navigation2`) | Intenção/objetivo, com plugins por cinemática | `SmacPlanner2D` (diferencial circular/omni); `SmacPlannerHybrid` (Dubins/Reeds-Shepp: pernas, Ackermann, carro); `SmacPlannerLattice` (control sets para Ackermann, pernas, diferencial, omni) (`nav2_smac_planner/README.md`). MPPI com `motion_model` plugável: DiffDrive, Omni, Ackermann (`nav2_mppi_controller/README.md:43,79-80`). `nav2_rotation_shim_controller`: gira no lugar até o heading do caminho; README declara "adequado para robôs que giram no lugar (diferencial, omni)"; planners "feasible" (Hybrid-A*, Lattice) dispensam o giro porque já partem do heading real. Behaviors `Spin`, `BackUp`, `DriveOnHeading` existem (`nav2_behaviors/plugins/`). Crítica: `Spin` num Ackermann não faz sentido, e o Nav2 não unifica isso: cada robô exige config de planner/controller diferente (config, não código do app, mas é trabalho do integrador). |
| LEGO/educação (move_tank, turn graus) | Primitivas de manobra em unidades do usuário | [a confirmar: não pesquisado nesta sessão]. Lembrança: SPIKE/EV3 expõem `move_tank`/`steer` e `turn` por graus assumindo diferencial. Serve de prova de que o app de ensino quer "gira 90", e de que isso embute a hipótese diferencial. |

### A.2 Análise de H2
`turn(90)` e `drive(vx, wz)` são de natureza diferente:
- `drive(vx, wz)` é velocidade de corpo (Twist planar). Funciona em qualquer corpo que se mova no plano, desde que o Twist seja **restringido e declarado**: Ackermann não executa `vx=0, wz≠0`; o limite é `|wz| <= |vx|/R_min`. Não vem de graça: o serviço precisa saturar/projetar e informar.
- `turn(90)` é objetivo de heading. Em diferencial/omni é giro no lugar; em Ackermann é manobra de vários pontos (3 pontos, ou arco com deslocamento) ou é impossível em espaço livre limitado; em quadrúpede é giro no lugar nativo. O resultado difere em **efeito colateral** (deslocamento, tempo, espaço), não em orientação final.

Conclusão: "zero linhas alteradas" é defensável **para o app** se (1) o app só usa o contrato garantido e (2) a semântica de cada primitiva admite "o robô cumpre o objetivo final, com custo declarado". Não é defensável se o app presume que `turn` não desloca o robô.

### A.3 Proposta em camadas
**L0 - Velocidade de corpo com envelope declarado (garantido em todo corpo planar).**
`set_velocity(vx, vy, wz)` com semântica: o serviço *projeta* o pedido no envelope do corpo (zera `vy` em diferencial/Ackermann; limita `wz` por `vx/R_min` em Ackermann) e **devolve o comando efetivamente aplicado** (ex.: `applied`, `clamped=true`). Watchdog obrigatório: o comando expira (Unitree usa ~1 s [a confirmar]). Envelope declarado (`max_vx`, `max_vy`, `max_wz`, `min_turn_radius`, `can_rotate_in_place`, `holonomic`), em unidades SI. Crítica ao Viam: unidades mm/graus misturadas e nenhum envelope.

**L1 - Manobras com semântica de objetivo, resolvidas pelo serviço (garantido; custo varia).**
`turn_to(heading, frame)`, `turn_by(delta)`, `advance(d)`, `go_to_pose(x, y, heading)`. Contrato: ao concluir, a pose final atende a tolerância; **o caminho não é garantido**. Resultado inclui `strategy` (`in_place`, `three_point`, `arc`, `legged_gait`), `footprint_swept` e `displacement`. O serviço escolhe (rotation shim quando `can_rotate_in_place`; Reeds-Shepp/Hybrid-A* quando não). Fica a escolha de política: se a manobra precisa de espaço livre, o serviço pode **recusar** com `NEEDS_CLEARANCE(r)` em vez de tentar às cegas. Isso preserva "zero linhas" para o app que trata a recusa; o app ingênuo recebe um erro tipado, não comportamento perigoso.

**L2 - Intenção (depende de capacidade declarada).**
`go_to(goal)`, `follow_path(path)`, `dock`. Exigem localização/mapa/obstáculos (capacidade `navigation`/`localization`). Implementação via planners por cinemática, como Nav2/Smac e Spot trajectory.

**Regras**
- Garantido em todo corpo planar: L0, `stop`, `status`, envelope. L1 `turn_to`/`advance` garantidos com resultado `OK | NEEDS_CLEARANCE | UNREACHABLE`.
- Depende de capacidade declarada: `strafe` (holonômico), `rotate_in_place` (sem isso, L1 usa estratégia curva), L2, braço/pernas (`gait`, `body_height`, como `locomotion_hint`/`body_height` do Spot, opcionais).
- Apps declaram requisitos (`requires: motion.velocity, motion.maneuver`; `optional: strafe`). A instalação falha cedo se faltar capacidade requerida, em vez de falhar em campo.
- Compat com o app de exemplo: `drive(vx, wz)` roda em todos (com saturação informada); `turn(90)` roda em todos via L1, com custo diferente em Ackermann.

**Riscos/o que ainda pode dar errado**: (a) um app que chama `turn` em loop apertado num Ackermann gera manobras caras; precisa de política de tempo/limite; (b) tolerâncias e frame de referência de heading (odometria vs. mundo) precisam fixar-se no padrão; (c) a abordagem L1 não foi validada em nenhum robô nesta pesquisa: é hipótese a testar com simulação (diferencial + Ackermann).

## B. Runtimes novos e IA (RQ1, RQ8)

### B.1 Repositórios
- **LeRobot** (`lerobot/src/lerobot/robots/robot.py`): contrato mínimo `connect(calibrate)`, `calibrate`, `configure`, `get_observation`, `send_action`, `disconnect`, `is_connected`, e as propriedades `observation_features`/`action_features` (dict nome -> tipo ou shape; "podem ser chamadas sem estar conectado", linhas ~106-135). Lições: (1) **features declaradas antes de conectar** = bom modelo para o manifesto de capacidades; (2) ação é dict plano de juntas (posição/velocidade), sem noção de corpo, limite ou objetivo: acopla o modelo treinado ao robô específico. Crítica do próprio TODO no código: "criar uma classe Feature apropriada" (linha ~103), isto é, o esquema ainda é informal.
- **OM1** (`OM1/config/conversation_mcp.json5`): configuração JSON5 **versionada** (`version: "v1.1.0"`), `hertz`, `system_prompt_base`, lista de ações (`speak`, `emotion`) e servidores MCP externos (`weather`, `google-maps`, `github`). Lição: o agente LLM é configurado declarativamente, ações são nomeadas e as ferramentas externas já entram por MCP. Não li os conectores Go (`OM1` é em Go aqui: `go.mod`, `internal/`) [a confirmar a arquitetura de inputs/actions, não inspecionada].
- **dora** (`dora/README.md:63-64,80`): Zenoh SHM como data plane, "zero-copy para mensagens > 4 KB", fallback de rede entre máquinas, pub-sub distribuído. Números "10-17x mais rápido que ROS 2 Python" são **alegação do README**, não verificada [a confirmar].
- **copper-rs** (`copper-rs/README.md:9,33,113`): grafo estático de tarefas, execução determinística com hot path sem alocação, gravação e replay determinístico, interop com ROS 2 via Zenoh.

### B.2 Fontes web (breve)
- **UniCon** (arXiv 2601.14617, Lin et al., cs.RO; v1 21/01/2026, v2 abril/2026): decompõe o fluxo em grafos de execução com componentes reutilizáveis, separa estado do sistema de lógica de controle, dados em lote/vetorizados, comparado a stacks ROS; reporta uso em mais de 12 modelos de robô de 7 fabricantes (resumo da busca; não li o paper inteiro) [a confirmar detalhes]. Relevância: confirma que a separação estado/lógica e a troca de corpo são a mesma dor.
- **ROSA** (JPL, arXiv 2410.06472): agente LLM sobre ROS, linguagem natural -> ferramentas ROS; testado no Mars Yard, laboratório e simulação com 3 robôs.
- **ros-mcp-server** (robotmcp, aberto em set/2025 segundo anúncio no discourse.openrobotics.org): servidor MCP bidirecional LLM <-> ROS/ROS 2 via rosbridge; existem forks. Há até um arquivo `robot_specifications/unitree_go2.yaml` no repositório (resultado de busca), isto é, uma descrição de robô para o LLM.
- **ChatGPT for Robotics** (Microsoft, arXiv 2306.17582), **Code as Policies** (arXiv 2209.07753), **Open X-Embodiment** (arXiv 2310.08864): citados de memória, **não verificados nesta sessão** [a confirmar]. Ideia central conhecida: LLM gera código sobre uma API de alto nível (biblioteca de funções) em vez de comandos baixos; OXE padroniza dados de 22 robôs com ação de efetuador final discretizada/normalizada e mostra ganho de transferência, mas ação por corpo ainda diverge.

### B.3 Um LLM/VLA como "app" no nosso padrão
Dois papéis distintos:
1. **LLM como app (planejador).** Cada capacidade do padrão vira uma ferramenta MCP: `motion.set_velocity`, `motion.turn_to`, `motion.advance`, `nav.go_to`, `perception.get_image`, `arm.pick`. O manifesto de capacidades (com envelope e `can_rotate_in_place`) vira o **schema de ferramentas filtrado por corpo**: num Ackermann o LLM nem vê `strafe`. Resultados tipados (`NEEDS_CLEARANCE`) são ótimos para o LLM se corrigir. Padrão já visto em ros-mcp-server e na lista de MCPs do OM1. Controle em malha rápida **nunca** passa pelo LLM: ele só emite L1/L2; L0 contínuo fica no serviço.
2. **VLA/política aprendida como app (controlador).** Precisa de `observation_features`/`action_features` como no LeRobot. Aqui o acoplamento ao corpo é inevitável: a ação é específica do embodiment. Proposta: a política declara `requires` o espaço de ação (ex.: `ee_delta_pose`, `body_twist`) e o padrão só garante "app roda" quando o corpo oferece esse espaço; caso contrário, o adaptador de cross-embodiment é responsabilidade da política, não do padrão. Isso deve ser dito claramente como limite do "zero linhas".

Segurança: ferramentas de movimento via MCP precisam de limites impostos pelo serviço (envelope, watchdog, e-stop não-ferramenta), não pelo prompt. Hipótese a testar; não há evidência coletada aqui de incidentes.

### B.4 Lições de transporte (RQ8)
1. Não amarrar o padrão a um transporte: a **API de capacidades é o contrato**; transportes são bindings (ROS 2, Zenoh, gRPC, MCP, serial para educacional). dora e copper-rs convergem em Zenoh e ponte ROS 2, o que sustenta Zenoh como binding opcional, não obrigatório.
2. **Zero-copy** só compensa para payload grande (dora: > 4 KB); comandos de movimento são pequenos, então o requisito aí é latência e watchdog, não zero-copy. Imagens/pointcloud pedem caminho SHM.
3. **Determinismo e replay** (copper) são úteis para conformidade: gravar a sessão do app e reproduzir contra outro corpo (simulado) é um bom teste do padrão "mesmo app, outro corpo".
4. **Configuração versionada** (OM1 `version`, LeRobot features) -> manifesto com versão de esquema.
5. Cautela: números de desempenho dos READMEs são marketing até serem reproduzidos.

## Lacunas
LEGO/educação, referência oficial Unitree, `mobility_params` completo do Spot, os 3 papers (CaP, ChatGPT for Robotics, OXE), conectores do OM1 e o texto integral do UniCon não foram verificados.
