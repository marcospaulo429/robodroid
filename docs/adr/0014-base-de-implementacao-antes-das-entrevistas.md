# ADR-0014 — Base de implementação (robod) antes das entrevistas

- Status: aceito
- Data: 2026-12-23
- Perguntas de pesquisa: validação prática do contrato (fase 6)
- Atributos de qualidade afetados: segurança, portabilidade, testabilidade

## Contexto
O plano condicionava o protótipo (fase 6) ao resultado das entrevistas (fase 5). O Marcos pediu
a base pronta agora, para ligar um robô real e escrever o app.

## Alternativas consideradas
| Alternativa | Quem já fez assim | Prós | Contras |
|---|---|---|---|
| Esperar as entrevistas | plano original | não investe sem demanda | não testa o contrato em hardware |
| Só um nó ROS 2 com tópicos | rosbridge | rápido | não exercita lease, e-stop nem manifesto |
| Base mínima do contrato v0.1 (**escolhida**) | — | valida a spec em robô real | código antes de validar demanda |

## Decisão
Implementar em Python (`runtime/`, `sdk/python/`) só `core.safety`, `core.motion.base` e
`core.sensing.range`, com adaptador ROS 2 e adaptador simulado. O runtime não anuncia
capacidade que não executa. As entrevistas continuam valendo para decidir o futuro do projeto;
o registro dessa decisão passa a ser o ADR-0015.

## Por quê
Um robô real expõe erros da especificação que leitura e casos de bancada não expõem. Python e
ROS 2 minimizam o código até o primeiro movimento.

## Trade-offs aceitos
- Python não dá garantia de tempo real; o watchdog do driver da base continua obrigatório.
- Sem autenticação de app; o padrão é escutar só em 127.0.0.1.

## Consequências e o que validar depois
Lacunas da spec v0.1 achadas na implementação, a resolver numa v0.2:
1. **Reativação silenciosa de lease.** O servidor não distingue o `RetainLease` de um laço
   automático de um retorno consciente do app. O SDK evita isso medindo o tempo desde o último
   envio, mas a regra deveria estar no contrato.
2. **Identidade do app** não é definida (usamos o metadado `x-app-id`, sem autenticação).
3. **Parada por obstáculo** não faz parte de `core.safety`.
4. **Sinais de processo:** o adaptador precisa conseguir publicar a parada final ao encerrar
   (bug real achado com ROS 2; há teste de regressão).

A validar no robô real: tempos de parada, latência do laço de 50 Hz e tolerâncias das manobras.

## Referências
- `spec/capabilities/core.safety.md`, `runtime/README.md`
