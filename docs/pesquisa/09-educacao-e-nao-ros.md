# 09 - Robótica educacional multi-robô e robôs sem ROS (RQ8, H8)

Método: Open Roberta lido por grep em `data/repos/openroberta-lab` (nada executado). Os demais itens vêm de **conhecimento prévio, sem verificação online nesta rodada**, e levam [a confirmar]. Caminhos citados são relativos a esse repo.

## Parte A - Educação multi-robô

### A1. Open Roberta Lab (evidência no repo)
- **Um programa em blocos (XML "NEPO") é independente de robô.** Cada robô é um *plugin* (módulos `RobotArdu`, `RobotEV3`, `RobotMbed`, `RobotSpike`, `RobotThymio`, `RobotWeDo`, `RobotNXT`, `RobotEdison`, `RobotNAO`, `RobotCyberpi`...) com um `.properties` próprio, por exemplo `RobotSpike/src/main/resources/spikePybricks.properties`.
- O `.properties` declara: toolbox de blocos por nível (`robot.program.toolbox.beginner/expert`), programa e **configuração** padrão (`robot.configuration.default`, o hardware/portas), extensão do artefato (`py`, `cpp`...), `robot.helperMethods` (yml), e uma cadeia de *workers* Java por etapa (`validate.and.collect`, `generate`, `setup`, `compile`...) com *workflows* nomeados (`showsource`, `compile`, `run`, `runnative`...). Ou seja: **o mesmo programa vira Python/C++/bytecode por geração de código por robô**, não por abstração em tempo de execução.
- Lista de robôs habilitados por instância: `robot.whitelist` em `OpenRobertaServer/src/main/resources/openRoberta.properties` (~35 entradas: ev3, nxt, spike, thymio, wedo, microbit, calliope, mbot, arduino uno/nano/mega, nao, robotino, edison...).
- **Simulador** compartilhado (`robot.multisim = true`, geração de "stack machine" para simulação): o mesmo programa roda no simulador e no robô.
- **Conexão varia muito por robô** (`OpenRobertaWeb/src/app/roberta/controller/connections/connections.ts`):
  - Thymio: WebSocket para um serviço local, `ws://localhost:8597` (Thymio Device Manager), que é um *daemon* no PC. Já é a topologia "adaptador local falando com o robô".
  - Spike/Pybricks: **Web Bluetooth** direto do navegador (`navigator.bluetooth.requestDevice`, UUIDs GATT do Pybricks BLE).
  - Calliope/micro:bit: WebUSB + DAPLink (`dapjs`), "autoConnection".
  - Arduino: `robot.connection.commandLine` com `avrdude` e `{serial.port}` (upload por ferramenta local, assinada).
  - TXT4: `robot.connection = token` (código/token via nuvem).
  - Outro WebSocket em `ws://127.0.0.1:8991` (nome do serviço [a confirmar]).
- Conclusão: o Open Roberta **não tem um protocolo único de execução**; ele tem uma camada de *compilação* por robô e N *conectores* ad hoc. Funciona porque o professor usa um único editor; o custo é um plugin Java pesado por robô.

### A2. Os demais (sem verificação nesta rodada)
- **Pybricks**: firmware Python para hubs LEGO (SPIKE Prime/Essential, Technic, City, BOOST, EV3). API `pybricks.hubs/pupdevices/parameters` com mesmo código em hubs diferentes, variando classe do hub e portas. Protocolo BLE próprio (serviço GATT Nordic UART-like, comandos de *download/start/stop*, eventos de stdout) e `pybricksdev`/Pybricks Code usam Web Bluetooth. [a confirmar nos docs oficiais]. É o melhor exemplo de "API multi-hub" real e de transporte BLE aberto.
- **LEGO SPIKE (oficial)**: app Scratch-like e Python (MicroPython) com protocolo serial/BLE próprio; o app SPIKE 3 muda o ecossistema vs. SPIKE 2 / Mindstorms Inventor, o que fragmentou o legado [a confirmar].
- **micro:bit / MakeCode**: editor no navegador, flash via WebUSB (DAPLink); bluetooth/radio para controle. Cada placa/extensão de robô (Maqueen, Kitronik...) é uma *extensão* de blocos, sem API comum; o mesmo código só roda onde a extensão/pinagem coincide [a confirmar].
- **Scratch**: *extensions* (scratch-vm) falam com dispositivos por **Scratch Link** (WebSocket local `ws://localhost:20111` para BLE/serial) ou, na versão nova, Web Bluetooth/WebSerial. Precedente direto do padrão "navegador + adaptador local por WebSocket/JSON-RPC". Dores conhecidas: instalar/atualizar o Scratch Link é obstáculo em escolas, e não funciona em Chromebook em certos casos [a confirmar].
- **Thymio/Aseba**: robô com VM Aseba; Thymio Device Manager expõe WebSocket; VPL/Blockly/Scratch/Python (`tdmclient`) usam o mesmo caminho. Funcionou bem por ter um único contrato (eventos + variáveis) [a confirmar].
- **Pyro/Myro** (Georgia Tech/Bryn Mawr): API Python com `Robot` abstrato e subclasses (Scribbler, Pioneer, Khepera...), o ancestral mais próximo da H8. Parou de evoluir; ficou preso a Python 2 e a bluetooth serial antigo [a confirmar].
- **VEX** (VEXcode, V5/IQ): ecossistema fechado por família; API Python/C++ por plataforma sem portabilidade entre famílias; VEXcode tem versão web [a confirmar].

### A3. Síntese: o que funcionou, fragmentou, dores
- **Funcionou**: (1) editor único + plugin por robô (Open Roberta) e simulador comum; (2) um ponto de entrada de conexão no navegador (Web Bluetooth/WebUSB), sem instalação; (3) API por hub com mesmas classes e variação de portas (Pybricks); (4) daemon local com WebSocket (Thymio TDM, Scratch Link).
- **Fragmentou**: cada fabricante com protocolo/firmware/IDE próprio; versões do mesmo kit incompatíveis (SPIKE 2/3, EV3 vs. SPIKE, micro:bit v1/v2); extensões sem API comum (micro:bit, Scratch); abandono (Myro, NXT).
- **Dores de professor** (recorrentes, [a confirmar] fora do repo): instalar drivers/daemon em máquinas gerenciadas; Chromebook sem permissão de instalar; Bluetooth instável em sala com 30 kits; pareamento de dispositivo certo ("qual robô é o meu?"); firmware desatualizado; mudar de kit exige reaprender.
- **O que deu errado/limite desta pesquisa**: não verifiquei online; contagem e UUIDs vêm só do repo quando citados; não li o código dos geradores do Open Roberta a fundo.

## Parte B - Robôs sem ROS e transporte (RQ8)

### B1. Onde roda o robod quando o robô é um microcontrolador
O MCU (micro:bit, ESP32, Arduino, hub LEGO) não roda ROS 2 nem um robod completo. Opções:
1. **robod no host (PC/tablet/Chromebook do aluno)** + **adaptador** (driver) que traduz as capacidades do padrão para serial/BLE/Wi-Fi do robô. É exatamente o que Thymio TDM, Scratch Link e o Open Roberta já fazem. Firmware do robô fica mínimo ou é o firmware existente (Pybricks, Firmata, Aseba).
2. **robod embarcado** só em robôs com Linux (RPi, Jetson, TurtleBot): topologia da proposta v2.
3. **robod num mini-gateway da sala** (RPi/ESP32 como ponte Wi-Fi para vários kits): útil quando o aluno só tem navegador.
4. **MCU como par do contrato** (micro-ROS/zenoh-pico/Firmata no robô) com um robod "fino" ou sem robod: o próprio MCU fala o protocolo.

Recomendação: **1 e 2 de primeira classe; 3 opcional; 4 como caminho avançado.**

### B2. Tecnologias para MCU (conhecimento prévio, [a confirmar] versões)
- **Firmata**: protocolo serial (MIDI-like) para controlar pinos de Arduino a partir de um host; bibliotecas em muitas linguagens. Simples, ótimo para adaptador no host; baixo nível (pinos, não capacidades); sem segurança.
- **micro-ROS**: ROS 2 em MCU via XRCE-DDS com um *agent* no host (serial/UDP). Exige RTOS (FreeRTOS/Zephyr) e agent; footprint maior; bom para quem já usa ROS, pesado para sala de aula.
- **Zenoh / zenoh-pico**: zenoh-pico é cliente C para MCU (ESP32, Arduino, Zephyr), pub/sub/query sobre serial, TCP, UDP, BLE (suporte [a confirmar]); roteador `zenohd` ou plugin web (`zenoh-plugin-remote-api`, WebSocket) permite navegador. Leve, mas é infraestrutura a mais (roteador).
- **Pybricks BLE**: protocolo aberto no hub (a mesma coisa que o Open Roberta usa por Web Bluetooth em `connections.ts`); adaptador no host ou no navegador fala direto.

### B3. Transporte do contrato app↔robod
| Opção | Prós | Contras |
|---|---|---|
| gRPC (HTTP/2, protobuf) | contrato tipado, streaming, geração de código, já é a proposta v2 | navegador não fala gRPC nativo: precisa **gRPC-Web** (via proxy Envoy ou `grpc-web`/Connect) e perde streaming bidirecional; pesado em MCU (nanopb possível, mas HTTP/2 não); [a confirmar] |
| Connect (Buf) | protobuf com HTTP/1.1+JSON, funciona em navegador e é compatível com gRPC | menos difundido em Python/embarcados [a confirmar] |
| WebSocket + JSON | roda em qualquer navegador/Chromebook, trivial, precedentes (Scratch Link, Thymio TDM no Open Roberta) | sem tipagem nativa, sem esquema (mitigável com JSON Schema/protobuf-JSON) |
| Zenoh | pub/sub + query, MCU + nuvem + navegador (via WebSocket), baixa latência | roteador a mais; ecossistema menor; [a confirmar] maturidade de binding web |

Peso do gRPC em embarcado: biblioteca C core grande, HTTP/2 e TLS; inviável em ESP32/Arduino. Não se pede gRPC no MCU, só no robod.

### B4. Chromebook e navegador
Chromebook: sem instalar daemons; Web Serial, WebUSB e Web Bluetooth funcionam no Chrome/ChromeOS (não em Safari/iOS, Firefox sem suporte) [a confirmar]. Logo o **adaptador precisa poder rodar no navegador** (em WASM/JS) falando direto com o robô, e o app/IDE falar com o robod por WebSocket/JSON ou gRPC-Web. Um daemon local (estilo Scratch Link) é problema em máquinas gerenciadas.

## Recomendações

**Topologias suportadas** (todas expõem o mesmo contrato de capacidades):
- T1 robod embarcado no robô (Linux/ROS 2): perfil "real".
- T2 robod no host + adaptador remoto (serial/BLE/Wi-Fi/USB): perfil educacional; o adaptador é um *driver* com interface mínima definida pelo padrão.
- T3 robod/adaptador **no navegador** (WASM/JS com Web Serial/BLE/USB) para Chromebook, com a mesma API que T2.
- Gateway de sala e MCU-nativo (zenoh-pico/micro-ROS) como extensões opcionais.

**Transporte do contrato**: definir o contrato em **protobuf** (fonte única) e publicar dois *bindings* normativos: **gRPC** (T1, apps nativos) e **WebSocket/JSON** (ou Connect) obrigatório para navegador/educacional, com mapeamento 1:1 documentado. ROS 2 fica **opcional por baixo**, nunca exigido. Zenoh = transporte opcional entre robod e MCUs/robôs, não o contrato do app.

**O que muda no padrão para o perfil educacional**:
1. ROS 2 opcional; capacidades mínimas (motores, distância, luz, LED, som, botões) com perfis degradados e descoberta de capacidades em tempo de execução.
2. Manifesto do robô declarativo (como `*.properties` + "configuração" do Open Roberta): portas, sensores, limites, conector.
3. Interface de adaptador/driver separada do robod, com ciclo de vida de conexão (pareamento, "qual é o meu robô", reconexão) como parte do contrato, pois é a maior dor em sala de aula.
4. Operação offline/sem instalação e sem nuvem; execução tanto "streaming" (app no host controla ao vivo) quanto "download" (programa vai ao MCU), pois kits como Pybricks/micro:bit/Arduino rodam o código no robô.
5. Simulador compatível com o contrato (precedente: `multisim` do Open Roberta).
6. Segurança leve para criança (ver 08-seguranca.md): pareamento por código visível, sem credenciais.

Risco aberto: o contrato de "capacidades de alto nível" pode não mapear em kits que só executam programas compilados (Arduino/Open Roberta); isto exige o modo "download", que desvia da ideia de app Python remoto.
