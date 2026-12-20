# ADR-0011 — Manifesto do robô declarativo, com esquema, referenciais e reuso de URDF/SDF

- Status: aceito (a revisar)
- Data: 2026-12-19
- Perguntas: RQ5 · Hipóteses H3, H4 · Atributos: portar fácil, portabilidade

## Contexto
`robot.yaml` do v2 mistura o que o robô tem, onde está (tópicos) e limites. Evidência: VDA 5050
tem *factsheet* separado do protocolo; Viam usa JSON com model triplet, `depends_on` e `frame`;
Player `.cfg` com `provides`; YARP descobre por tentativa (`view()`); Zephyr valida devicetree
com bindings; URDF/SDF já descrevem geometria (`01`, `02`, `05`, `07`).

## Decisão
`robot.yaml` (com `schema` obrigatório) tem seções separadas:
1. **identidade** (fabricante, modelo, versão do firmware);
2. **capacidades** com versão e parâmetros (ADR-0002), incluindo o envelope de movimento
   (ADR-0008);
3. **segurança**: limites, prazos de validade de sensores, e-stop de hardware existente e tipo,
   categoria de parada padrão (ADR-0004);
4. **binding**: adaptador e mapeamento (tópicos ROS, portas serial/BLE) — a única parte que o
   app nunca vê;
5. **geometria**: referência a URDF/SDF quando existir (não reinventar).
Referenciais seguem REP-103/105 (`base_link`, `odom`, `map`; x à frente, z para cima; SI).
`core.localization` é capacidade explícita, exigida por `go_to` em `map`.
Validado por JSON Schema publicado; erros apontam o campo (RF-02).

## Lições
Descoberta por tentativa (YARP) adia o erro para o runtime; factsheet separado (VDA 5050) permite
checagem prévia.

## O que validar depois
Preencher o manifesto dos 5 robôs da PoC; mudanças no esquema = 0 depois do 3º robô.
