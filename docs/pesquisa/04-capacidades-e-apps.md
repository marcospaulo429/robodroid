# 04 — Modelos de capacidade/skill e plataformas de apps (RQ1, RQ5, RQ6)

Data: 2026-12-19. Código nos repos foi só lido, nada executado. `[a confirmar]` = não verificado em fonte primária.

## 1. Evidência por sistema

### 1.1 osrf/capabilities (ROS 1) — `data/repos/capabilities-ros1`
- Três entidades: **interface** (`RGBCamera.yaml`), **provider** (como implementar, via launch file) e **semantic interface** (renomeia/especializa uma interface). Fonte: `doc/capabilities.specs.rst`.
- **Nome**: string livre `pacote/Nome` (ex. `RGBCamera`), sem namespace global nem registro central.
- **Versão**: só `spec_version: 1` do *formato* do YAML; qualquer outro valor é rejeitado (`src/capabilities/specs/interface.py` l.177-181). **Não há versão da capacidade** nem semver. Mudar uma interface = quebrar.
- **Semântica**: puramente sintática (tópicos, serviços, ações, parâmetros ROS com tipo de mensagem). A descrição é texto livre. Não há semântica formal.
- **Parametrização**: nenhuma na interface (não declara "câmera ≥ 30 fps"). Parâmetros são só parâmetros ROS.
- **Matching**: o app pede a interface pelo nome; o servidor escolhe o provider (default ou preferido) e sobe o launch file; contagem de referências `use/free`. Sem checagem prévia à instalação: é resolução em tempo de execução.
- **Status**: último release 0.3.1 (2020-03, `CHANGELOG.rst`); o design nunca teve doc organizada (README lista 3 Google Docs). Reimplementação ROS 2 `capabilities2` é comunitária (CollaborativeRoboticsLab; artigo HRI 2025), mantém interface/provider/semantic interface e foca em LLM/skills ([repo](https://github.com/CollaborativeRoboticsLab/capabilities2), [PR #43](https://github.com/CollaborativeRoboticsLab/capabilities2/pull/43)). Não achei página oficial OSRF/ROS 2.

### 1.2 rocon_app_platform — `data/repos/rocon_app_platform`
- Um **rapp** = `.rapp` (display, description, `public_interface`, `compatibility`, ícone) + arquivo de interface listando publishers/subscribers/services/actions com tipos (ex. `make_a_map.rapp`, `make_a_map.interface`).
- **Nome/versão**: nome de recurso ROS `pacote/app`; sem versão própria do rapp além da do pacote ROS. Há herança entre rapps (`is_implementation`, resolução de ancestrais em `indexer.py`).
- **Matching**: campo `compatibility: rocon:/...` é uma **URI** comparada com a URI do robô (`rapp.is_compatible(uri)`, `indexer.get_compatible_rapps` → compatíveis / incompatíveis / inválidos). Isso é compatibilidade **pré-execução**, o mais próximo do nosso alvo. A sintaxe da URI (hardware/OS/ROS distro/nome) está no pacote externo `rocon_uri` [a confirmar; não está no repo]. Os exemplos do repo usam `rocon:/` (curinga, "serve em tudo"), sinal de que o filtro quase não era usado.
- **Parametrização**: nenhuma além de strings da URI e remappings.
- **Status**: último commit 2017-01-12 (`git log`). Ligado ao ROS 1 e ao multimaster.

### 1.3 SkiROS2 — `data/repos/skiros2`
- Skill = classe Python com `Param` tipado (`ParamTypes`: Required/Optional/Inferred), **pré e pós-condições** sobre um modelo de mundo (ontologia OWL no `world_model`), e `expand` para compor (behavior tree). Nomes de parâmetros de condição como `Hardware` (marca recurso como ocupado durante a skill), `Consume`, `RespectType` (`core/abstract_skill.py` l.17-20).
- **Semântica formal**: a melhor das três (ontologia + condições), mas amarrada ao próprio world model. Sem versão de skill; sem manifesto instalável; sem verificação app×robô antes de rodar (a relação `HasSkill` Robot→Skill existe, comentada em `generateDefConditions`).
- **Requisito paramétrico**: só como tipos/condições em tempo de planejamento, não como faixa numérica declarativa. Último commit 2024-09 no clone.

### 1.4 Web (resumo; dados de busca, não li as normas)
- **Plataforma Indústria 4.0, modelo CSS**: *capability* = especificação abstrata, independente de implementação; *skill* = implementação invocável (ex. OPC UA); *service* = oferta de negócio. Ontologia é o veículo sugerido; armazenamento via submodelo AAS "Capability Description" ([white paper](https://industrialdigitaltwin.org/wp-content/uploads/2021/09/11_capabilities_i40_components_en_2020.pdf), [modelo de referência](https://arxiv.org/pdf/2209.09632), [extensões 2025](https://www.plattform-i40.de/IP/Redaktion/EN/Downloads/Publikation/2025-i40-capabilities.pdf?__blob=publicationFile&v=1)). Reaproveitar a separação capability (contrato) × skill (implementação). Detalhe de propriedades/restrições: [a confirmar] lendo o PDF.
- **IEEE 1872.2-2021 (AuR)**: ontologia de robótica autônoma sobre o núcleo 1872-2015 (CORA); revisão em andamento ([grupo](https://sagroups.ieee.org/1872-2/)). É vocabulário de modelagem, não mecanismo de instalação/compatibilidade.
- **ISO 22166-1** (modularidade de robôs de serviço) e 22166-201 (modelo de informação de módulos): só encontrei os títulos ([roadmap UE](https://interoperable-europe.ec.europa.eu/collection/rolling-plan-ict-standardisation/robotics-and-autonomous-systems-rp-2025)). Conteúdo [a confirmar]; a norma é paga.
- **Intrinsic Flowstate**: skills com parâmetros em proto + manifest, parametrizáveis no editor; formato do manifesto **[a confirmar]** (a busca não trouxe a documentação oficial; só um [repo comunitário](https://github.com/enghmax/flowstate-skills) citando "proto params, skill implementation, manifest").
- **Lojas atuais**: OpenMind (OM1) abriu app store em jan-fev/2026 com 5 apps e 8 parceiros de hardware; Unitree tem UniStore (24 skills no lançamento; data diverge entre fontes: dez/2025 vs mai/2026) ([aibusiness](https://aibusiness.com/robotics/openmind-unveils-robot-app-store), [theroboticlife](https://theroboticlife.com/humanoid-robot-app-stores/)). Catálogos pequenos; mecanismo de compatibilidade não documentado nas fontes que vi [a confirmar].
- **RoboEarth/Rapyuta**: código alfa do Rapyuta foi declarado obsoleto pelos próprios autores por ser impraticável de manter (reescrita "Rapyuta Core") ([repo](https://github.com/rapyuta-robotics/rce)). Não achei fonte sobre o fim de RoboEarth nem de rocon.
- **Android Things**: console encerrado em 5/1/2022. Google disse pouco; as causas aparecem como inferência de imprensa: foco reduzido a smart displays em 2019, baixa adoção, exigência de hardware mais forte que MCUs, pouco incentivo a fabricantes ([failory](https://www.failory.com/google/android-things), [microej](https://www.microej.com/news/what-happened-to-android-things-why-did-google-kill-its-iot-os/), [9to5google](https://9to5google.com/2020/12/17/android-things-shutdown/)). Todas **opinião**, não declaração oficial.

### 1.5 Android: como declara features e compatibilidade ([doc oficial](https://developer.android.com/guide/topics/manifest/uses-feature-element))
- `<uses-feature android:name="android.hardware.camera"/>`: nome em string reverse-DNS, **booleano** (existe/não existe).
- `required` default = **true** (se omitido, o Play filtra); `required="false"` desliga o filtro e o app trata a ausência em runtime (`hasSystemFeature`).
- Exceção paramétrica: `glEsVersion` (16 bits maior/menor, ex. `0x00030002`), no máximo um por manifesto. Como o Play casa isso e o efeito de `required=false` nele: [a confirmar].
- Permissões podem *implicar* features; a declaração explícita prevalece. Isso gera filtros surpresa (lição: implícito é fonte de bug).
- O Play filtra a instalação; o app ainda checa em runtime. Duas camadas.

## 2. Respostas às perguntas

1. **Nomeação**: todos usam string plana sem registro central (`pacote/Nome`, `rocon:/`, reverse-DNS no Android). Só o Android tem namespace global funcional, e só porque há dono (Google/CDD).
2. **Versionamento**: ninguém versiona a *capacidade* com semântica de compatibilidade. capabilities versiona só o formato (`spec_version`), rocon usa a versão do pacote, SkiROS2 nada. O Android versiona por nível de API e por feature-nome novo (nunca muda o significado de um nome).
3. **Semântica formal**: SkiROS2 (ontologia + pré/pós-condições) e CSS/IEEE 1872.2 (ontologia). Os de ROS são só assinatura de tipos.
4. **Requisitos paramétricos (H3)**: **nenhum dos três repos tem**. No Android, só `glEsVersion` (um inteiro com ordem total). CSS/Intrinsic têm propriedades/parâmetros, mas o casamento "requisito ≤ capacidade do corpo" não apareceu nas fontes que li. H3 continua **sem concorrente direto na evidência** (cuidado: ausência na busca não é prova de ausência; Flowstate e CSS merecem leitura primária).
5. **Matching**: capabilities = resolução em runtime (nome → provider); rocon = filtro pré-instalação por URI (curinga na prática); Android = conjunto de features booleanas + `required`; SkiROS2 = precondições em planejamento. Só rocon e Android fazem "antes de instalar".
6. **Por que rocon e capabilities não pegaram** (inferência minha, sem fonte que afirme causas; marcar como hipótese):
   - Acoplados ao ROS 1/multimaster, que perdeu terreno para ROS 2 (rocon parou em 2017, capabilities em 2020).
   - Sem dono de mercado: nenhum fabricante de hardware precisava ou era obrigado a publicar providers/interfaces (mesmo problema que MicroEJ aponta para Android Things: sem incentivo para fabricantes).
   - Interface = tipos de mensagem, sem comportamento nem faixas; "compatível" não garantia "funciona".
   - Sem conformidade/testes (CTS-like) nem governança; docs de design em Google Docs soltos.
   - Filtro de compatibilidade sem uso real (`rocon:/` em tudo).
   - Sem app store/ecossistema de desenvolvedores; os apps de exemplo eram turtlebot/chirp.

## 3. PROPOSTA para o padrão

**Nomear.** Reverse-DNS com namespace de governança: `robodroid.motion.base.velocity`, `robodroid.perception.camera.rgb`; extensões de fabricante em `com.fabricante.*`. Regra Android: **um nome nunca muda de significado**; mudança incompatível = nome novo (`...velocity2` ou major no ID, ver abaixo). Capacidade (contrato abstrato) separada de skill/provider (implementação), como no CSS.

**Versionar.** Cada capacidade tem `major.minor`: minor só adiciona (campos/operações opcionais); major quebra. App declara `requires: {cap: "camera.rgb", version: ">=1.2 <2"}`; robô declara a versão que implementa. Versão do *formato* do manifesto separada (`spec_version`, como o capabilities), com regra de ignorar chaves desconhecidas. Registro público de capacidades com processo de revisão (lição do Android CDD e do vazio de governança do rocon/capabilities).

**Parametrizar (H3).** Evoluir de booleano (Android) para **restrições tipadas com unidade**, avaliadas contra o manifesto do robô:
```yaml
requires:
  - cap: robodroid.perception.camera.rgb
    version: ">=1.0 <2"
    params: { fps: {min: 15}, resolution: {min: [640,480]}, fov_deg: {min: 60} }
  - cap: robodroid.motion.base.velocity
    params: { vx_max: {min: 0.3, unit: m/s} }
optional:
  - cap: robodroid.perception.lidar2d
    degrades: "sem mapa; usa evitar-obstáculo por câmera"
```
Predicados limitados e decidíveis (min, max, enum, conjunto contém, booleano), sem lógica arbitrária. Cada parâmetro de uma capacidade tem tipo, unidade e **direção** (maior é melhor / menor é melhor / enum) definida na especificação da capacidade, para o matching ser mecânico. O robô declara valores (ou faixas) no manifesto; sempre com unidade SI.

**Matching.** Duas camadas, como no Android: (1) **verificação estática antes de instalar** sobre `requires/optional` × manifesto do robô, com resultado em três estados e **explicação** (`ok`, `ok-com-degradação [lista optional ausente]`, `incompatível [cap/param que falhou, valor exigido vs. valor do robô]`); (2) **guardião em runtime** que reconfere e recusa chamadas fora do contratado (o que Android/rocon não fazem de forma forte). `required` default = **true** (igual Android), explicitar optional. Nada de requisitos implícitos (lição das permissões que implicam features). Ordem total só dentro de um parâmetro; sem comparar capacidades diferentes. Semântica formal: começar leve (YAML + JSON Schema por capacidade) com URI estável para alinhar depois a CSS/IEEE 1872.2 (campo opcional `ontology_iri`), sem depender de OWL.

**O que fica de diferencial (RQ1)**: nenhum sistema visto junta (a) versão semântica por capacidade, (b) requisitos paramétricos com direção/unidade, (c) verificação pré-instalação com explicação e (d) guardião externo. Verificar CSS e Flowstate em fonte primária antes de afirmar novidade.

## 4. Lacunas
Ler PDF do CSS 2025, docs do Intrinsic SDK, sintaxe de `rocon_uri`, e ISO 22166 (paga). Não verifiquei por que RoboEarth/rocon acabaram com fonte primária.
