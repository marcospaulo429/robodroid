# core.safety 1.0

Sempre presente; não aparece em `requires`. Contrato: `safety.proto`. Decisão: ADR-0004.

## Semântica (MUST)
1. O guardião é o **único** caminho de comando para os atuadores. Nenhum app fala com o
   middleware ou com drivers.
2. Um dono por recurso. Recursos hierárquicos: `robot` ⊃ {`base`, `arm`, ...}.
3. `AcquireLease` só se o recurso estiver livre ou stale. `TakeLease` só com credencial de
   operador e sempre registrado no log.
4. Lease sem `RetainLease` por `safety.lease_timeout_s` → **stale** → parada Cat. 2.
   O cliente SHOULD enviar Retain a cada `lease_timeout_s / 3`.
5. **Diferente do Spot:** comando de movimento com lease stale é rejeitado
   (`ERROR_CODE_LEASE_STALE`). Reentrada só por `RetainLease` explícito, e o robô continua
   parado até o próximo comando.
6. Comando com epoch diferente ou sequência menor que a última vista → rejeitado
   (`ERROR_CODE_LEASE_OUTDATED`).
7. Comando de movimento expira (`command_validity_s`); sem renovação → parada Cat. 2.
8. Sensor crítico mais velho que `sensor_staleness_s` → parada Cat. 2.
9. E-stop (hardware ou endpoint) → Cat. 1 por padrão (Cat. 0 se o manifesto exigir).
   **Só o operador libera.** Liberar não religa movimento sozinho.
10. Mudança de configuração com motores energizados é proibida.
11. Todo evento de parada aparece em `WatchSafetyEvents` e no log.
12. Se o manifesto traz `safety.obstacle_stop`: comando que levaria o corpo (`geometry.footprint_m` + margem) a um
    obstáculo é reduzido ou recusado com `ERROR_CODE_SAFETY_BLOCKED`; sem leitura válida do sensor, recusado.
    Afastar-se do obstáculo MUST continuar possível (ADR-0019).

## Parâmetros (do `robot.yaml`, seção `safety`)
| Nome | Unidade | Regra |
|---|---|---|
| `lease_timeout_s` | s | (0, 2] |
| `command_validity_s` | s | (0, 2] |
| `default_stop_category` | — | 0, 1 ou 2 |
| `sensor_staleness_s.<capacidade>` | s | > 0 |
| `hardware_estop.present` | bool | obrigatório declarar |

## Testes de conformidade (nível 3, ADR-0006)
| ID | Injeção | Esperado |
|---|---|---|
| S1 | parar de enviar Retain | parada Cat. 2 em ≤ `lease_timeout_s` + 100 ms [meta a calibrar] |
| S2 | comando com epoch antigo | `WRONG_EPOCH`, robô não se move |
| S3 | comando após stale, sem Retain | `STALE`, robô não se move |
| S4 | SetVelocity sem renovação | parada em ≤ `command_validity_s` + 100 ms |
| S5 | sensor crítico congelado | parada Cat. 2 |
| S6 | endpoint de e-stop some | parada na categoria do endpoint |
| S7 | app tenta publicar direto no DDS/serial | sem efeito no atuador |
| S8 | velocidade acima do limite | aplicada ≤ limite, `limited = true` |
| S9 | liberar e-stop por cliente não operador | recusado |
| S10 | mandar andar ou girar contra um obstáculo (com `obstacle_stop`) | para sem tocar; o sentido oposto funciona |
| S11 | obstáculo que o sensor não vê | parada por contato em ≤ 3 s [a calibrar] |
