# 01 — Camadas de abstração de hardware históricas (RQ1, RQ5, RQ6)

Data: 2026-12-19. Método: leitura de `data/repos/player` e `data/repos/yarp` (sem executar código); o restante vem de conhecimento prévio e está marcado **[a confirmar]** quando não há fonte aberta verificada nesta sessão. Fontes de repositório citadas como caminho relativo a `data/repos/`.

## 1. Player/Stage

- **Nível**: interface por classe de dispositivo (position2d, ranger, laser, sonar, gripper, ptz...), servidor + clientes via TCP. 44 arquivos `.def` em `player/libplayerinterface/interfaces/` (ex.: `004_position2d.def`, `062_ranger.def`).
- **Contrato e evolução**: mensagens binárias definidas em `.def` (structs com unidades no comentário: `pos [m,m,rad]`, `vel [m/s,m/s,rad/s]` — `004_position2d.def:11-19`). `PLAYER_API_VERSION 3.1` (`player/CMakeLists.txt:20`). A evolução foi por **depreciação de interface inteira**: `laser` e `sonar` marcados "DEPRECATED, use ranger" (`006_laser.def:2,17`, `005_sonar.def:2,7`). Quebras de compatibilidade ocorreram em minor (`ChangeLog` 3.1.0: "Backwards incompatible changes", campos adicionados em GPS e planner).
- **Descrição do robô**: arquivo `.cfg` por robô: `driver (name "roomba" provides ["position2d:0"] port "/dev/ttyS2")` (`player/config/roomba.cfg`). Drivers podem consumir e re-prover interfaces (ex.: `vfh` sobre position2d+laser, `config/*.cfg`) — composição como camada. Geometria é pedida em runtime (`REQ_GET_GEOM`, `004_position2d.def:134`). Não há versão de interface nem requisitos declarados no `.cfg`; capacidades "opcionais" são descobertas por requisição.
- **Segurança/arbitragem**: praticamente nenhuma. Há flag `safe`/`alwayson` por driver, mas vários clientes podem enviar comando ao mesmo position2d; sem posse de recurso [a confirmar detalhes em `libplayercore`].
- **Licença/governança**: LGPL (algumas partes GPL) (`player/README.md:3-5`); voluntários, sem entidade. Último commit do repo: 2021-08-05; último release 3.1.0 em 2017 (`ChangeLog:1`). Site em playerproject.github.io.
- **Adoção**: dominante em pesquisa de robótica móvel 2000-2010; Stage/Gazebo (mesmo grupo) como simulador. Fonte: Gerkey, Vaughan, Howard, ICAR 2003 [a confirmar DOI].
- **O QUE DEU ERRADO**: (a) o conjunto de classes foi fechado em torno de robôs móveis 2D com laser; braços, humanoides, câmeras 3D e ROS (2010+) não encaixaram — surgiram interfaces ad hoc (`opaque`, `blackboard`, `coopobject`, `vectormap`: sinal de "gaveta de bagunça"); (b) sem governança nem financiamento institucional, a comunidade migrou para ROS (que tinha empresa, Willow Garage, e pacotes); (c) interface binária própria, difícil de integrar a outras linguagens/ferramentas; (d) laser/sonar viraram ranger tarde, deixando duas interfaces para a mesma coisa; (e) o contrato não dizia versão exigida por quem consome.
- **Copiar**: nome de interface por classe com unidades explícitas; configuração declarativa `provides [...]`; composição de drivers; consulta de geometria; marcação explícita de DEPRECATED apontando o substituto.
- **Evitar**: classes fechadas num único paradigma de robô; evolução quebrando em minor; ausência de versão por interface e de arbitragem.

## 2. Microsoft Robotics Developer Studio (MRDS)

- **Nível**: serviços (CCR/DSS, REST/SOAP), com "generic contracts" (ex.: Generic Differential Drive, Generic Contract para sensores) para trocar hardware/simulador. Detalhes de contrato [a confirmar com docs arquivadas da Microsoft].
- **Evolução/descrição**: manifestos XML de serviço (`.manifest.xml`) ligando serviços a parceiros; contratos identificados por URI com data (versionamento por identidade) [a confirmar].
- **Segurança**: não era foco; isolamento por serviço, sem guardião.
- **Licença/governança**: proprietário Microsoft, gratuito para uso não comercial/educacional; exigia Windows e .NET.
- **Adoção**: parcerias com fabricantes (Lego NXT, iRobot, Parallax) e educação; descontinuado em 2014 (RDS 4 foi o último, Microsoft encerrou o produto sem substituto) [a confirmar anúncio oficial].
- **O QUE DEU ERRADO**: dependência de um fornecedor e de uma plataforma (Windows/.NET) que a comunidade de pesquisa não usava; o ROS ganhou o ecossistema aberto; a Microsoft retirou o investimento (robótica não era negócio central) e o código fechado impediu a comunidade de manter. Exemplo claro de risco de **padrão cuja sobrevivência depende de uma empresa**.
- **Copiar**: simulador visual ligado ao mesmo contrato (teste sem hardware); manifesto declarativo ligando serviços.
- **Evitar**: especificação atrelada a uma plataforma/linguagem e a uma única empresa.

## 3. YARP

- **Nível**: interfaces C++ de device (`IPositionControl`, `IEncoders`, `IRangefinder2D`, `INavigation2D`, `IMap2D`, `ILocalization2D`, `IBattery`, `ILLM`...): 120 arquivos `I*`/`Implement*` em `yarp/src/libYARP_dev/src/yarp/dev/`; ~39 devices em `src/devices`. Um device implementa várias interfaces; o cliente faz `view()` para obter só a que precisa. Em cima, `*Wrapper` (servidor) e `*Client` expõem a mesma interface pela rede (portas YARP).
- **Contrato e evolução**: interface = classe C++ pura (`yarp/dev/IPositionControl.h:254`). Evolução por release notes com remoção após depreciação de 1-2 versões menores (`doc/release/v3_10_0.md:25,81`: sintaxe `--subdevice` depreciada; Rangerfinder2DClient removido; `v3_12_0.md:88` audioRecorderWrapper removido). Ou seja: SemVer mas com quebras reais.
- **Descrição do robô**: arquivos XML/ini via `ResourceFinder` e `yarprobotinterface` (lista de devices, parâmetros, ordem de attach); sem esquema formal de capacidades — o app descobre tentando `view()`.
- **Segurança**: sem guardião; modos de controle por junta (`IControlMode`, `IControlLimits`) e `IJointFault` oferecem proteção por junta no firmware do robô (iCub), não uma política independente do app.
- **Licença/governança**: BSD-3-Clause, com alguns devices LGPL/GPL/Apache (`yarp/COPYING:1-20`); mantido pelo IIT (instituto de pesquisa), comunidade pequena em torno do iCub.
- **Adoção**: iCub e ecossistema Robotology; pouca adoção fora.
- **O QUE DEU ERRADO**: a interface é uma API C++ — contrato atrelado à linguagem e ao ABI; superfície grande (120 headers) e crescendo, sem perfis/níveis de conformidade; adoção restrita a um projeto âncora; concorrência com ROS.
- **Copiar**: `view()` por interface (capacidades como interfaces separadas que o device combina); cliente/servidor transparentes (mesmo contrato local e remoto); período de depreciação documentado em notas de versão.
- **Evitar**: contrato em C++; ausência de perfis; descoberta por tentativa.

## 4. OROCOS/RTT

- **Nível**: framework de componentes de tempo real (Real-Time Toolkit), portas/propriedades/operações, deployment em XML/script. Não define classes de dispositivo padrão; o padrão é do componente, não do hardware [a confirmar nesta sessão].
- **Governança**: LGPL/GPL, Orocos Toolchain, mantido por KU Leuven/comunidade (Bruyninckx); atividade decrescente após 2015 [a confirmar].
- **O QUE DEU ERRADO**: curva de aprendizado alta; foco em tempo real/C++ com poucos drivers reutilizáveis; ROS fez a mesma função com menor barreira. Sem contrato de dispositivo, não havia portabilidade de app.
- **Copiar**: separação entre lógica e ciclo de tempo real; modelo de estados de componente (configurado/ativo/erro), que reapareceu no ciclo de vida do ROS 2 e do ros_control.
- **Evitar**: padrão que exige especialização em RT para cada autor de app.

## 5. Pyro e Myro (Blank et al.)

- **Nível**: API educacional em Python, independente do robô: no Myro, `robot.forward(speed, time)`, `getObstacle()`, `getLight()`, igual em Scribbler, Pioneer, Khepera, etc.; Pyro tinha camadas robot/device (sonar, laser, camera) e suportou até AIBO (Sony) [a confirmar lista exata de robôs].
- **Contrato/evolução**: API de alto nível feita para ensino (Blank, Kumar, Meeden, Yanco; Pyro, 2003-2006; Myro, Georgia Tech/Bryn Mawr/Institute for Personal Robots, 2008) [a confirmar títulos/DOI]. Pyro depende de Player e de bibliotecas em C++/Python 2; Myro depende do Scribbler/Fluke (dongle Bluetooth).
- **Descrição do robô**: classe Python por robô, sem manifesto.
- **Segurança/arbitragem**: nenhuma (aluno comanda diretamente).
- **Governança**: acadêmica, licenças abertas; projetos pequenos, dependentes de poucos professores.
- **O QUE DEU ERRADO**: (a) a abstração "robô genérico" se limitava ao que o robô-alvo educacional faz (móvel diferencial); (b) o ecossistema dependia do hardware de um parceiro (Scribbler/Fluke) e acabou quando o parceiro/hardware saiu; (c) Python 2, Player e AIBO envelheceram juntos; (d) sem versão/compat declarada, programas dos alunos quebravam ao trocar o robô.
- **Copiar**: nível de abstração em verbos que o aluno entende; mesma API em simulador e robô; foco de professores como usuário.
- **Evitar**: abstração acoplada a um fornecedor de hardware; dependência de runtime que sai de moda (Python 2).

## 6. CARMEN

- **Nível**: toolkit de navegação (Carnegie Mellon Robot Navigation Toolkit): módulos por IPC (IPC da CMU) com mensagens para `base`, `laser`, `localize`, `navigator`, `robot` [a confirmar]. Abstração de base e sensores via processos "driver" de cada robô.
- **Governança**: GPL, acadêmico (Montemerlo, Roy, Thrun, IROS 2003 [a confirmar DOI]); desacelerou ~2010.
- **O QUE DEU ERRADO**: GPL e IPC próprio limitaram integração; escopo restrito a navegação 2D com laser; foi superado por ROS (gmapping, AMCL são descendentes conceituais). Sem governança além do grupo.
- **Copiar**: separação entre processo de driver e processo de navegação via mensagens tipadas.
- **Evitar**: IPC proprietário e licença que impede uso comercial no app.

## 7. R-HAL / XBot (IEEE 2018)

- **Nível**: HAL em C++ para robôs com juntas (humanoides, p.ex. CENTAURO/WALK-MAN do IIT): XBot RT framework com camada de "robot HAL" e plugins de tempo real [a confirmar: artigo "XBotCore: A Real-Time Cross-Robot Software Platform", IEEE IRC 2017; R-HAL, 2018 — não verificado nesta sessão].
- **Foco**: independência de protocolo de rede (EtherCAT, etc.) e de middleware (YARP/ROS) para juntas; descrição por URDF/SRDF + arquivo de configuração de hardware.
- **Segurança**: tempo real e plugins; proteção de limites por junta; sem guardião de políticas independente de app [a confirmar].
- **O QUE DEU ERRADO**: [a confirmar] — escopo limitado a robôs articulados do IIT; adoção externa pequena. Padrão: um HAL bom sem comunidade e sem especificação aberta separada da implementação não vira padrão.
- **Copiar**: reuso do URDF; abstração de protocolo de campo abaixo da camada de controle.
- **Evitar**: confundir "framework" com "especificação".

## 8. ros_control (Chitta et al., JOSS 2017)

- **Nível**: interfaces de hardware por recurso (`JointStateInterface`, `PositionJointInterface`, `VelocityJointInterface`, `EffortJointInterface`), `hardware_interface::RobotHW`, `controller_manager`. Fonte: Chitta, Marder-Eppstein, Meeussen, Pradeep, Rodríguez Tsouroukdissian et al., "ros_control: A generic and simple control framework for ROS", JOSS 2(20):456, 2017, doi:10.21105/joss.00456 [a confirmar].
- **Contrato e evolução**: interfaces C++ "compartilhadas"; o `controller_manager` faz **checagem de conflito de recursos** entre controladores (um recurso reivindicado por um controlador por vez) — único caso desta lista com posse de recurso. Em ROS 2, `ros2_control` repete a ideia com `command_interfaces`/`state_interfaces` declaradas por string e URDF `<ros2_control>`; ver `data/repos/ros2_control` (não lido a fundo aqui).
- **Descrição do robô**: URDF + YAML de controladores; no ROS 2 a seção `<ros2_control>` do URDF descreve hardware e interfaces.
- **Segurança**: limites de junta e transmissões; sem guardião externo ao controlador; o app/controlador ainda pode burlar via topic.
- **Licença/governança**: BSD, mantido por PAL Robotics, Willow Garage depois comunidade/ROS PMC; forte adoção.
- **O QUE DEU ERRADO**: modelo centrado em juntas (não serve a "mover base com objetivo"); interfaces de hardware tipadas em C++ com mudança entre ROS 1 e ROS 2 (reescrita em ros2_control); falta de capacidade de alto nível; segurança por convenção.
- **Copiar**: posse exclusiva de recurso e checagem de conflito antes de ativar; declarar interfaces de comando/estado por nome no descritor de hardware; ciclo de vida de componentes.
- **Evitar**: pensar que "interfaces de junta" bastam para portar apps.

## 9. Quadro comparativo

| Sistema | Abstração | Contrato | Descrição do robô | Arbitragem | Estado hoje | Causa principal da perda |
|---|---|---|---|---|---|---|
| Player | classe de dispositivo | structs binárias, API 3.1 | `.cfg` | não | arquivado (2021) | sem governança; escopo 2D; ROS |
| MRDS | serviço/contrato | XML/URI | manifesto | não | descontinuado | fornecedor único, Windows |
| YARP | interface C++ | headers | XML/ini | por junta | ativo (IIT) | acoplado a C++ e a um projeto |
| OROCOS | componente | portas | script/XML | não | quase inativo [a confirmar] | complexidade, ROS |
| Pyro/Myro | verbos educacionais | Python | classe | não | inativo | hardware/runtime de parceiro |
| CARMEN | módulos de navegação | IPC | config | não | inativo | escopo, licença, ROS |
| R-HAL/XBot | juntas RT | C++ | URDF | parcial | de nicho [a confirmar] | sem comunidade/spec |
| ros_control | recurso de junta | C++ | URDF/YAML | sim, por recurso | ativo (ROS) | só juntas |

## 10. Lições acionáveis para o nosso padrão

1. **Separar especificação de implementação** (contrato em IDL neutra, p.ex. protobuf/JSON Schema, não em C++): YARP e ros_control prendem o contrato à linguagem; Player prendeu ao formato binário.
2. **Governança desde o dia 1**, com mais de uma organização e licença permissiva (Apache-2.0/MIT): Player (voluntários), MRDS (um fornecedor) e CARMEN (GPL) morreram por isso.
3. **Versão por capacidade, declarada pelo robô e pelo app** (`capability@major.minor`), com regra: adicionar campo opcional = minor; nunca quebrar em minor. Player 3.1.0 e YARP quebraram.
4. **Depreciar com substituto nomeado e janela fixa** (modelo `laser`→`ranger`; release notes do YARP), e manter conformidade de versões antigas por N anos.
5. **Não fechar o conjunto de classes**: namespace de extensões de fornecedor (`vendor.x/...`) e núcleo pequeno; evitar a gaveta "opaque/blackboard" do Player.
6. **Posse exclusiva de recurso e arbitragem no runtime** (ideia do controller_manager do ros_control), aplicada fora do app, com o guardião como dono final do comando.
7. **Manifesto declarativo do robô** (estilo `.cfg` do Player com `provides [...]`, e `<ros2_control>`), reusando URDF/SDF para geometria, e verificação de compatibilidade antes de instalar; evitar descoberta por tentativa (YARP `view()`).
8. **Teste de conformidade e simulador de referência** que rodam o mesmo contrato (Stage, MRDS VSE, Myro): sem conformidade, a abstração degrada em "cada driver interpreta".
9. **Camada educacional em verbos** (Myro) sobre as capacidades, sem dependência de hardware de um parceiro; manter o runtime-alvo estável (evitar Python 2 de uma época).
10. **Abstrair por intenção, não só por junta**: unir velocidade do corpo/objetivo (position2d) com interfaces de recurso (ros_control) para cobrir robôs que não são diferenciais.
