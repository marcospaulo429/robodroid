# ADR-0009 — Contrato em protobuf com dois bindings normativos; três topologias

- Status: aceito (a revisar)
- Data: 2026-12-19
- Perguntas: RQ8 · Hipótese H8 · Atributos: amplitude de hardware, desempenho, simplicidade

## Contexto
O v2 assume robod num computador tipo Raspberry Pi + gRPC. Escolas usam Chromebook; kits como
micro:bit/ESP32/LEGO não rodam Linux. Evidência (`09-educacao-e-nao-ros.md`, `06-…`, `02-viam.md`):
- Open Roberta: ~35 robôs, mas cada um com conexão ad hoc (WebSocket para daemon local no Thymio,
  Web Bluetooth no SPIKE/Pybricks, WebUSB no micro:bit, avrdude no Arduino); sem protocolo comum de
  execução.
- gRPC não roda direto no navegador (precisa de gRPC-Web/Connect) nem em MCU.
- Viam: gRPC + WebRTC; funciona offline com config em cache.
- dora: zero-copy só compensa acima de ~4 KB [a confirmar]; copper: replay determinístico útil
  para testes.

## Alternativas
| Alternativa | Prós | Contras |
|---|---|---|
| Só gRPC (v2) | Tipado, streams, ecossistema | Navegador precisa de proxy; MCU não |
| Zenoh como contrato | Leve, chega a MCU (zenoh-pico) | Sem RPC tipado nativo; menos familiar |
| ROS 2 como contrato | Reuso | Exclui navegador e MCU; herda dores |
| IDL protobuf + bindings | Uma semântica, vários transportes | Manter dois bindings conformes |

## Decisão
1. O contrato é **semântico, definido em protobuf** (mensagens + serviços).
2. Dois **bindings normativos**: **gRPC** (HTTP/2) e **Connect/JSON sobre HTTP e WebSocket**
   (navegador, Chromebook, depuração). A suite de conformidade testa os dois.
3. Três topologias suportadas:
   - **T1 embarcada**: runtime no robô (Linux, ROS 2 opcional) — robôs de aplicação.
   - **T2 host + adaptador remoto**: runtime no computador/tablet, adaptador fala serial/BLE/Wi-Fi
     com o kit — perfil educacional.
   - **T3 navegador**: runtime em WASM/JS no navegador com Web Serial/BLE/USB — Chromebook sem
     instalação. (SHOULD, depois da v1.)
4. Zenoh/zenoh-pico e micro-ROS são **opções de adaptador**, não do contrato do app.
5. Kits que só executam programa compilado (Arduino sem firmware residente) usam um **firmware
   de referência** que expõe o contrato do adaptador; "modo download" fica fora da v1.
6. Pareamento e reconexão fazem parte do contrato do adaptador.

## Lições
Open Roberta: cada robô com seu canal → custo de manutenção alto e dor do professor. O contrato
comum precisa descer até o adaptador, não só até o gerador de código.

## Trade-offs
Dois bindings para manter; guardião em T2/T3 roda longe do robô → latência de rádio e queda de
link precisam de watchdog também no firmware (heartbeat runtime→kit).

## O que validar depois
Latência do drive() até o atuador em T1 (< 5 ms de sobrecarga) e em T2 sobre BLE (medir, sem meta
ainda); mesmo app em T1 e T2.
