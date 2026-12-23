# Tutorial: criar um app

Um app é um programa que pede coisas ao robô (andar, girar, ler o sensor) sem saber que robô
é. Este tutorial usa Python. **Não precisa de robô nem de ROS 2** para começar.

## 1. Preparar

```bash
git clone https://github.com/marcospaulo429/robodroid.git
cd robodroid
./setup.sh
```

## 2. Rodar o app de exemplo num robô simulado

Terminal 1, o robô simulado:

```bash
./robodroid run robots/meu-robo.robot.yaml --adapter fake --no-estop-endpoint
```

Terminal 2, o app:

```bash
./robodroid app apps/explorador/main.py       # Ctrl+C para
```

O simulador é simples: integra a velocidade na odometria e o sensor sempre vê tudo a 2 m. Serve
para achar erros de código, não para validar comportamento perto de obstáculos.

`--no-estop-endpoint` é **só para simulação**. No robô real, rode sem ele e abra
`./robodroid estop` (ver o [tutorial de robô novo](novo-robo.md)).

## 3. Criar o seu

```bash
cp -r apps/explorador apps/meu_app
```

Um app tem dois arquivos.

**`app.yaml`** diz do que o app precisa:

```yaml
schema: robodroid.org/app/v1
id: org.seunome.meuapp          # nome único, estilo domínio invertido
name: Meu app
version: 1.0.0
profile: edu-basic@1            # base móvel + 1 sensor de distância
leases: [base]                  # vai controlar a base
entrypoint: { runtime: python, command: main.py }
```

Para exigir algo a mais, acrescente `requires`, por exemplo:

```yaml
requires:
  core.sensing.range:
    fov_deg: ">=180"
```

**`main.py`** é o código. O menor possível:

```python
from robodroid_sdk import Robot

with Robot(app_id="org.seunome.meuapp") as robot:   # pega o controle da base
    robot.advance(0.5)
    robot.turn(90)
```

## 4. O que dá para pedir ao robô

| Chamada | Faz | Observação |
|---|---|---|
| `robot.drive(vx=0.1, wz=0.0, vy=0.0)` | define a velocidade (m/s, rad/s) | vale 0,5 s; repita num laço |
| `robot.stop()` | para | |
| `robot.advance(metros)` | anda e espera terminar | negativo = ré |
| `robot.turn(graus)` | gira e espera terminar | positivo = esquerda; robô tipo carro faz um arco |
| `robot.scan()` | uma leitura do sensor | `ranges_m`, `angle_min_rad`, `angle_increment_rad`; ângulo 0 é o zero do sensor |

Regras que valem em qualquer robô:

- **O robô pode andar menos do que você pediu.** `drive` devolve `applied`, `limited` e os
  motivos. Um robô diferencial ignora `vy`, por exemplo.
- **A segurança não é do app.** Se o operador parar o robô, o sensor sumir ou outro assumir o
  controle, a chamada levanta `RobotError`. Trate e não tente forçar.
- **Se o app travar ou morrer, o robô para sozinho.**
- **Não há desvio de obstáculo automático.** Quem olha o sensor é o seu app.

## 5. Ver em quais robôs o app roda

```bash
./robodroid check apps/meu_app/app.yaml robots/NOME.robot.yaml
```

A resposta é `COMPATIBLE` ou `INCOMPATIBLE`, com o motivo. O `robod` só oferece movimento e
sensor de distância; localização e navegação ainda não existem.

## 6. Rodar no robô real

Com o `robod` e o `./robodroid estop` abertos no robô:

```bash
./robodroid app apps/meu_app/main.py
```

O app roda no mesmo computador do `robod`. Para rodar de outra máquina, inicie o `robod` com
`--listen 0.0.0.0:50051` e use `Robot("IP_DO_ROBO:50051", ...)`, **só em rede confiável**: não há
autenticação.

Em outra linguagem, gere um cliente gRPC a partir de [`spec/proto`](../../spec/proto). Envie o
metadado `x-app-id`, peça o lease da base e renove-o a cada terço do prazo.

## App que é uma skill (VLA)

Uma skill é um app que outro app inicia com `robot.run_skill(nome, alvo)`. Acrescente ao `app.yaml` a seção
`skill` (exemplo: [apps/vla_g1factory](../../apps/vla_g1factory/app.yaml)) e use `SkillRobot` no código: ele já
recebe o lease emprestado e a instrução. Para um VLA, `run_vla(policy, ...)` faz o laço observar → prever →
enviar bloco; `policy(imagem, juntas, instrução, primeira)` é a única parte que muda de um modelo para outro.
Inicie o `robod` com `--skills <pasta>`.
