# ADR-0004 — Segurança em camadas: e-stop de hardware → árbitro com leases → guardião único publicador

- Status: aceito (a revisar) · refinado por [ADR-0013](0013-refinamentos-da-especificacao-v0-1.md)
- Data: 2026-12-19
- Perguntas: RQ3 · Hipóteses H1, H6, H7 · Atributos: segurança física (prioridade 3)

## Contexto
No v2, o guardião vive no robod, mas: (H1) Nav2 publica velocidade direto em `/cmd_vel` e MoveIt
manda trajetória direto ao ros2_control — o guardião é contornado; (H7) o processo do app pode
abrir o DDS e publicar sozinho; (H6) o texto sugere segurança física sem certificação.
Evidência em `03-ros2.md` e `08-seguranca.md`:
- ros2_control: claim exclusivo de interfaces (`resource_manager.cpp:1909-1924`) = exclusão mútua
  estática, sem posse por app nem e-stop.
- diff_drive `cmd_vel_timeout` 0,5 s; steering/mecanum `reference_timeout` 1,0 s; desligáveis (0).
- Nav2: `cmd_vel_nav → velocity_smoother → collision_monitor → cmd_vel`; collision_monitor é filtro,
  não guardião completo.
- twist_mux: prioridade estática, locks e timeouts, sem dono por app.
- Spot SDK: **lease** (acquire/retain/return/take, com epoch/sequência) + **E-Stop por heartbeat**
  em software (CUT / SETTLE_THEN_CUT). É o modelo mais maduro encontrado.
- Viam: heartbeat de sessão opt-in (`heartbeat_window`, `robot.proto:367-370`; valor padrão de 2 s [a confirmar]), sem e-stop nem posse exclusiva.
- `ROS_DOMAIN_ID`/`ROS_AUTOMATIC_DISCOVERY_RANGE` não são barreira de segurança.
- Simplex/RTA: o fallback só é confiável se for simples; reentrada automática oscila (SOTER).

## Alternativas
| Alternativa | Quem | Prós | Contras |
|---|---|---|---|
| Limites dentro do app/SDK | LeRobot (corta ação no robô) | Simples | App malicioso ou travado ignora |
| twist_mux + collision_monitor | ROS 2 | Pronto | Só Twist, sem posse por app, sem heartbeat de app, sem braço |
| Heartbeat de sessão opt-in | Viam | Leve | Opt-in = não garante nada |
| Lease + e-stop por heartbeat + guardião único publicador | Spot SDK, Simplex | Garantias claras, modelo provado em campo | Mais estado para gerenciar |

## Decisão
Camadas (de baixo para cima):
1. **E-stop de hardware** independente (fora do escopo do software; MUST que o fabricante declare
   no manifesto se existe e de que tipo).
2. **Guardião**: o ÚNICO publicador do comando final para o controlador (base e braço). Nav2 e
   MoveIt são remapeados para entregar ao guardião (`cmd_vel_nav` → guardião; trajetórias via
   controlador com limites/escala do guardião). Faz: limites do manifesto, expiração de comando,
   sensor crítico velho → parada, e-stop lógico. SHOULD rodar em processo separado (ou MCU).
3. **Árbitro com leases** (modelo Spot): recursos hierárquicos `robot ⊃ {base, arm}`; operações
   `acquire` (se livre ou stale), `retain` (= heartbeat; cadência definida no ADR-0013: `lease_timeout_s / 3`), `return`, `take` (só
   operador, com log). Comando de ex-dono é rejeitado por epoch/sequência.
4. **App isolado**: sem acesso ao middleware nem a drivers; fala só com o robod por um canal com
   credencial de sessão. Isolamento mínimo: outro usuário + namespace de rede sem o DDS; SHOULD
   container/WASM (camadas, nenhuma é prova).

Categorias de parada (IEC 60204-1): e-stop do operador = Cat. 1 (Cat. 0 se o manifesto exigir),
só o operador libera, reentrada por handshake explícito; lease perdido / heartbeat perdido / sensor
velho = Cat. 2 (parada controlada mantendo energia).

**MUST:** guardião único caminho; expiração de comando; sensor velho para; e-stop liberado só
pelo operador; um dono por recurso; limites no manifesto; log de eventos.
**SHOULD:** guardião em processo separado; sandbox; time sync com prazo absoluto; testes de
injeção de falhas.

Declaração obrigatória na especificação:
> "Este padrão e suas implementações de referência não são segurança funcional certificada e não
> declaram conformidade com IEC 61508, ISO 13849, ISO 10218, ISO/TS 15066, ISO 13482, ISO 3691-4
> nem IEC 61800-5-2. O guardião é uma camada de mitigação em software; a segurança de pessoas
> depende de e-stop e proteções de hardware certificados e da avaliação de risco do
> fabricante/integrador."

## Lições que pesaram
Viam: segurança opt-in não protege. ROS 2: watchdogs desligáveis e vários publicadores. Spot:
lease + e-stop por heartbeat funcionam em campo. SOTER: reentrada automática é perigosa.

## Trade-offs aceitos
Remapear Nav2/MoveIt dá trabalho de integração por robô (mitigação: o adaptador ROS 2 de
referência já faz). Latência de uma etapa a mais (meta < 5 ms continua).

## O que validar depois
Injeção de todas as falhas da tabela do v2 + "app tenta publicar direto no DDS" → 100% reação correta.
Medir tempo até parada por categoria.
