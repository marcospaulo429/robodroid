# Fase 5 — Roteiro de entrevistas

Objetivo: descobrir se **portar um app entre robôs diferentes** e **saber antes de instalar se
ele vai funcionar** é uma dor real, frequente e cara para cada grupo, e se o formato proposto
(`app.yaml` + `robo check`) é entendido sem explicação. **A conversa não vende o robodroid.**

Formato: 30–40 min, remoto ou presencial, gravado com consentimento (ou com anotação).
O protótipo de papel ([04-prototipo-de-papel.md](04-prototipo-de-papel.md)) só aparece na
parte 3, **depois** das perguntas sobre o passado. Assim a solução não contamina o relato da dor.

Regras (adaptadas de *The Mom Test*, R. Fitzpatrick):
- Pergunte sobre **o que aconteceu**, não sobre o que a pessoa faria ("da última vez que…").
- Não descreva a ideia antes da parte 3. Não pergunte "você usaria?".
- Peça números: horas, semanas, dinheiro, quantos robôs, quantas vezes por ano.
- Elogio não é dado. Compromisso é dado: tempo, um contato, um robô emprestado, um piloto.
- Anote frases literais entre aspas.

## Parte 0 — Abertura (2 min, igual para todos)
"Estou pesquisando como as pessoas lidam com software para robôs de modelos diferentes. Não
tenho nada para vender. Posso gravar? Vou usar só trechos anônimos."

## Parte 1 — Contexto (5 min)
- Qual é o seu papel? Com quais robôs (marca, modelo, quantos) você trabalha hoje?
- Quem escreve o software que roda neles? Em que linguagem e sobre qual base (ROS, SDK do
  fabricante, Blockly etc.)?

## Parte 2 — A dor, no passado (15 min)

### G1 — Professores e makers
1. Conte a última vez que você **trocou de kit ou de modelo** de robô. O que aconteceu com as
   atividades e o código que já existiam?
2. Quanto tempo levou para adaptar o material? Quem fez esse trabalho?
3. Já teve turma com **robôs de marcas diferentes** ao mesmo tempo? Como fez a mesma atividade
   rodar em todos?
4. Já perdeu um kit porque o fabricante parou de dar suporte (app, nuvem, firmware)?
   O que fez?
5. Quando um aluno roda um programa e o robô "não faz nada", como vocês descobrem o motivo?
   Quanto tempo de aula isso consome?
6. O que você já tentou para resolver isso? (Sinal forte: a pessoa já gastou dinheiro ou
   tempo tentando.)

### G2 — Integradores de AMR/AGV
1. Na última instalação, quantos **fabricantes diferentes** de robô havia no cliente? Por quê?
2. Conte a última vez que você precisou fazer **a mesma função** (patrulha, entrega, inspeção)
   em dois robôs de fabricantes diferentes. Quanto do código foi reaproveitado?
3. **(Pergunta-chave da fase.)** Vocês escrevem lógica que roda **dentro** do robô, ou só
   mandam missões pela API da frota? Vocês usam VDA 5050, MassRobotics ou alguma camada própria? O que ela resolve e o que
   **não** resolve? (Atenção: esses padrões tratam da orquestração da frota. Nossa hipótese é
   o app rodando dentro do robô. Descubra se essa diferença importa para a pessoa.)
4. Já aconteceu de **descobrir só em campo** que um robô não atendia um requisito (velocidade,
   sensor, alcance)? Quanto custou?
5. Como vocês garantem hoje que um software de terceiro não deixa o robô inseguro?
6. Se um cliente pede para trocar de fabricante, quanto custa refazer o software?

### G3 — Fabricantes
1. Quantos desenvolvedores externos escrevem software para os seus robôs? O que eles mais
   pedem ao suporte?
2. Vocês já publicaram SDK, driver ROS ou API aberta? Por quê? O que isso custou e o que
   trouxe?
3. Já aderiram a algum padrão de interface (VDA 5050, ROS 2, outro)? O que fez decidir?
   Quem pediu?
4. O que faria vocês **não** aderirem a um padrão aberto de apps? (Ouça sobre lock-in,
   certificação, responsabilidade civil e diferenciação.)
5. Quem responde se um app de terceiro machucar alguém ou quebrar o robô?
6. Descrever as capacidades do robô num arquivo aberto (velocidades, sensores, limites de
   segurança) é algo que vocês publicariam? Que parte não publicariam?

## Parte 3 — Protótipo de papel (10 min)
Mostre os cartões de [04-prototipo-de-papel.md](04-prototipo-de-papel.md) **um por vez**:
- Cartão A (`app.yaml`): "O que você entende que este arquivo pede?" Não explique. Anote o
  que a pessoa errou.
- Cartão B (resultado do check, incompatível): "O que você faria agora?"
- Cartão C (compatível, mas com outro jeito de executar): "Isso te ajuda ou te engana?"
- Cartão D (manifesto do robô): G3: "Vocês publicariam isso? O que tirariam?" G1/G2: "Você
  confia nesses números?"
- Cartão E (segurança fora do app): "Isso muda alguma coisa para você?"

## Parte 4 — Fechamento e compromisso (3 min)
- "De tudo o que falamos, o que mais te custa hoje?" (sem sugerir resposta)
- Pedido de compromisso, conforme o grupo:
  - G1: aceitaria testar uma atividade em 2 robôs numa turma?
  - G2: compartilharia um caso real (anonimizado) de requisito descoberto em campo?
  - G3: revisaria o manifesto do seu robô? Emprestaria um robô para o teste de conformidade?
- "Quem mais eu deveria ouvir?" (pedir 2 nomes)

## Ficha de registro (uma por entrevista)
```
id: E-G?-NN            data:            duração:
grupo: G1 | G2 | G3    papel:           robôs (marca × qtd):
dor relatada (literal):
frequência (vezes/ano):        custo (horas ou R$):
já tentou resolver? como?:
entendeu o cartão A sem ajuda? (sim / parcial / não) — erro:
reação ao cartão C (ajuda / engana / indiferente):
objeções (literal):
compromisso oferecido: nenhum | contato | piloto | robô | revisão
pontuação de dor (0–3, ver 03-plano-e-criterios.md):
```
