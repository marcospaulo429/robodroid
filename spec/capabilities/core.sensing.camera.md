# core.sensing.camera 1.0

Imagem de câmera sob demanda. Contrato: `sensing_camera.proto`. Decisão: ADR-0016.

## Parâmetros (um bloco por câmera, com `instance`)
| Nome | Tipo/unidade | Obrigatório |
|---|---|---|
| `width_px`, `height_px` | px | sim |
| `hfov_deg` | grau | sim |

## Semântica
`GetImage` devolve o quadro mais recente, RGB8, sem reamostrar. Resolução e HFOV fazem parte do
contrato porque uma política treinada com outra câmera não falha com erro: ela só erra mais.

## Testes
C1 dimensões da imagem = as declaradas; C2 nome desconhecido → `INVALID_ARGUMENT`.
