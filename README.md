# robodroid

Proposta de um padrão aberto para que o mesmo app rode em robôs de corpos diferentes.

**Estado:** especificação v0.1 e primeira implementação. Testada com robô simulado e ROS 2
Humble; **ainda não testada em robô real**.

## Começar

- [Ligar um robô novo](docs/tutoriais/novo-robo.md)
- [Criar um app](docs/tutoriais/novo-app.md)

## Onde está cada coisa

| Pasta | Conteúdo |
|---|---|
| `runtime/` | `robod`, o programa que roda no robô ([detalhes e limites](runtime/README.md)) |
| `sdk/python/` | biblioteca para os apps |
| `apps/` | apps de exemplo e skills (VLA e programadas) |
| `bridge/` | ponte que roda dentro de um simulador, e um simulador de mentira |
| `robots/` | manifestos de robôs |
| `spec/` | a especificação: contratos, esquemas, perfis |
| `docs/` | pesquisa e decisões de arquitetura |
