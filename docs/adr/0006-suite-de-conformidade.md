# ADR-0006 — Suite de conformidade obrigatória (o "CTS" do padrão)

- Status: aceito (a revisar)
- Data: 2026-12-19
- Perguntas: RQ4, RQ7 · Hipótese H5 · Atributos: implementações independentes, portabilidade, segurança

## Contexto
O v2 não tem conformidade. Evidência: Android escala com CDD + CTS/VTS; OpenXR e Vulkan têm CTS
e programa de adotantes; VDA 5050 tem só schemas e sofre com implementações divergentes; Player
e osrf/capabilities não tinham testes de conformidade nem governança (`01`, `04`, `07`).

## Alternativas
| Alternativa | Quem | Contras |
|---|---|---|
| Só esquemas JSON | VDA 5050 | Valida forma, não comportamento; divergência entre fornecedores |
| Testes de comportamento + esquemas + selo | Android, OpenXR, Matter | Custo de manter a suite |

## Decisão
O padrão inclui `robodroid-conformance`, com três níveis:
1. **Estático**: `robot.yaml`/`app.yaml` validam no esquema; capacidades e parâmetros conferem
   com as fichas do registro.
2. **Comportamental por capacidade**: cada ficha traz testes (unidades, referencial, resposta
   "executado/limitado", erros tipados), rodáveis contra simulador ou robô real.
3. **Segurança (obrigatório e separado)**: injeção de falhas — heartbeat perdido, app morto,
   sensor velho, comando acima do limite, movimento impossível, dois donos, e-stop, queda do
   adaptador, app tentando falar direto com o middleware.
Um robô/implementação só usa a marca "Robodroid compatible" com relatório público da suite.

## Lições
VDA 5050: schema sem suite não impede divergência. Android: CTS é o que deixa o Play Store confiar
no manifesto.

## Trade-offs
Manter a suite custa; é o preço de um padrão confiável.

## O que validar depois
A suite reprova um adaptador propositalmente defeituoso (mutação) e aprova os 5 robôs da PoC.
