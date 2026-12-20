# Fase 4 — Especificação v0.1

Data: 2026-12-19 · Entrada: [fase3-arquitetura.md](fase3-arquitetura.md) e ADRs 0001–0012 · Saída: [`spec/`](../spec/README.md)

A v0.1 é um **rascunho de padrão**, não uma implementação. Ela transforma as decisões da Fase 3
em artefatos que podem ser lidos, validados por máquina e contestados. Nenhum robô ou simulador
foi usado, como combinado.

## 1. O que foi produzido

| Artefato | Onde | Decisão de origem |
|---|---|---|
| Contrato protobuf `robodroid.v1` (7 arquivos, 27 RPCs) | `spec/proto/robodroid/v1/` | ADR-0003, 0008, 0009 |
| Regras do buf: lint STANDARD, breaking FILE | `spec/proto/buf.yaml` | ADR-0003 |
| Esquema do manifesto do robô | `spec/schema/robot.schema.json` | ADR-0011, 0004, 0012 |
| Esquema do manifesto do app | `spec/schema/app.schema.json` | ADR-0002, 0010 |
| Fichas normativas de 5 capacidades `core.*` com testes | `spec/capabilities/` | ADR-0002, 0004, 0006, 0008 |
| Perfis `edu-basic@1` e `amr-nav@1` | `spec/profiles/` | ADR-0002 |
| Algoritmo normativo do `robo check` | `spec/check.md` | ADR-0002 |
| 4 robôs e 5 apps de exemplo | `spec/examples/` | — |
| 33 casos de check rotulados à mão | `spec/conformance/check-cases.yaml` | ADR-0006, 0012 (M1) |
| Verificador de bancada (só Python + PyYAML) | `spec/tools/robo_check.py` | ADR-0006 |

Os 4 robôs de exemplo cobrem as variações de corpo que a Fase 3 apontou como difíceis:

- **turtlebot3-burger:** diferencial, lento, com lidar 360°.
- **ackermann-racer:** não gira no lugar, rápido, com limite de segurança abaixo do hardware.
- **mecanum-amr:** holonômico, com `x.vendor`/`ext.*`.
- **classroom-bot:** só sonar estreito, ligado por serial.

## 2. Checagens feitas (e as que não foram)

| Checagem | Resultado | Como |
|---|---|---|
| Sintaxe dos 7 protos | **ok** | `protoc` 3.21 com stubs de `Timestamp`/`Duration` |
| `buf lint` / `buf breaking` | **não executado** | buf não instalado (não instalei nada). A forma da API já foi ajustada às regras STANDARD à mão, então falta confirmar com a ferramenta |
| Validação dos esquemas JSON | **parcial** | `jsonschema` não instalado. O verificador faz uma checagem estrutural própria |
| Casos do check | **33/33, FP = 0** | `cd spec && python3 -I tools/robo_check.py --cases` |

Matriz app × robô (casos M01–M20):

| app \ robô | turtlebot3 | ackermann | mecanum | classroom |
|---|---|---|---|---|
| square (edu-basic) | ✔ | ✔ | ✔ | ✔ |
| wall-follow (fov ≥ 180) | ✔ | ✔ | ✔ | ✘ sonar 30° |
| patrol (amr-nav, vx ≥ 0,3) | ✘ vx 0,22 | ✘ sem navegação | ✔ | ✘ |
| llm-guide (amr-nav + fala opcional) | ◐ sem fala | ✘ | ✔ | ✘ |
| strafe-teleop (holonômico) | ✘ | ✘ | ✔ | ✘ |

✔ compatível · ◐ compatível degradado · ✘ incompatível. Os 13 casos E01–E13 cobrem as
fronteiras:

- versão sem teto;
- parâmetro não declarado;
- limite de segurança abaixo do hardware;
- `count` de instâncias;
- perfil desconhecido;
- `x.vendor`;
- `internet: required`.

### Achado: falso "compatível" (M09)

Na primeira rodada, *patrol × turtlebot3* saiu **compatível**, quando o certo é incompatível. A
causa era o verificador ler `">=0.3"` como a versão 0.3: assim, 0.22 virava a versão (0, 22) e
passava. Esse é o pior tipo de erro para o padrão, porque o app seria instalado e falharia no
robô.

A correção virou regra normativa em `check.md` (o tipo do valor vem do parâmetro; só `version` é
versão) e entrou no [ADR-0013](adr/0013-refinamentos-da-especificacao-v0-1.md). Fica a lição: os
casos rotulados à mão pegaram um erro que a leitura da spec não pegou.

Ressalva: os casos foram rotulados pela mesma pessoa (eu) que escreveu a spec e o verificador.
33/33 mostra que os três estão **coerentes entre si**, não que a spec está certa. A métrica M1
(ADR-0012) pede rótulos de terceiros. Isso fica para a Fase 6.

## 3. Decisões tomadas durante a escrita

Registradas no [ADR-0013](adr/0013-refinamentos-da-especificacao-v0-1.md):

1. **Lease stale é rejeitado** (`ERROR_CODE_LEASE_STALE`), e a reentrada exige `RetainLease`
   explícito. É uma divergência deliberada do Spot, que reativa o lease ao usá-lo.
2. **`lease_timeout_s` vem do manifesto**, na faixa (0, 2] s, e o retain é feito a cada timeout/3
   (no lugar dos 0,5 s fixos do ADR-0004).
3. **Ação longa = `Start*` + `Watch*` + `Cancel*`**, e as manobras ficam num único `StartManeuver`
   com `oneof`. Uma variante desconhecida recebe `UNSUPPORTED`.
4. **O tipo do valor vem do parâmetro** no check.
5. **Perfil desconhecido** no app gera achado obrigatório, e o check dá INCOMPATIBLE.
6. Separação entre `LEASE_STALE` (expirou) e `LEASE_OUTDATED` (epoch/sequência velhos).
7. Valores efetivos limitados por `safety.limits`: `max_speed_mps` limita velocidades lineares e
   navegação, e `max_angular_radps` limita `max_wz`. Um app nunca "vê" mais velocidade do que a
   segurança permite.

## 4. Lacunas da v0.1 (fora de escopo, de propósito)

- **Sem fichas** para braço/manipulação, câmera, áudio, gerenciamento de apps (instalar, atualizar
  e remover) e o mapeamento MCP do ADR-0010. A fala aparece só como `ext.audio.speech`, opcional,
  num exemplo.
- **Sem suíte de conformidade executável**: os testes S1–S9 e B1–B7 estão descritos, mas não
  automatizados (Fase 6).
- **Metas numéricas** dos testes (por exemplo "≤ lease_timeout + 100 ms") marcadas como
  "[meta a calibrar]".
- **Binding ROS 2** (ADR-0005) descrito só em texto. Falta o mapa tópico ↔ RPC.
- **Autenticação**: o canal com credencial de sessão do ADR-0004 não está especificado
  (mTLS? token?).

## 5. Continua [a confirmar]

- Timeout do serviço Keepalive do Spot (não está no proto). Veja `pesquisa/11`.
- O "2 s padrão" do `heartbeat_window` do Viam (não está em `robot.proto:367-370`).
- Se o buf STANDARD aceita todos os nomes atuais (depende de rodar o buf).

## 6. Próximo passo

A Fase 5 (validação de demanda) vem **antes** de expandir a spec. Se nenhum dos 3 grupos mostrar
a dor, o escopo é revisto (ADR-0012). Veja [fase5-validacao-demanda/](fase5-validacao-demanda/README.md).
