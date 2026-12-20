# ADR-0010 — LLMs e políticas aprendidas são apps comuns; capacidades expostas como ferramentas

- Status: aceito (a revisar)
- Data: 2026-12-19
- Perguntas: RQ1, RQ2 · Atributos: segurança, evolução

## Contexto
OM1 põe linguagem natural como barramento (laço lento, impreciso). ChatGPT for Robotics, Code as
Policies e ROSA usam bibliotecas de funções de alto nível; servidores MCP para robôs surgiram em
2025–26. VLAs (LeRobot, Open X-Embodiment) têm espaço de ação dependente do corpo (`06-…`).

## Decisão
- Um agente LLM é **um app**: o runtime pode expor as capacidades declaradas como **ferramentas
  MCP** geradas do registro e filtradas pelo manifesto do robô e pelas permissões do app.
- Limites e segurança ficam no guardião, nunca no prompt.
- Política aprendida (VLA) é app que declara `requires` de um **espaço de ação** específico
  (ex.: `ext.action.joint_position` com dimensão); o padrão não promete portabilidade de VLA.

## Lições
OM1: linguagem como barramento de controle é lenta e ambígua. LLM em cima de API tipada funciona
melhor (ChatGPT for Robotics, CaP) [citações a confirmar].

## Trade-offs
Ponte MCP é mais um binding a manter (fica como extensão `ext.mcp`).
