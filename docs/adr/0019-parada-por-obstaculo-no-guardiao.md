# ADR-0019 — Parada por obstáculo no guardião

- Status: proposto
- Data: 2026-12-23

## Contexto
O ADR-0014 registrou que parada por obstáculo não fazia parte de `core.safety`. O Mobi já tem uma guarda
própria (polígono do corpo, margem de 8 cm, contato). Ligá-lo ao `robod` sem ela seria um retrocesso.

## Alternativas consideradas
| Alternativa | Prós | Contras |
|---|---|---|
| Deixar no app | nada muda no runtime | cada app reimplementa; um app com defeito colide |
| Deixar no driver do robô | independe do `robod` | uma versão por robô, e simulador e real divergem |
| No guardião, com o corpo no manifesto (**escolhida**) | a mesma regra para todos os robôs e apps | o guardião passa a depender do sensor |

## Decisão
`safety.obstacle_stop` (opcional) liga a regra. O corpo vem de `geometry.footprint_m` e `geometry.turn_center_m`; a posição
do sensor, de `mount_x_m`, `mount_y_m` e `mount_yaw_rad`. Sem leitura válida, o robô não anda. O comando
recusado volta com `SAFETY_BLOCKED`, e os eventos são `OBSTACLE` e `CONTACT`.

## Por quê
É a regra já usada no Mobi, com os números fora do código. Um teste no akc-harness compara as duas em 3000 estados
sorteados: mesma decisão e mesma velocidade em todos.

## Trade-offs aceitos
- O corpo precisa ser um retângulo alinhado ao `base_link`.
- Só vê o que o sensor vê: vidro, degraus e o que está fora do plano do lidar ficam para o contato, que demora 2,5 s.
- Com o e-stop, não substitui dispositivo de segurança certificado.

## Consequências e o que validar depois
- Medir a distância de parada real do Mobi (`brake_mps2` e `reaction_s` são suposições).
- Confirmar a posição do lidar no robô real.
- O G1 não usa: o simulador não tem lidar declarado.
