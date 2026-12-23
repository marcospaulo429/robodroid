# ext.places 1.0

Lugares nomeados do mapa (docas, mesas). Contrato: `ext/v1/places.proto`.

## Semântica
`ListPlaces` devolve nome e pose em `map`. É só um dicionário: quem anda até lá é `core.navigation`.
Um lugar listado SHOULD ser alcançável; se não for, a navegação responde `GOAL_UNREACHABLE`.

## Testes
P1 todo lugar listado é aceito como alvo de `StartGoTo`.
