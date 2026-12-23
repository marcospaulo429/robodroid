# ext.state.joints 1.0

Posição das juntas por grupo. Contrato: `ext/v1/joints.proto`. Decisão: ADR-0016.

## Semântica
- `position_rad` é o medido; `commanded_rad` é o último alvo enviado. São coisas diferentes: com
  carga, o braço fica abaixo do alvo. Uma transição de postura MUST partir do comandado, senão
  começa com um salto.
- A ordem das juntas é a de `GetActionSpec`.

## Testes
J1 depois de um bloco, `commanded_rad` = último passo enviado.
