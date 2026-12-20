# 11 — Verificações em fonte primária para core.safety

Data: 2026-12-19. Escopo: itens [a confirmar] de `08-seguranca.md` que entram no contrato `core.safety`.
Convenção: **Fato** = lido na fonte; **Interpretação** = nossa; **[a confirmar]** = não verificado.
Caminhos do Spot SDK relativos a `data/repos/spot-sdk/` (clone raso/esparso, nada executado).
Abreviações: `L:` = `protos/bosdyn/api/lease.proto`, `E:` = `protos/bosdyn/api/estop.proto`,
`LS:` = `lease_service.proto`, `ES:` = `estop_service.proto`, `lease.py`/`estop.py` = `python/bosdyn-client/src/bosdyn/client/`.

## 1. Spot SDK — lease e e-stop

### 1.1 Lease: RPCs e campos
**Fato** (LS:26-38): cinco RPCs unários: `AcquireLease`, `TakeLease`, `ReturnLease`, `ListLeases`, `RetainLease`.
Nota: comentários em L:~108 e L:~163 falam em "RetainLease bidirectional streaming", mas a declaração em LS:38 é unária. Inconsistência na fonte; o cliente Python chama-o como RPC unário periódico (lease.py:603-615, 991-1024).

- `Lease` (L:23-38): `resource` (1), `epoch` (2), `sequence` (3, `repeated uint32`), `client_names` (4, `repeated string`).
- `epoch`: "As sequences são escopadas a um epoch"; exemplo do próprio proto: epoch aleatório gerado na partida do LeaseService (L:27-30).
- `sequence`: "vetor lógico de relógio" (L:32-33); o cliente compara como relógio de Lamport (lease.py:138-141, 193-200). Sub-leases acrescentam elementos ao vetor (comparam só o prefixo comum), e `client_names` lista quem enviou/recebeu o lease (L:35-36).
- `ResourceTree` (L:41-46): `resource` + `repeated ResourceTree sub_resources` (hierarquia, comando conjunto). `ListLeasesResponse.resource_tree` = L:292.
- `LeaseOwner` (L:50-53): `client_name`, `user_name`.
- `LeaseResource` (L:247-278): `resource`, `lease`, `lease_owner`, `stale_time` (4, **deprecated desde 3.3**), `is_stale` (5).

### 1.2 Acquire vs Take
**Fato** (L:268-272 e L:149-164): lease **stale** pode ser obtido por `AcquireLease` **ou** `TakeLease`; lease **não stale** só por `TakeLease`.
`AcquireLeaseResponse.Status` (L:117-136): OK, `RESOURCE_ALREADY_CLAIMED`, `INVALID_RESOURCE`, `NOT_AUTHORITATIVE_SERVICE`.
`TakeLeaseResponse.Status` (L:171-186): OK, INVALID_RESOURCE, NOT_AUTHORITATIVE_SERVICE (não há "já tomado"). L:158-163: "no futuro, políticas podem impedir TakeLease; clientes devem estar preparados".
`ReturnLeaseResponse.Status` (L:215-231): OK, INVALID_RESOURCE, `NOT_ACTIVE_LEASE`, NOT_AUTHORITATIVE_SERVICE.
**Interpretação**: Acquire = cooperativo; Take = preempção explícita (operador).

### 1.3 Retain, staleness e status de uso
**Fato**:
- `RetainLeaseRequest { header=1; lease=2 }` (L:298-305). O lease pode ser "super lease" do que se quer reter. `RetainLeaseResponse { header=1; lease_use_result=2 }` (L:309-313).
- Titular precisa estar vivo: "se passou tempo suficiente desde o último RetainLease, o LeaseService revoga o lease" (L:296-297). Alternativa a RetainLease: enviar comandos válidos com o lease (nem todo comando conta) (L:262-266).
- **Valor do timeout NÃO está no proto.** Desde 3.3 a staleness é definida pelo **serviço Keepalive** (L:272-275), não pelo LeaseService. O proto do Keepalive não está no checkout esparso. **[a confirmar]**: timeout padrão do servidor.
- **Fato (cliente)**: `LeaseKeepAlive` (lease.py:859-1024) usa `rpc_interval_seconds=2` como padrão (lease.py:886), mas é o **período de check-in do cliente**, não o timeout do servidor.
- Uma peculiaridade: "comandos e RetainLease com lease stale ainda são aceitos; usar um lease stale o torna não-stale" (L:268-270). Ou seja, stale só abre a porta para outro cliente tomar; não bloqueia o dono.
- `LeaseUseResult.Status` (L:57-79): UNKNOWN=0, OK=1, INVALID_LEASE=2, `OLDER`=3 (lease mais antigo que o atual), `REVOKED`=4 (titular não deu check-in, stale), UNMANAGED=5, `WRONG_EPOCH`=6. Campos: `owner`(2), `attempted_lease`(3), `previous_lease`(4), `latest_known_lease`(5), `latest_resources`(6) (L:80-92+).
- Lógica de comparação: epoch diferente → WRONG_EPOCH; sequência menor → OLDER (lease.py:273-286).

### 1.4 E-Stop
**Fato** (ES:25-43): RPCs `RegisterEstopEndpoint`, `DeregisterEstopEndpoint`, `EstopCheckIn`, `GetEstopConfig`, `SetEstopConfig`, `GetEstopSystemStatus`.

- `EstopEndpoint` (E:~20-40): `role`(1, ex. "OCU"), `name`(2), `unique_id`(3, atribuído pelo servidor), `timeout`(4), `cut_power_timeout`(5).
  - `timeout` (E:~29-33): atraso máximo entre challenge e resposta antes do tratamento "soft": o robô tenta chegar a estado seguro antes de cortar motores; equivale a `ESTOP_LEVEL_SETTLE_THEN_CUT` (pode sentar).
  - `cut_power_timeout` (E:~34-38): opcional; passado esse tempo, corta motores imediatamente (equivale a `ESTOP_LEVEL_CUT`). Se omitido: `timeout` + duração nominal para chegar a estado seguro, "tipicamente 3-4 segundos" (E:37-38).
- `EstopStopLevel` (E:~42-52): UNKNOWN=0, `CUT`=1 (corta já), `SETTLE_THEN_CUT`=2, `NONE`=4 (valor 3 pulado/reservado). Comentário de NONE: "endpoint acredita que o robô é seguro".
- Nível do sistema = o mais restritivo entre endpoints, ou nível imposto pelo sistema (ex.: endpoint expirou) (E: `EstopSystemStatus.stop_level`, campo 4; `stop_level_details`=5; `endpoints`=3).
- `EstopEndpointWithStatus`: `endpoint`(1), `stop_level`(2), `time_since_valid_response`(3).
- Check-in com challenge/response (E:~`EstopCheckInRequest`): `header`(1), `endpoint`(2), `challenge`(3, uint64), `response`(4, uint64), `stop_level`(5). Primeiro check-in sem challenge/response. Resposta: `challenge`(3, próximo), `status`(4): OK=1, `ENDPOINT_UNKNOWN`=2, `INCORRECT_CHALLENGE_RESPONSE`=5.
- Registro/Deregistro/Set config: `STATUS_MOTORS_ON`=4 impede desregistrar endpoint ou trocar config com motores ligados. Registro exige `target_config_id`.
- **Cliente** (estop.py:468-469): `check_in_period = estop_timeout / 3.0` por padrão; `rpc_timeout = estop_timeout`. Ou seja, 3 check-ins por janela de timeout.
- **[a confirmar]**: como a resposta ao challenge é calculada (função da `EstopKeepAlive`/servidor; não inspecionado). Valor numérico recomendado de `timeout` pelo fabricante também não está no proto.

### 1.5 O que continua [a confirmar] (Spot)
1. Timeout padrão de staleness do lease (serviço Keepalive; proto fora do checkout).
2. Algoritmo challenge→response.
3. Se `RetainLease` é de fato unário na prática (comentários dizem "bidirectional streaming").

## 2. buf (fonte: https://buf.build/docs/breaking/rules/ e https://buf.build/docs/lint/rules/, lido em 2026-12-19)

**Fato — categorias de `buf breaking`** (das mais estritas às mais frouxas):
- `FILE` (padrão): detecta mudanças que movem código gerado entre arquivos (seguro em Go, não em Python).
- `PACKAGE`: quebras de código gerado por pacote.
- `WIRE_JSON`: quebras de encoding binário **ou** JSON; a página a chama de "mínimo recomendado", porque JSON é comum entre transportes.
- `WIRE`: só encoding binário; recomendado apenas se só se decodifica binário.
A página manda escolher uma categoria e mantê-la; se em dúvida, começar por `FILE`.

**Fato — `buf lint`**: padrão = `STANDARD` quando `buf.yaml` não tem seção `lint`. Hierarquia MINIMAL ⊂ BASIC ⊂ STANDARD; `COMMENTS` e `UNARY_RPC` independentes. Adições do STANDARD: `ENUM_VALUE_PREFIX`, `ENUM_ZERO_VALUE_SUFFIX` (zero termina em `_UNSPECIFIED`), `FILE_LOWER_SNAKE_CASE`, `PACKAGE_VERSION_SUFFIX` (pacote termina em `v1`...), `PROTOVALIDATE`, `RPC_REQUEST_STANDARD_NAME`, `RPC_RESPONSE_STANDARD_NAME`, `RPC_REQUEST_RESPONSE_UNIQUE`, `SERVICE_SUFFIX` (`Service`).

**Interpretação**: `WIRE_JSON` é o mínimo; para um padrão aberto com SDKs em várias linguagens geradas, `FILE` é o mais seguro para o contrato público. **[a confirmar]**: qual categoria exatamente é "recomendada" pela buf além de "mínimo recomendado = WIRE_JSON"; a doc não elege uma única.

## 3. Viam — heartbeat de sessão

Fonte: `data/repos/viam-api/proto/viam/robot/v1/robot.proto`.
**Fato**:
- `StartSession(StartSessionRequest) returns (StartSessionResponse)` (l.70; comentário l.67-69): cria sessão que "espera ao menos um heartbeat dentro da janela retornada"; se a janela expirar, recursos com métodos "safety heart monitored" cujo último chamador foi essa sessão **são parados**.
- `SendSessionHeartbeat` (l.76; comentário l.74-75): se a sessão expirou, retorna erro `SESSION_EXPIRED`.
- `StartSessionRequest.resume = 1` (l.361-365): tenta continuar sessão após desconexão; se não existe, cria nova.
- `StartSessionResponse { string id = 1; google.protobuf.Duration heartbeat_window = 2 }` (l.367-370).
- `SendSessionHeartbeatRequest { string id = 1 }`, resposta vazia (l.372-376).
- Também existe `heartbeat_window` em `proto/viam/app/v1/robot.proto:183` (config do app, `Duration`, campo 1).
**Interpretação**: o stop é por recurso e atrelado ao "último chamador", não global; o robô decide quais métodos são monitorados.
**[a confirmar]**: o valor padrão de 2 s citado no ADR-0004 não aparece no proto; precisa ser verificado em `data/repos/viam-rdk` (código Go).

## 4. Impacto no ADR-0004 / core.safety

Recomendações (interpretação nossa, apoiada nos fatos acima):

1. **Lease**: `message Lease { string resource = 1; string epoch = 2; repeated uint32 sequence = 3; }`. Manter epoch (aleatório a cada partida do árbitro) + sequência monotônica. `WRONG_EPOCH` e `OLDER` como estados distintos: permitem ao app saber se o árbitro reiniciou. Evitar o vetor lógico de Spot na v1 (delegação a sub-leases é complexidade); se hierarquia, usar `ResourceTree` simples (`resource`, `sub_resources`).
2. **RPCs**: `AcquireLease` (só se livre ou stale), `TakeLease` (preempção, privilegiado/operador), `ReturnLease`, `ListLeases`, `RetainLease`. Nomes de request/response no padrão `RpcNameRequest/Response` (exigência do `buf lint` STANDARD).
3. **Retain = heartbeat unário**, não stream (evita a ambiguidade do Spot). `RetainLeaseResponse.lease_use_result` com enum `LeaseUseStatus`: `LEASE_USE_STATUS_UNSPECIFIED=0, OK, INVALID_LEASE, OLDER, REVOKED, UNMANAGED, WRONG_EPOCH` (zero com sufixo `_UNSPECIFIED` por lint). Incluir `latest_known_lease` para recuperação.
4. **Timing**: manter retain 0,5 s (ADR); sugerir regra de cliente "período = timeout/3" (padrão do e-stop Spot, estop.py:469) e declarar `lease_timeout` no manifesto/`GetSafetyConfig` (campo `google.protobuf.Duration`), pois o Spot não fixa o valor no proto. Valor inicial: 1,5 s (3 períodos de 0,5 s) [decisão nossa, a validar em teste].
5. **Stale não bloqueia dono**: decidir explicitamente. Spot aceita comandos com lease stale e o reativa (L:268-270). Para Robodroid recomendo o contrário (REVOKED após stale + outro cliente ter tomado; ou parar o robô no stale), pois o ADR exige parada por heartbeat perdido. Registrar como divergência consciente.
6. **E-stop**: enum `EstopLevel { UNSPECIFIED=0; NONE=1; SETTLE_THEN_CUT=2; CUT=3; }` com nível do sistema = o mais restritivo; `time_since_valid_response` por endpoint; dois timeouts por endpoint (`timeout`, `cut_power_timeout`); omissão de `cut_power_timeout` = `timeout` + tempo de assentamento declarado no manifesto do robô (Spot: 3-4 s típico).
7. **Challenge/response** no check-in (`uint64 challenge`, `uint64 response`, primeiro check-in vazio) para provar que o endpoint está vivo e não repete resposta antiga; manter `ENDPOINT_UNKNOWN` e `INCORRECT_CHALLENGE_RESPONSE`. Ressalva: isso é e-stop por software; o ADR já exige e-stop de hardware como camada 1.
8. **Impedir mudança de configuração com motores ligados** (`MOTORS_ON`).
9. **Sessão Viam**: se houver heartbeat de sessão de app, `heartbeat_window` (Duration) devolvido pelo servidor (não negociado pelo cliente) e `SESSION_EXPIRED` como erro; "resume" opcional. Corrigir ADR: o "2 s padrão" é [a confirmar].
10. **buf**: usar `buf lint` STANDARD (padrão) e `buf breaking` com `FILE` (mais estrita, padrão) no contrato público; no mínimo `WIRE_JSON`. Pacote versionado (`robodroid.core.safety.v1`, exigência `PACKAGE_VERSION_SUFFIX`).
