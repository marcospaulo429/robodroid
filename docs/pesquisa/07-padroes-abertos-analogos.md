# 07 - Padrões abertos análogos (RQ7, RQ6): extensões, versões, conformidade, governança

Método: leitura de repos locais (OpenXR, VDA5050) + conhecimento geral dos demais, **sem navegação nesta rodada**. Itens marcados [a confirmar] devem ser checados na fonte antes de entrar no padrão. Nada de código dos repos foi executado.

## Síntese por padrão

### 1. Android: Treble/VINTF, AIDL estável, CDD/CTS/VTS, uses-feature
- **Extensão**: HALs vendor via interfaces AIDL/HIDL; partição `vendor` separada; `<uses-feature>` no app declara hardware exigido (`required="false"` para opcional). Fontes: source.android.com/docs/core/architecture/vintf, /aidl, /compatibility/cdd.
- **Versão**: interface AIDL "estável" é congelada por versão (`aidl_interface` com `versions`, hash de API); só mudanças aditivas (novos métodos no fim, novos campos); o chamador verifica a versão da implementação em tempo de execução. Treble separou ciclos de OS e de vendor.
- **Conformidade**: manifesto do dispositivo (HALs que ele oferece) x matriz de compatibilidade do framework (o que o OS exige), checados por VINTF; CDD (texto normativo, MUST/SHOULD) + CTS (app-nível) + VTS (vendor). Sem passar, sem acesso aos serviços Google (alavanca comercial, não técnica).
- **Governança**: Google (não aberto em governança; AOSP é aberto em código). 
- **Deu errado**: antes do Treble, atualizar o OS exigia refazer o vendor, e a fragmentação de versões foi crônica; Treble é a correção tardia (2017) [a confirmar ano]. Lição: separar contrato de hardware do ciclo do app desde o início.
- **Lição para nós**: robot.yaml = manifesto; app.yaml requires/optional = matriz de compatibilidade; `uses-feature required=false` é o modelo exato de `optional`.

### 2. OpenXR (Khronos) - lido no repo local
- **Extensão**: registro XML único (`specification/registry/xr.xml`, 999 tags `<extension`). Prefixos: `XR_KHR_` (multi-vendor, aprovada pelo grupo), `XR_EXT_` (multi-vendor, menos formal), `XR_<VENDOR>_` (ex.: `XR_VARJO_`, `XR_MSFT_`). O app liga extensões por nome na criação da instância; extensão não habilitada não pode ser usada.
- **Promoção**: atributo `promotedto` no registro (15 ocorrências no snapshot) aponta para o destino: core (`XR_VERSION_1_1`, ex.: `XR_VARJO_quad_views`, `XR_EXT_samsung_odyssey_controller`) ou outra extensão mais ampla (`XR_MSFT_hand_interaction` -> `XR_EXT_hand_interaction`). Ou seja, vendor -> EXT -> KHR -> core; a antiga continua válida.
- **Versão**: `XR_MAKE_VERSION(maior, menor, patch)`; `XR_CURRENT_API_VERSION` = 1.1.65 no snapshot; 1.1 foi aditiva sobre 1.0 (`XR_API_VERSION_1_0` e `_1_1` coexistem no registro). Patch sobe a cada correção do texto.
- **Conformidade**: Conformance Test Suite (CTS) do Khronos + Adopters Program (implementação que passa pode usar a marca "OpenXR" e é listada) [a confirmar detalhes e taxas em khronos.org/conformance]. O repo local traz o loader (`src/loader`, `specification/loader`), camadas de API (`src/api_layers`) e testes (`src/tests`).
- **Loader**: aplicativo fala com o loader, que descobre o runtime ativo por JSON e injeta API layers (validação, debug). Isso desacopla app de runtime. 
- **Governança**: Khronos Group (consórcio, Working Group, votação de membros, IP framework com licença royalty-free entre membros) [a confirmar].
- **Deu errado**: legado de runtimes proprietários pré-OpenXR (Oculus, SteamVR) forçou adoção lenta; interações por perfil (`interaction profiles`) exigiram bindings por controlador, mantidos como extensões - trabalho crescente. [a confirmar]
- **Lição**: é o análogo mais próximo do nosso caso. Copiar: registro único legível por máquina, prefixos de tier, `promotedto`, loader + layers, CTS + marca.

### 3. Vulkan
- **Extensão**: mesmo registro XML do Khronos (`vk.xml`), tiers KHR/EXT/vendor; features opcionais consultadas por `vkGetPhysicalDeviceFeatures2`.
- **Versão**: 1.0->1.1->1.2->1.3->1.4 promovem extensões a core; core 1.x é aditivo. 
- **Perfis**: **Vulkan Profiles** (JSON) declaram um conjunto mínimo de features/limites (ex.: "Roadmap 2022", "Android Baseline"); app declara o perfil que exige, e há ferramenta de validação [a confirmar nomes exatos]. Fonte: vulkan.lunarg.com/doc/sdk/latest/linux/profiles_definitions.html.
- **Conformidade**: Vulkan CTS (dEQP), submissão ao Khronos, lista pública de produtos conformes.
- **Deu errado**: opcionalidade excessiva -> app precisa de árvores de fallback; os perfis/Roadmap existem justamente para reduzir a matriz.
- **Lição**: perfis (conjuntos nomeados de capacidades) são a resposta à explosão combinatória. Isso sustenta "perfil educacional" e "perfil AMR".

### 4. Matter / CSA
- **Extensão**: Device Types (lista de clusters obrigatórios/opcionais por tipo) + Clusters (conjuntos de atributos, comandos e eventos) + cluster manufacturer-specific com faixa de IDs reservada.
- **Versão**: cada cluster tem `ClusterRevision`; atributos globais `FeatureMap` (bitmap de funcionalidades opcionais) e listas de comandos aceitos/gerados permitem descobrir o que o dispositivo suporta; regra de compatibilidade retroativa por revisão [a confirmar redação].
- **Conformidade**: certificação CSA (programa de testes, Test Harness, ATL), DCL (Distributed Compliance Ledger) registra produtos certificados.
- **Governança**: Connectivity Standards Alliance (membros pagantes, grupos de trabalho); 
- **Deu errado**: lançamento 1.0 com poucos device types, adoção desigual entre ecossistemas e muitos bugs nas primeiras versões [a confirmar, fontes de imprensa].
- **Lição**: bom análogo de "capacidade": cluster = capacidade com contrato; device type = perfil; `FeatureMap` = variantes dentro da capacidade sem criar nova versão. Nosso `capability` deve ter revisão + feature bits.

### 5. VDA 5050 (repo local, v3.0.1)
- **Extensão**: schemas JSON por tópico (`json_schemas/*.schema`); `optionalParameters` no factsheet lista o que o AGV suporta (o que não aparece é "não suportado") - exatamente `requires/optional` invertido.
- **Versão**: `majorVersion` no tópico MQTT (`interfaceName/majorVersion/manufacturer/serialNumber/topic`), então versões maiores coexistem no broker; 1.x -> 2.x -> 3.0.1 (quebras entre majors) [a confirmar histórico em changelog].
- **Conformidade**: nenhum suite oficial no repo (apenas schemas); verificação é por validação de esquema e integrações [a confirmar existência de programa].
- **Governança**: VDA + VDMA (associações industriais) com disclaimer de responsabilidade (texto no README: "recomendação", uso por conta e risco).
- **Lição**: o factsheet é o análogo direto do robot.yaml; versão maior no endereço evita quebra silenciosa; ausência de suite de conformidade deixa interpretação divergente entre fornecedores (risco que devemos evitar).

### 6. Zephyr devicetree + bindings
- **Mecanismo**: hardware descrito em `.dts`; cada nó tem `compatible` que referencia um arquivo **binding** YAML declarando propriedades permitidas, tipos e obrigatoriedade; build falha se o DTS violar o binding. Fonte: docs.zephyrproject.org/latest/build/dts/.
- **Versão**: bindings evoluem no repo principal (revisão por PR); depreciação por avisos e mantendo propriedades antigas por um ciclo [a confirmar política].
- **Conformidade**: validação de esquema em tempo de build (edtlib/CI); não há certificação.
- **Governança**: Linux Foundation, TSC e Zephyr Project, com bindings revisados pelos mantenedores.
- **Lição**: robot.yaml deve ter **binding por capacidade** (esquema YAML versionado), validado por ferramenta determinística antes de rodar; `compatible` = identificador estável da implementação.

### 7. USB device classes e Bluetooth GATT
- **USB**: classes padrão (HID, MSC, CDC, Audio) com driver genérico; Vendor-Specific (0xFF) para o resto; USB-IF faz teste de conformidade (USB-IF Compliance Program) e emite VID. Compatibilidade retroativa total (USB 1.1 -> 3.x). 
- **Bluetooth**: SIG define perfis/GATT services (adopted) + serviços vendor com UUID de 128 bits; qualificação obrigatória para usar a marca (Bluetooth Qualification Process).
- **Deu errado**: perfis Bluetooth clássicos com muitos opcionais e implementações diferentes levaram a problemas de interoperabilidade (A2DP/AVRCP versões e features opcionais) [a confirmar exemplos]; classes USB genéricas permanecem com subclasses vendor, o que levou a drivers proprietários.
- **Lição**: classe padrão com driver/app genérico é o ganho; o vendor-specific deve existir mas ser a exceção rastreada. Exigir qualificação para o uso do nome.

### 8. Fracassos (RQ6)
- **Android Things**: plataforma IoT do Google, anunciada 2016, descontinuada (console desligado 2022) [a confirmar datas]. Causa: dependência de um único fornecedor, escopo atrelado a produtos e ciclos do Google, pouca base de SoCs. Lição: padrão com governança neutra, não um produto de um fornecedor.
- **OSGi em embarcados**: modelo de módulos/serviços dinâmicos, bem-sucedido em Eclipse e gateways residenciais (OSGi Alliance), mas nunca virou plataforma de robôs; peso da JVM e curva de aprendizado [a confirmar fonte]. Lição: contrato de serviços só pega se a linguagem/runtime for leve ou neutro.
- **OpenGL**: dezenas de extensões vendor, muitas nunca promovidas; app precisava de caminhos por GPU; Vulkan reiniciou com perfis. Lição: promoção disciplinada e perfis.
- **Bluetooth perfis opcionais**: ver item 7.
- Robótica: Player (v. docs/pesquisa anteriores), MRDS, RoboMaker, rocon: ver RQ6 nos outros relatórios; não repetido aqui.

## Tabela comparativa

| Padrão | Extensão | Versão | Conformidade | Governança |
|---|---|---|---|---|
| Android | HAL vendor, uses-feature | AIDL congelado, aditivo | VINTF + CDD/CTS/VTS | Google |
| OpenXR | KHR/EXT/vendor + promotedto | 1.x aditivo | CTS + Adopters | Khronos |
| Vulkan | idem + perfis | 1.x aditivo | CTS | Khronos |
| Matter | clusters, device types, FeatureMap | ClusterRevision | certificação + DCL | CSA |
| VDA 5050 | optionalParameters | major no tópico | só schemas | VDA/VDMA |
| Zephyr | bindings YAML | PR/revisão | schema no build | LF/TSC |
| USB/BT | classe + vendor-specific | retrocompatível | qualificação | USB-IF/SIG |

## Recomendações para o padrão Robodroid

1. **Extensões e promoção**: registro único legível por máquina (YAML/XML) de capacidades. Tiers de nome: `core.*`, `ext.*` (multi-vendor), `x.<vendor>.*` (privado). Campo `promoted_to` e `deprecated_since`, igual ao OpenXR; a antiga nunca some do contrato. Critério de promoção: duas implementações independentes + um app real (padrão IETF/W3C de "running code") [a confirmar como regra nossa].
2. **Versionamento**: `.proto` só aditivo (nunca reusar número de campo, `reserved` para removidos; verificação automática de quebra com ferramenta tipo `buf breaking` [a confirmar]). Cada capacidade tem `revision` + `feature bits` (Matter); o padrão tem versão `major.minor` (OpenXR); major só em último caso e embutido no endereço (VDA 5050). Tempo mínimo de suporte declarado (ex.: décadas para core).
3. **Perfis**: conjuntos nomeados de capacidades obrigatórias (Vulkan Profiles / Matter device types): `edu-basic` (movimento, sensores simples, saída de texto/LED), `edu-vision`, `amr-nav` (navegação, mapa, odometria, parada de emergência) etc. app.yaml declara `profile` + `requires/optional` por exceção. Evitar mais que ~5 perfis no início.
4. **Conformidade**: (a) esquemas de robot.yaml e app.yaml validados por ferramenta (Zephyr); (b) suite de conformidade com testes por capacidade, rodando contra o robô real ou simulado (CTS/VTS); (c) um loader/runtime de referência com camadas de validação (OpenXR); (d) registro público de produtos conformes e marca controlada (DCL, Adopters). Segurança/guardião tem testes obrigatórios e separados.
5. **Governança**: fundação neutra (modelo Khronos/LF/CSA) com: contribuição aberta, licença de patentes royalty-free, comitê técnico com assentos para educação e indústria, processo de proposta (RFC) com registro público, marca registrada para conformidade. Desde o início evitar dependência de uma única empresa (lição Android Things).
6. **O que evitar**: opcionalidade sem perfis (BT, OpenGL), padrão sem suite (VDA 5050), ciclo atrelado a um fornecedor (Android Things), vendor-specific sem rastreio (USB).

## Pendências [a confirmar]
Datas de Treble e Android Things; termos do Adopters Program e IP framework do Khronos; política de depreciação do Zephyr; histórico de versões do VDA 5050; regras de ClusterRevision do Matter.
