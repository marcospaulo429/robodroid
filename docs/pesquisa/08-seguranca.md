# 08 — Segurança em tempo de execução e isolamento de apps (RQ3)

Convenções: fonte em tudo; **[a confirmar]** = não verificado nesta rodada (citado de memória ou sem abrir a fonte). Verificado de fato nesta rodada: só as páginas do Spot SDK (seção 4). O resto precisa de conferência antes de virar texto normativo.

## 0. Resumo
- Padrão de arquitetura: **Simplex/RTA** — o app (complexo, não confiável) propõe; um **guardião simples** decide; um **controlador seguro** assume na falha.
- Isolar o app de verdade: ele **não pode** publicar no barramento do robô. Só fala com o guardião por um canal único.
- Modelo de referência de posse/e-stop/heartbeat: **Spot SDK** (lease + e-stop + time sync).
- O padrão **não é segurança funcional certificada** (H6). Normas abaixo mostram o que não podemos afirmar.

## 1. Simplex, RTA, monitores
| Item | O que é | Fonte |
|---|---|---|
| Simplex (Sha) | Controlador de alto desempenho não verificado + controlador de segurança simples e verificado + regra de decisão que troca para o seguro quando o estado se aproxima da borda da região segura | Sha, "Using Simplicity to Control Complexity", IEEE Software 18(4), 2001, DOI 10.1109/52.936 [a confirmar DOI]; Seto et al., ACC 1998 [a confirmar] |
| SOTER | Framework de RTA para robótica programada (linguagem P, ROS): módulos RTA com controlador avançado (AC), seguro (SC) e *decision module* com Δ (período de checagem) e comutação de volta ao AC | Desai et al., "SOTER: A Runtime Assurance Framework for Programming Safe Robotics Systems", DSN 2019, arXiv:1808.07921 |
| ROSRV | Monitoramento em runtime para ROS (interpõe-se nas mensagens, verifica propriedades e pode bloquear) | Huang et al., ICCPS 2014 [a confirmar] |
| ROSMonitoring | Monitores de propriedades para ROS/ROS 2, com filtro de mensagens | Ferrando et al., 2020 [a confirmar]; https://github.com/autonomy-and-verification/ROSMonitoring |
| Safe fallback | Monitor + parada controlada (ex.: collision_monitor do Nav2 reduz/zera velocidade) | docs Nav2 (ver 03-ros2.md) |

Lições e o que deu errado/limites:
- Simplex só vale se o **controlador seguro e a regra de decisão forem realmente simples** e a região segura for correta. A prova é tão boa quanto o modelo da planta (atrito, carga, latência). Para corpos arbitrários o manifesto declara limites, mas **não prova** que a parada cabe na distância disponível [recomendação do projeto, não fonte].
- A troca de volta ao app (SOTER: Δ e reentrada) causa oscilação se mal ajustada; no padrão, **reentrada só por comando explícito/handshake**, nunca automática após e-stop.
- Monitores ROS só veem o que passa pelo ROS; caminho paralelo (driver direto, Nav2 direto) o contorna (H1). Ver 03-ros2.md: cmd_vel desprotegido contorna tudo.
- Verificação de latência: o guardião é por si um ponto de falha; precisa de watchdog próprio (hardware ou processo separado).

## 2. Normas — o que um padrão de software pode e NÃO pode afirmar
Todas as referências a números de norma: títulos de catálogo ISO/IEC; texto pago, **não lido** [a confirmar conteúdo exato].

| Norma | Tema | Implicação |
|---|---|---|
| IEC 61508 (partes 1–7) | Segurança funcional geral; SIL 1–4; ciclo de vida, FMEDA, SFF | Certificação é de **sistema/produto + processo**; um padrão aberto não tem SIL |
| ISO 13849-1/-2 | Partes de comando relacionadas à segurança; PL a–e, categorias B,1,2,3,4, DC, MTTFd | Função de segurança (ex.: e-stop) é validada no equipamento |
| ISO 10218-1/-2:2025 | Robôs industriais e aplicações (revisão 2025; inclui incorporação de conteúdo da ISO/TS 15066 [a confirmar]) | Para robô industrial, integrador valida |
| ISO/TS 15066 | Colaboração humano-robô: limites de força/pressão/velocidade | Valores biomecânicos por região do corpo; **não aplicar sem avaliação** |
| ISO 13482 | Robôs pessoais/de cuidado (móvel servente, físico assistivo, carregador de pessoas) | Relevante para robôs domésticos/educacionais [a confirmar escopo] |
| ISO 3691-4 | Veículos industriais sem condutor (AGV/AMR) | Exige sensores de segurança certificados (scanner), parada, sinalização |
| IEC 61800-5-2 | Acionamentos elétricos: STO, SS1, SS2, SOS, SLS etc. | Funções de segurança **no drive**, não em software de app |
| IEC 60204-1 | Categorias de parada 0, 1, 2 | Vocabulário que adotamos |

Categorias de parada (IEC 60204-1) mapeadas:
- **Cat. 0**: corte imediato de energia aos atuadores (≈ STO da IEC 61800-5-2). Equivalente no Spot: `CUT` (verificado, seção 4).
- **Cat. 1**: desacelera controladamente com energia, depois corta (≈ SS1). Spot: `SETTLE_THEN_CUT`.
- **Cat. 2**: parada controlada mantendo energia, com monitoramento (≈ SS2); o robô fica "parado, energizado". Spot: não há equivalente direto citado [a confirmar].

O que o padrão **PODE** afirmar: formato de mensagens, semântica de lease, timeouts **máximos que o guardião deve impor**, que o app nunca tem acesso direto a atuadores, categorias de parada a acionar em cada evento, registro (log) de eventos.
O que **NÃO PODE**: que o robô é seguro para pessoas; SIL/PL; conformidade com ISO 10218/13482/3691-4/15066; tempo de parada garantido; que o guardião (software em SO não de tempo real) cumpre função de segurança. Isso cabe ao fabricante/integrador, com e-stop de hardware e drives com STO.

## 3. Isolamento do processo do app
| Mecanismo | Ganho | Limite / o que deu errado |
|---|---|---|
| Android (apps): UID por app, SELinux, permissões, `<uses-permission>` | Mesmo app só acessa o que declara; Intent/Binder com checagem de UID | Permissão "robô" não existe no Android; precisaríamos de permission custom assinada [a confirmar]. Fonte: https://source.android.com/docs/security/app-sandbox |
| Containers + namespaces (net/pid/mount) | Isola rede: app em namespace sem rota para DDS/barramento; só um socket Unix/vsock ao guardião | Container compartilha kernel; escape possível; ROS 2 DDS multicast atravessa se compartilhar rede do host (ver 03-ros2.md) |
| seccomp-bpf / AppArmor | Reduz syscalls | Perfil frágil; mantê-lo por app é caro |
| WASM/WASI (Component Model) | Capability-based: o app só chama imports que o host expõe (`robot.command(twist)`); portátil entre corpos; memória isolada | WASI/Component Model ainda em evolução (WASI 0.2 estável em 2024; 0.3 async em andamento [a confirmar]); desempenho/acesso a GPU/câmera limitado; fonte: https://component-model.bytecodealliance.org/ e https://wasi.dev |
| Viam modules | Módulos como processos separados falando gRPC via socket com o viam-server | Isolamento é de processo, **não** de segurança; módulo tem acesso amplo; viam-server não é guardião [a confirmar]; ver 02-viam.md |
| Spot SDK / Spot Core, Orbit | Apps externos (payload/PC) falam via gRPC com lease; o robô impõe limites internamente | Segurança na própria plataforma, não no app |

Recomendação de isolamento: **capability-based**. O app recebe um handle (socket ou import WASM) que só aceita comandos tipados e os encaminha ao guardião. Se o app é um APK Android: Binder/serviço do guardião com permissão signature; para ROS 2, o app **não** roda no mesmo domínio DDS (domain ID distinto ou SROS2 com ACL [a confirmar]).

## 4. Spot SDK como modelo de referência (verificado)
Fontes: https://dev.bostondynamics.com/docs/concepts/lease_service ; https://dev.bostondynamics.com/docs/concepts/estop_service ; https://dev.bostondynamics.com/docs/concepts/robot_services

**Lease**
- Um único dono por recurso por vez.
- `AcquireLease` quando não há dono; `RetainLease` periódico; sem retain o lease fica **stale** e outro cliente pode adquiri-lo; `ReturnLease` libera sem esperar o timeout; `TakeLease` toma à força — "só por humano que saiba o que está tomando".
- Recursos hierárquicos: "body" = tudo, com sub-recursos (arm, gripper, mobility/legs); dono do pai controla a subárvore. Isso casa com **base/braço** do robodroid.
- Sublease automático por comando, com números de sequência: raiz maior vence; epoch delimita comparação. Comandos de ex-dono são rejeitados (ex.: tablet rejeitado após outro cliente tomar).
- Valor do timeout do lease: **não consta** na página [a confirmar no código bosdyn].

**E-stop**
- "Serviço baseado em heartbeat, implementado em software." Endpoints registram-se, fazem check-in com resposta = complemento de 1 do *challenge*; resposta errada **não reinicia** o timeout. Cada endpoint tem timeout (máx. 65530 s para o `PDB_rooted`); ligar motor exige check-in mais recente que o timeout de cada endpoint. Níveis: `CUT`, `SETTLE_THEN_CUT`, `NONE`. Nova configuração apaga endpoints registrados e age como CUT.
- Não consta na página: valores padrão, e-stop em hardware, quem libera, certificação [a confirmar]. Importante: a própria página não afirma que seja de segurança certificada.

**Time sync**: cliente estabelece sincronização de tempo no nível da aplicação antes de comandar (robot_services). Útil porque comandos carregam *end time* e o robô rejeita o que já passou [a confirmar nos docs de comando].

Lições para nós: separar **lease (quem manda)** de **e-stop (parar tudo)**; e-stop com registro explícito e challenge; comandos com prazo absoluto + relógio sincronizado; hierarquia de recursos.

## 5. Posse de recursos em outros stacks
| Mecanismo | Semântica | Limite |
|---|---|---|
| ros2_control claim | Controladores reivindicam interfaces de comando; dois controladores não ativam a mesma interface | Posse por controlador, não por app; sem heartbeat do dono (ver 03-ros2.md) |
| twist_mux | Seleção por prioridade, timeout por fonte, lock por tópico/serviço | Prioridade fixa; sem identidade; fonte morta só some pelo timeout; sem posse exclusiva |
| Spot lease | Ver seção 4 | Referência |

Para base e braço: duas posses independentes (`base`, `arm`) sob um pai `robot` (modelo Spot).

## 6. Heartbeat / deadman: valores
- Alvo do projeto: heartbeat do app **0,5 s** (decisão do projeto). Recomenda-se checar a cada 100 ms e disparar se faltarem **2 batimentos** (1,0 s) [escolha do projeto; sem fonte].
- Valores típicos externos (conferir): nav2 collision_monitor e twist_mux usam timeouts de fração de segundo [a confirmar valores padrão]; diff_drive_controller `cmd_vel_timeout` padrão 0,5 s [a confirmar]. Spot: valores padrão do e-stop não constam nos docs lidos.
- Princípio: **comando sem renovação expira**; parar por perda de heartbeat usa **Cat. 1/2**, não Cat. 0, quando o robô está em movimento estável (parar de repente pode derrubar um bípede ou cair uma carga) [escolha de projeto].

## 7. Recomendações concretas

### 7.1 Camadas
1. **E-stop de hardware** (botão físico/rádio) corta energia dos atuadores (Cat. 0/STO), fora do software. Responsabilidade do fabricante; o padrão só exige que o manifesto declare se existe.
2. **Guardião** (processo/MCU separado do app): único publicador do comando final; aplica limites do manifesto (v, a, jerk, juntas, torque), idade de sensores, heartbeat, estado de e-stop.
3. **Árbitro** (acima do guardião): um dono por recurso (`base`, `arm`), leases, prioridade operador > app.
4. **App** (isolado): propõe comandos; sem acesso a barramento/DDS/drivers.
Fluxo: app → árbitro → guardião → controlador → hardware; e-stop de hardware em paralelo, independente.

### 7.2 Semântica de lease (proposta)
- Recursos: `robot` ⊃ {`base`, `arm`}. Lease = (recurso, dono, epoch, número de sequência, expiração).
- Operações: `acquire` (só se livre/stale), `retain` (= heartbeat 0,5 s), `return`, `take` (só operador humano, nível de prioridade superior, com log).
- Comando só é aceito com lease vigente e sequência maior que a anterior; senão rejeita.
- Lease perdido ⇒ comandos do ex-dono rejeitados + parada Cat. 2 em recurso (e Cat. 1 se movimento perigoso).

### 7.3 Categorias de parada
| Evento | Parada |
|---|---|
| E-stop do operador (software) | Cat. 1 por padrão, Cat. 0 se manifesto/estado exigir; **só o operador libera** (reset explícito, nunca automático) |
| Perda de heartbeat/lease expirado | Cat. 2 (parar e manter energia; reentrada exige novo lease) |
| Sensor velho (acima do limite do manifesto) | Cat. 2 no recurso afetado |
| Violação de limite do manifesto | Clamp; se persistir, Cat. 2 |
| Falha do próprio guardião (watchdog) | Cat. 0/1 pelo hardware |

### 7.4 O que o padrão EXIGE vs RECOMENDA
**Exige (MUST)**: guardião como único caminho de comando; heartbeat + expiração do comando; sensores velhos param movimento; e-stop liberado só pelo operador; um dono por recurso; app sem acesso direto ao barramento; manifesto com limites; aviso de não-certificação (abaixo); log de eventos de segurança.
**Recomenda (SHOULD)**: guardião em processo/MCU separado; app em sandbox (WASM ou container sem rede de robô); time sync + prazo absoluto no comando; reentrada com handshake; testes de injeção de falhas (kill do app, congelar sensor, soltar rede).
**Opcional/futuro**: assinatura de pacotes de app e SROS2 (ACL por nó) — nota futura, não requisito; ver https://docs.ros.org/en/rolling/Concepts/Intermediate/About-Security.html [a confirmar]; TEE/atestado.

### 7.5 Frase exata de não certificação
> "Este padrão e suas implementações de referência **não são segurança funcional certificada** e não declaram conformidade com IEC 61508, ISO 13849, ISO 10218, ISO/TS 15066, ISO 13482, ISO 3691-4 nem IEC 61800-5-2. O guardião é uma camada de mitigação em software; a segurança de pessoas depende de e-stop e proteções de hardware certificados e da avaliação de risco do fabricante/integrador."

## 8. Pendências
Ler normas (pagas) ou resumos oficiais; confirmar DOIs de Sha, ROSRV, ROSMonitoring; timeouts padrão do Spot (código bosdyn) e do diff_drive; estado WASI 0.3; permissão custom no Android; Cat. 2 no Spot.
