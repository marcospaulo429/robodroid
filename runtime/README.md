# robod — o "Android para Robôs" rodando no robô

`robod` fica entre o app e o robô. O app fala o contrato [`robodroid.v1`](../spec/proto) (gRPC);
o `robod` fala com o hardware pelo adaptador ROS 2. A segurança fica no `robod`, não no app.

```
app ──gRPC──> robod [ lease · e-stop · guardião ] ──ROS 2──> cmd_vel / odom / scan
```

**Estado:** testado com robô simulado em software e com um nó ROS 2 (Humble) que imita a base.
**Ainda não testado em robô real.**

## Tutoriais

- [Ligar um robô novo](../docs/tutoriais/novo-robo.md)
- [Criar um app](../docs/tutoriais/novo-app.md)

## Limites que você precisa saber

- **O e-stop por software não é um dispositivo de segurança certificado.** Tenha como cortar a
  energia na mão.
- O driver da sua base precisa parar sozinho se `cmd_vel` sumir (watchdog). Se o `robod` ou o
  computador travar, é ele que para o robô. Teste: mate o `robod` com o robô suspenso.
- **Não há parada por obstáculo.** O sensor é entregue ao app; o guardião só para se o sensor
  parar de mandar dados.
- Não há autenticação de app nem TLS. Por padrão o `robod` só aceita conexões da própria
  máquina; `--listen 0.0.0.0:50051` abre para a rede (só em rede confiável).
- Implementado: `core.safety`, `core.motion.base`, `core.sensing.range`. **Não** implementado:
  `core.localization`, `core.navigation` e `go_to_local_pose`. O `robod` não anuncia o que não
  executa.
- Outro hardware sem ROS 2: escreva um adaptador em `robod/adapters/` (ver a classe `Adapter`).

