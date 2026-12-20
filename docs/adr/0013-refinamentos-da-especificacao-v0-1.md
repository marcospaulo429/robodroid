# ADR-0013 — Refinamentos da especificação v0.1: lease stale, cadência do heartbeat, forma da API e tipagem no check

- Status: aceito (a revisar)
- Data: 2026-12-19
- Perguntas: RQ2, RQ3 · Refina: [ADR-0004](0004-seguranca-em-camadas-e-leases.md), [ADR-0008](0008-abstracao-de-movimento-em-camadas.md), [ADR-0002](0002-modelo-de-capacidades.md)

## Contexto
Ao escrever o contrato v0.1 (`spec/`), quatro pontos que os ADRs deixavam abertos ou imprecisos
precisaram de decisão. A verificação das fontes está em `docs/pesquisa/11-verificacoes-seguranca.md`.

1. **Lease stale.** No Spot, um lease stale volta a valer quando é usado por um comando
   (`lease.proto:268-270`). Isso permite que um app que "sumiu" volte a mover o robô sem passar
   por um passo explícito.
2. **Cadência do heartbeat.** O ADR-0004 fixava "retain 0,5 s". O Spot não fixa o timeout no proto
   (o serviço Keepalive fica [a confirmar]). O cliente faz check-in a cada 2 s (`lease.py:886`), e o
   e-stop a cada timeout/3 (`estop.py:469`). O "2 s padrão" do Viam citado no ADR-0004 não aparece em
   `robot.proto:367-370` e fica [a confirmar].
3. **Forma da API.** O `buf lint STANDARD` exige um par Request/Response exclusivo por RPC e o valor
   zero de enum `*_UNSPECIFIED`. As manobras tinham um RPC por tipo.
4. **Tipagem no check.** O verificador de bancada deu um falso "compatível" (caso M09: patrol ×
   turtlebot3). `">=0.3"` era lido como a versão 0.3, e 0.22 virava a versão 0.22 > 0.3.

## Alternativas consideradas
| Ponto | Alternativa | Por que não / por que sim |
|---|---|---|
| 1 | Reativar ao usar (Spot) | Menos atrito, mas é reentrada automática, que o SOTER aponta como perigosa |
| 1 | **Rejeitar com `STALE`; reentrada só com `RetainLease` explícito** | Escolhida: um passo deliberado a mais, e o app sabe que perdeu o controle |
| 2 | Valor fixo no padrão (0,5 s) | Não serve a robôs lentos de sala de aula nem a links ruins |
| 2 | **`lease_timeout_s` no manifesto, faixa (0, 2]; retain a cada timeout/3** | Escolhida: segue a regra do e-stop do Spot, e o robô declara o próprio tempo |
| 3 | Um RPC por manobra | Explode a API a cada nova manobra |
| 3 | **`StartManeuver` com `oneof` + `Watch*`/`Cancel*`** | Escolhida: um padrão para toda ação longa, e manobra nova é aditiva |
| 4 | Inferir o tipo pelo texto do valor | Ambíguo: "0.3" casa com versão e com número |
| 4 | **O tipo vem da ficha do parâmetro; só `version` é versão** | Escolhida, e `2` vale `2.0` |

## Decisão
- `safety.lease_timeout_s` (obrigatório, em (0, 2] s) no manifesto; o cliente SHOULD enviar Retain a
  cada `lease_timeout_s / 3`; o robô MUST marcar o lease stale e fazer parada Cat. 2 ao estourar o prazo.
- Comando com lease stale MUST ser rejeitado com `STALE`; só `RetainLease` explícito reativa.
- Toda ação longa segue `Start*` (unário) + `Watch*` (stream) + `Cancel*`; manobras num só
  `StartManeuver` com `oneof`.
- No `robo check`, o tipo do valor vem do parâmetro (`spec/check.md`).
- Perfil desconhecido no app gera achado obrigatório (INCOMPATIBLE), nunca é ignorado.

## Trade-offs
- Rejeitar stale cria um passo a mais para o app depois de uma perda de rede. Aceitamos esse custo
  em troca de não haver reentrada silenciosa.
- Timeout definido por robô torna os testes S1/S3 relativos ao manifesto. A suíte precisa ler o
  manifesto antes de medir.
- `oneof` é aditivo no protobuf, mas clientes antigos não reconhecem manobra nova. O robô MUST
  responder `UNSUPPORTED` em vez de ignorar.

## Lições de arquiteturas passadas que pesaram
- Spot: lease + e-stop por heartbeat funcionam em campo, mas a reativação de stale foi a única peça
  em que preferimos o lado conservador.
- O falso "compatível" de M09 é exatamente o tipo de erro que o ADR-0002 quer evitar (instalar e
  falhar no robô). Ele só apareceu porque havia casos rotulados à mão, o que reforça o ADR-0006.

## Referências
- `docs/pesquisa/11-verificacoes-seguranca.md`
- `spec/capabilities/core.safety.md`, `spec/proto/robodroid/v1/safety.proto`, `spec/check.md`
- `spec/conformance/check-cases.yaml` (M09)
