# ADR-0007 — Governança neutra, licenças permissivas, processo de RFC público

- Status: proposto (depende de decisão do Marcos sobre quando e onde abrir)
- Data: 2026-12-19
- Perguntas: RQ6, RQ7 · Atributos: evolução, adoção

## Contexto
Player, MRDS e CARMEN morreram por falta de governança multi-organização; Viam é empresa única
com runtime AGPL e modelo de nuvem paga (críticas no HN sobre medo de "bricking"); Android Things
dependia de um fornecedor; Khronos, CSA e Linux Foundation sustentam OpenXR, Vulkan e Matter;
Open-RMF/ROS migraram para a OSRA (Open Source Robotics Alliance). (`01`, `02`, `07`)

## Decisão
- Especificação: CC-BY 4.0; IDL, esquemas, SDK e referência: **Apache-2.0** (concessão de patente).
- Processo de mudança por **RFC público** (repositório + revisão), com papel de "editor".
- Comitê técnico com assentos para educação, indústria e implementadores.
- Marca "Robodroid compatible" condicionada à suite (ADR-0006).
- Meta de médio prazo: hospedar em fundação neutra (candidatas: OSRA, Linux Foundation, Eclipse);
  até lá, repositório aberto com regras de contribuição escritas (DCO).

## Trade-offs
Fundação custa tempo e dinheiro; adiar é aceitável enquanto o padrão é v0, mas as licenças e o
processo de RFC valem desde o primeiro commit público.
