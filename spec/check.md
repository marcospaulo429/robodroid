# Verificação de compatibilidade (`robo check`) — normativo, v0.1

Mesma lógica no `robo check` offline e em `RuntimeService.CheckCompatibility`.
MUST: dois verificadores conformes dão o mesmo veredito para as mesmas entradas
(testado com `conformance/check-cases.yaml`).

**Princípio:** na dúvida, `INCOMPATIBLE`. Um falso "compatível" é o erro grave (métrica M4,
ADR-0012): parâmetro não declarado nunca é tratado como satisfeito.

## Entradas
- `app.yaml` (valida em `schema/app.schema.json`)
- `robot.yaml` (valida em `schema/robot.schema.json`), ou `GetRobotInfo` do robô
- registro de perfis (`profiles/*.yaml`)

## Gramática das restrições
```
constraint  := comparison (WS comparison)*  |  "in" "[" item ("," item)* "]"
comparison  := op value
op          := "==" | "!=" | ">=" | "<=" | ">" | "<"
value       := number | "true" | "false" | version | word
version     := DIGITS "." DIGITS
```
**O tipo do valor vem do parâmetro, não do texto** (MUST): só o parâmetro `version` é
comparado como versão (major, minor; `2` vale `2.0`); os demais, como número, booleano ou palavra, conforme
a ficha da capacidade. Sem essa regra, `max_vx_mps: ">=0.3"` compararia 0.22 como versão
(0.22 > 0.3) e daria falso "compatível" (achado do caso M09, 2026-12-19).

Várias comparações = todas precisam valer (E lógico). Valor numérico ou booleano direto no
YAML (`holonomic: true`) equivale a `== valor`. Uma string só com versão, como
`core.motion.base: "1.2"`, equivale a `">=1.2 <2"`.

## Algoritmo
1. **Validar** os dois manifestos no esquema. Se falhar → `INVALID_MANIFEST` com o caminho do
   campo.
2. **Contrato:** a versão de contrato do robô precisa satisfazer `app.contract`.
3. **Expandir o perfil:** o perfil vira uma lista de `requires`. Se o app também declara
   `requires` para a mesma capacidade, **valem as duas restrições** (interseção). O app não
   pode afrouxar o perfil. Perfil desconhecido pelo verificador → achado obrigatório
   (`capability: "profile:<id>@<n>"`), nunca ignorado.
4. **Valor efetivo:** antes de comparar, o parâmetro do robô é limitado pelos limites de
   segurança. Ex.: `max_vx_mps` efetivo = mín(`capabilities.core.motion.base.max_vx_mps`,
   `safety.limits.max_speed_mps`). Na v1: `max_speed_mps` limita `max_vx_mps`,
   `max_reverse_vx_mps`, `max_vy_mps` (de `core.motion.base`) e `max_speed_mps` (de
   `core.navigation`); `max_angular_radps` limita `max_wz_radps`.
5. **Para cada capacidade em `requires`:**
   1. procurar pelo **nome exato** no robô. Se não houver → achado "ausente";
   2. **versão:** se a restrição não tem limite superior, acrescentar `<(major+1)` do menor
      limite inferior (major diferente = semântica diferente, ADR-0003);
   3. **parâmetros:** todo parâmetro restrito precisa estar declarado no robô e satisfazer
      a restrição. Se não estiver declarado → achado "não declarado" (não satisfaz);
   4. **features:** todas as listadas precisam estar presentes;
   5. **instâncias:** se o robô tem várias instâncias (lista), a capacidade é satisfeita se
      pelo menos `count` instâncias (padrão 1) satisfazem **todas** as restrições sozinhas.
      Não vale combinar parâmetros de instâncias diferentes.
6. **`optional`:** mesma avaliação; falha gera achado com `optional: true`.
7. **Dependências declaradas pelo robô:** `core.navigation` sem `core.localization` e
   `core.motion.base` torna o **manifesto do robô** inválido (`INVALID_MANIFEST`).
8. **Leases:** cada recurso de `app.leases` precisa existir no robô (`base` ⇐
   `core.motion.base`; `arm` ⇐ `core.manipulation.arm`; `robot` sempre existe).
9. **Veredito:**
   - algum achado obrigatório → `INCOMPATIBLE`;
   - só achados opcionais → `COMPATIBLE_DEGRADED`;
   - nenhum → `COMPATIBLE`.
10. **Avisos (não mudam o veredito):** `network.internet: required` (robôs são offline-first),
    capacidade `x.<vendor>.*` exigida (prende o app a um fabricante).

## Saída
Lista de achados (`CheckFinding`): capacidade, parâmetro, restrição exigida, valor do robô
(ou "ausente" / "não declarado"), se é opcional e uma mensagem legível. A ordem é a ordem
das capacidades no `app.yaml`.
