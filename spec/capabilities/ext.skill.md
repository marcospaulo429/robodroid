# ext.skill 1.0

Skills (VLA ou programadas) como apps iniciados pelo runtime. Contrato: `ext/v1/skill.proto` e a
seção `skill` do `app.yaml`. Decisão: ADR-0017.

## Semântica
- `StartSkill` empresta o lease de quem chama (sub-lease). Enquanto durar, comandos do dono recebem
  `LEASE_LENT`; o dono pode cancelar.
- A skill só é listada se o `robo check` a considera compatível com o robô.
- Se a skill termina, cai, trava (`stall_s`), estoura o tempo ou o dono some: processo encerrado,
  base parada, postura mantida, lease devolvido.
- `at_target`: tolerância para começar. Fora dela → `FAILED_PRECONDITION`, e a skill não anda até lá
  sozinha.
- `termination: app` (o app reporta) ou `x.sim.oracle` (o juiz do simulador decide). O segundo só
  existe em simulador, é visível em `SkillInfo.uses_oracle` e nunca é exposto ao app da skill.

## Testes
K1 sucesso devolve o lease; K2 queda e K3 travamento devolvem o robô; K4 dono bloqueado durante o
empréstimo e capaz de cancelar; K5 dono morto derruba a skill; K6 fora da tolerância → recusa.
