# Fase 5 — Protótipo de papel (cartões para a entrevista)

Cada cartão é impresso numa folha, ou mostrado numa tela, **um por vez**, na parte 3 do roteiro.
Os dados vêm dos exemplos da spec v0.1 (`spec/examples/`).

O veredito de cada cartão foi conferido com o verificador de bancada
(`spec/tools/robo_check.py`). O **texto** das mensagens, por outro lado, é o que queremos testar:
hoje o verificador só imprime o achado cru, e a forma legível abaixo é uma proposta.

---

## Cartão A — O que o app pede (`app.yaml`)

```yaml
id: org.robodroid.examples.wall_follow
name: Seguir parede
version: 1.0.0
profile: edu-basic@1          # o mínimo de um robô educacional
requires:
  core.sensing.range:
    fov_deg: ">=180"          # sensor de distância com campo de visão de 180° ou mais
leases: [base]                # vai controlar a base (as rodas)
```

Pergunta: "O que você entende que este arquivo pede ao robô?"
Esperado: um robô básico que anda e tem um sensor de distância largo.

---

## Cartão B — Resultado: incompatível

```
$ robo check wall-follow  →  Classroom Bot (Example Edu)

✘ INCOMPATÍVEL — não instale.

  core.sensing.range › fov_deg
    o app precisa de ≥ 180°; o melhor sensor deste robô tem 30° (front_sonar)

  O que fazer:
    • usar um robô com lidar ou com vários sonares (ex.: TurtleBot3 Burger: 360°)
    • ou pedir ao autor do app uma versão que aceite fov_deg ≥ 30
```

Pergunta: "O que você faria agora?" Observe se a pessoa entende que nada foi instalado e que a
culpa não é dela.

---

## Cartão C — Compatível, mas executa de outro jeito

```
$ robo check square  →  Ackermann Racer

✔ COMPATÍVEL
  ⚠ este robô não gira no lugar (Ackermann, raio mínimo 0,7 m):
    "girar 90°" vira uma manobra de 3 pontos; o quadrado terá cantos arredondados
    e vai precisar de ~1,5 m de espaço livre (estimativa)
```

Pergunta: "Isso te ajuda ou te engana?"

Hipótese em teste: o mesmo app em corpos diferentes é útil **se** a diferença for avisada.
Na v0.1, a estratégia só aparece em tempo de execução (`ManeuverStrategy`), e o check diz apenas
"compatível". Se a resposta for "engana", o check precisa ganhar esse aviso
(ver [03-plano-e-criterios.md](03-plano-e-criterios.md) §4).

> Nota: o raio de 0,7 m vem de `ackermann-racer.robot.yaml`. O espaço de ~1,5 m é uma estimativa
> para o cartão, não é calculado pela spec.

---

## Cartão D — O que o robô declara (manifesto, trecho)

```yaml
identity: { manufacturer: Example Edu, model: Classroom Bot, class: educational }
capabilities:
  core.motion.base:  { locomotion: differential, max_vx_mps: 0.3, can_rotate_in_place: true }
  core.sensing.range:
    - { name: front_sonar, kind: sonar, fov_deg: 30, max_range_m: 4 }
safety:
  hardware_estop: { present: false }
  limits: { max_speed_mps: 0.3 }
lifecycle:
  offline_capable: true
  end_of_life: Protocolo serial publicado; funciona sem nenhum serviço do fabricante.
```

- G3: "Vocês publicariam isso do seu robô? O que tirariam? Quem preencheria?"
- G1/G2: "Você confia nesses números? O que precisaria para confiar?" (ponte para a
  conformidade)
- Todos: "A linha `end_of_life` muda alguma coisa na sua decisão de compra?"

---

## Cartão E — Segurança fora do app

```
O app NUNCA fala direto com os motores. Todo comando passa pelo guardião do robô:
  • limites do manifesto (ex.: 0,3 m/s) são aplicados mesmo que o app peça mais
  • se o app travar ou a rede cair, o robô para sozinho em ≤ 1 s
  • só o operador libera depois de um e-stop
  • um app pode "pegar" o robô só se ninguém estiver usando (lease)
```

Pergunta: "Isso muda alguma coisa para você? O que falta?"
Ouça G2 e G3 em especial: o que falta para responsabilidade civil e certificação.

---

## O que medir com os cartões
| Cartão | Medida | Registro na ficha |
|---|---|---|
| A | entendeu sem ajuda | sim / parcial / não + o erro |
| B | ação proposta faz sentido | literal |
| C | ajuda / engana / indiferente | categoria |
| D | publicaria (G3) / confia (G1, G2) | sim / com cortes / não + motivo |
| E | objeções de segurança | literal |
