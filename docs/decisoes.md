# Registro de decisões

Uma linha por decisão, em ordem cronológica. Detalhe em `docs/adr/`.

| Data | ADR | Decisão | Status |
|---|---|---|---|
| 2026-12-19 | — | Objetivo do projeto é um **padrão aberto** para robôs educacionais e de aplicação real (não produto, não só artigo). | aceito (Marcos) |
| 2026-12-19 | — | Fases 0–3 sem validação prática: análise de literatura, comunidade e código de repositórios. | aceito (Marcos) |
| 2026-12-19 | [0001](adr/0001-especificacao-antes-de-implementacao.md) | O entregável é a especificação; robod, SDK e suite são referências. | aceito, a revisar |
| 2026-12-19 | [0002](adr/0002-modelo-de-capacidades.md) | Capacidades com nome estável, versão major.minor, parâmetros tipados e perfis. | aceito, a revisar |
| 2026-12-19 | [0003](adr/0003-evolucao-do-contrato-e-extensoes.md) | Contrato só aditivo, sem `extra` livre; extensões x.vendor → ext → core. | aceito, a revisar |
| 2026-12-19 | [0004](adr/0004-seguranca-em-camadas-e-leases.md) | E-stop hardware → guardião único publicador → árbitro com leases (modelo Spot); app isolado; aviso de não certificação. | aceito, a revisar |
| 2026-12-19 | [0005](adr/0005-ros2-como-camada-de-baixo-opcional.md) | ROS 2 (Lyrical + Gazebo Jetty) é o adaptador de referência, não requisito. | aceito, a revisar |
| 2026-12-19 | [0006](adr/0006-suite-de-conformidade.md) | Suite de conformidade em 3 níveis (estático, comportamento, segurança) + selo. | aceito, a revisar |
| 2026-12-19 | [0007](adr/0007-governanca.md) | Apache-2.0 + CC-BY, RFC público, fundação neutra no médio prazo. | proposto |
| 2026-12-19 | [0008](adr/0008-abstracao-de-movimento-em-camadas.md) | Movimento L0 velocidade com envelope, L1 manobras com objetivo, L2 intenção. | aceito, hipótese a validar |
| 2026-12-19 | [0009](adr/0009-topologias-e-transporte.md) | Protobuf com bindings gRPC e Connect/JSON; topologias embarcada, host+adaptador, navegador. | aceito, a revisar |
| 2026-12-19 | [0010](adr/0010-ia-como-app.md) | LLM/VLA são apps; capacidades como ferramentas MCP; segurança fora do prompt. | aceito, a revisar |
| 2026-12-19 | [0011](adr/0011-manifesto-do-robo.md) | robot.yaml em seções (identidade, capacidades, segurança, binding, geometria), REP-103/105. | aceito, a revisar |
| 2026-12-19 | [0012](adr/0012-validacao-metricas-e-ciclo-de-vida.md) | Validação por métricas M1–M9 com baseline ROS 2; offline-first; plano de fim de vida; validar demanda. | aceito, a revisar |
| 2026-12-19 | [0013](adr/0013-refinamentos-da-especificacao-v0-1.md) | Spec v0.1: lease stale rejeitado (≠ Spot), retain a cada timeout/3, Start/Watch/Cancel, tipo do valor vem do parâmetro. | aceito, a revisar |
| 2026-12-23 | [0014](adr/0014-base-de-implementacao-antes-das-entrevistas.md) | Implementar a base (robod + SDK) antes das entrevistas; só o que é executado é anunciado. Decisão de demanda passa a ser o ADR-0015. | aceito |
| 2026-12-23 | [0016](adr/0016-corpo-inteiro-pelo-guardiao.md) | Ações de corpo inteiro em blocos, pelo guardião; parada = base a zero e postura mantida. | proposto |
| 2026-12-23 | [0017](adr/0017-skills-como-apps-com-sub-lease.md) | Skills (VLA ou programadas) são apps iniciados pelo runtime com lease emprestado. | proposto |
| 2026-12-23 | [0018](adr/0018-ponte-de-simulador-e-dois-relogios.md) | Uma ponte para todos os simuladores; relógio do robô e de parede; juiz só para encerrar skill. | proposto |
| 2026-12-23 | [0019](adr/0019-parada-por-obstaculo-no-guardiao.md) | Parada por obstáculo e por contato no guardião, com o corpo descrito no manifesto. | proposto |
