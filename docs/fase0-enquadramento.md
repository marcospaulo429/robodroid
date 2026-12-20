# Fase 0 — Enquadramento

Data: 2026-12-19 · Status: aprovado para guiar as fases 1 a 3

## Objetivo do projeto (decidido com o Marcos em 2026-12-19)

Um **padrão aberto** — não um produto nem só um artigo — para que o mesmo app rode em robôs de
corpos diferentes, tanto **educacionais** (kits baratos, muitas vezes sem ROS) quanto **de
aplicação real** (AMRs, braços industriais, quadrúpedes). Deve durar: ser adotável no mundo
inteiro e evoluir por décadas sem quebrar apps.

Consequência: o que importa não é só a arquitetura do `robod`, mas a **especificação** (contratos,
semântica das capacidades, regras de compatibilidade, testes de conformidade e governança).
Implementações podem ser várias.

## Perguntas de pesquisa

| ID | Pergunta |
|---|---|
| RQ1 | Já existe plataforma/padrão aberto que junte: abstração por capacidade, app instalável, compatibilidade verificada antes de instalar, segurança fora do app? O que sobra de diferencial? |
| RQ2 | Qual nível de abstração de **movimento** permite que o mesmo app rode em diferencial, Ackermann, omni e pernas? (velocidade do corpo, primitivas de manobra, intenção/objetivo, ou combinação) |
| RQ3 | Qual padrão de **segurança** adotar (Simplex/runtime assurance, watchdog, posse de recursos, sandbox) e como evitar que caminhos internos (Nav2, MoveIt, o próprio app com acesso ao middleware) contornem o guardião? |
| RQ4 | Como a literatura **mede** portabilidade, esforço de integração e compatibilidade? |
| RQ5 | Que esquemas de **descrição de robô e de capacidade** já existem (URDF/SDF, configs do Viam, ISO 22166, IEEE 1872, Capability/Skill da Indústria 4.0, VDA 5050, devicetree do Zephyr…)? O que reaproveitar? |
| RQ6 | Por que padrões e plataformas anteriores **morreram ou não pegaram** (Player, MRDS, Android Things, RoboMaker, rocon…)? Quais lições para governança, evolução de versão e adoção? |
| RQ7 | Como padrões abertos de sucesso em outras áreas (Android CDD/CTS, Treble/VINTF, OpenXR, Vulkan, USB device classes, POSIX, Zephyr devicetree) organizam **extensões, versões, conformidade e governança**? |
| RQ8 | Qual **transporte/IPC e camada de baixo** usar: ROS 2 obrigatório ou opcional? gRPC, Zenoh, DDS, outro? Como cobrir robôs educacionais sem ROS (microcontroladores, Bluetooth, serial)? |
| RQ9 | Quais as **dores reais** de usuários (professores, desenvolvedores, integradores) com ROS 2, kits educacionais e plataformas existentes (Reddit, Discourse, HN)? |

## Atributos de qualidade (cenários para a análise tipo ATAM da fase 3)

Ordem de prioridade proposta (a validar):

1. **Portabilidade de apps** — o mesmo app, zero linhas alteradas, em ≥ 4 corpos.
2. **Evolução sem quebra** — o contrato cresce por 10+ anos; app de 2027 roda em robô de 2035.
3. **Segurança física** — nenhum app consegue mover o robô fora dos limites, nem continuar movendo se travar.
4. **Facilidade de portar um robô** — robô "padrão" entra só com manifesto; robô não-ROS com adaptador pequeno.
5. **Amplitude de hardware** — de micro:bit/ESP32 a AMR industrial e braço colaborativo.
6. **Simplicidade para quem aprende** — professor/aluno programa sem saber ROS, cinemática ou tópicos.
7. **Desempenho** — sobrecarga < 5 ms por comando; roda em Raspberry Pi 5 / Jetson; offline.
8. **Implementações independentes** — outro grupo consegue implementar o runtime só lendo a especificação.

## Critérios para comparar alternativas (fases 1–3)

Para cada trabalho analisado: nível da abstração; contrato e como evolui (versões, extensões);
descrição do robô (manifesto); verificação de compatibilidade; modelo de app (empacotamento,
ciclo de vida, isolamento); segurança (onde fica, o que cobre); arbitragem de recursos;
transporte; licença e governança; adoção atual; **o que deu errado / críticas**; o que copiar;
o que evitar.

## Protocolo da fase 1 (mapeamento)

- Método: mapeamento sistemático (Petersen et al., 2015) + snowballing (Wohlin, 2014),
  executado por eixos em paralelo por subagentes.
- Fontes: IEEE Xplore, ACM DL, arXiv, Google Scholar, Scopus (quando acessível),
  documentação oficial, ROSCon, ROS Discourse, Reddit, Hacker News, GitHub.
- Inclusão: trata de abstração de hardware de robô, plataforma de apps para robôs, descrição
  de capacidades, segurança em tempo de execução para robôs, robótica educacional multi-robô,
  ou padrão de outra área usado como analogia. Exclusão: só controle de baixo nível sem
  componente de arquitetura de software; sem fonte verificável.
- Saída de cada eixo: `docs/pesquisa/NN-eixo.md` com fichas por trabalho (critérios acima),
  síntese, lições e referências.

## Restrições definidas

- **Sem validação prática** nas fases 0–3: não instalar plataformas, não portar robôs, não
  rodar simulador. A análise de repositórios é por leitura de código e documentação.
- Repositórios clonados em `data/repos/` (fora do git).

## Ajustes ao documento v2 já identificados (entram como hipóteses a decidir na fase 3)

- H1. Nav2 e MoveIt publicam direto no robô → o guardião pode ser contornado.
- H2. `turn(90)` não existe em Ackermann → conflito com "zero linhas" (RQ2).
- H3. Capacidade booleana é pouco; requisitos paramétricos (`fov_deg >= 180`).
- H4. Faltam referenciais (REP-103/105) e capacidade de localização.
- H5. Falta conjunto de conformidade (equivalente ao CTS do Android).
- H6. O guardião não é segurança funcional certificada; deixar explícito.
- H7. Processo do app pode acessar o middleware diretamente (isolamento mínimo).
- H8. Robôs educacionais sem ROS precisam de caminho de primeira classe (padrão aberto).
