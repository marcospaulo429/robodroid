# Tutorial: ligar um robô novo

Serve para uma base móvel com ROS 2. Leva o robô do zero até andar 10 cm comandado pelo
`robod`, o programa que fica entre os apps e o robô.

**Precisa de:** Python 3 com `python3-venv`, ROS 2 com o driver da sua base funcionando, e
internet só na instalação.

> **Segurança.** A parada de emergência por software não é um dispositivo certificado. Tenha
> como cortar a energia na mão e faça os primeiros testes com as rodas fora do chão.

## 1. Instalar (no computador do robô)

```bash
git clone -b fase-6-base https://github.com/marcospaulo429/robodroid.git
cd robodroid
source /opt/ros/humble/setup.bash        # troque pela sua distro
./setup.sh
./robodroid test                         # tudo deve terminar em OK; não move o robô
```

## 2. Descobrir os dados do robô

Ligue o driver da base como você já faz e rode:

```bash
ros2 topic list -t              # nomes e tipos dos tópicos
ros2 topic info /cmd_vel -v     # tipo que a base assina: Twist ou TwistStamped
ros2 topic hz /scan             # taxa do sensor de distância
ros2 topic echo /scan --once    # ângulos, alcance mínimo e máximo, frame_id
```

## 3. Descrever o robô

```bash
cp robots/meu-robo.robot.yaml robots/NOME.robot.yaml
```

Edite a cópia. O que sempre muda:

| Campo | O que pôr |
|---|---|
| `identity` | fabricante e modelo |
| `locomotion`, `holonomic`, `can_rotate_in_place` | como o robô anda (tabela abaixo) |
| `max_vx_mps`, `max_wz_radps` | velocidades máximas da base |
| `safety.limits` | o teto que **você** permite; comece baixo |
| `core.sensing.range` | os dados do sensor vistos no passo 2 |
| `binding.ros2.mapping` | nomes dos tópicos e `cmd_vel_type` |

| Tipo de robô | `locomotion` | `holonomic` | `can_rotate_in_place` | `min_turn_radius_m` |
|---|---|---|---|---|
| duas rodas motrizes | `differential` | `false` | `true` | `0` |
| tipo carro | `ackermann` | `false` | `false` | raio mínimo real |
| rodas mecanum | `mecanum` | `true` | `true` | `0` (e preencha `max_vy_mps`) |

- **Sem sensor de distância:** apague `core.sensing.range` e `sensor_staleness_s`.
- **Driver com namespace:** ponha `binding.ros2.namespace` e tire a `/` inicial dos tópicos.
- **Botão físico que corta os motores:** `hardware_estop: { present: true, kind: button }`.
  Aí o `robod` deixa de exigir o terminal de parada.

## 4. Primeiro teste, com as rodas fora do chão

Desligue teleop, Nav2 ou qualquer nó que publique em `cmd_vel`: o `robod` publica nele o tempo
todo (zero quando parado).

Abra três terminais na pasta do projeto, todos com o `source` do ROS:

```bash
./robodroid run robots/NOME.robot.yaml        # 1: o robod
./robodroid estop                             # 2: parada de emergência
./robodroid example teste_ligacao             # 3: só lê, não move
```

No terminal 2 o robô **começa parado**: `r` + Enter libera, Enter sozinho para. Libere e rode:

```bash
./robodroid example teste_ligacao --move      # anda 10 cm e gira 30°
```

## 5. Conferir antes de pôr no chão

- [ ] Andou para a **frente** e girou para a **esquerda**.
- [ ] Enter no terminal 2 parou o robô.
- [ ] Fechar o terminal 2 parou o robô.
- [ ] Matar o `robod` (`pkill -9 -f "python -m robod robots"`) parou o robô. Se não parou, o
      driver da base não tem *watchdog* em `cmd_vel`: resolva isso antes de continuar.

## Se não funcionar

| Sintoma | Causa provável |
|---|---|
| `ESTOPPED` | `./robodroid estop` não está aberto ou não foi liberado (`r`) |
| `SAFETY_BLOCKED` | sensor sem dados: tópico errado ou sensor mais lento que `sensor_staleness_s` |
| manobra `UNAVAILABLE` | sem odometria: tópico `odom` errado |
| manobra `TIMEOUT` | o robô não anda: `cmd_vel` ou `cmd_vel_type` errado |
| `ROS 2 indisponível` | faltou o `source` antes do `./setup.sh` ou do `./robodroid run` |
| tópicos não aparecem | `ROS_DOMAIN_ID` diferente do usado pelo driver |

## Robô sem ROS 2

Escreva um adaptador em `runtime/robod/adapters/`: uma classe filha de `Adapter` com
`send_velocity` (obrigatório), `odometry` (necessário para `advance` e `turn`), `range_scan` e,
se houver, `hardware_estop` e `set_power`. Use [`fake.py`](../../runtime/robod/adapters/fake.py)
como modelo, registre a classe na função `create` de
[`adapters/__init__.py`](../../runtime/robod/adapters/__init__.py) e ponha
`binding.adapter: serial` (ou `ble`, `custom`) no manifesto.
