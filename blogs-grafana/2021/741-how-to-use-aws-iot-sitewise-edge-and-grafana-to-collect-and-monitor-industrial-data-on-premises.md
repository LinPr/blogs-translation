# 如何用 AWS IoT SiteWise Edge 和 Grafana 在本地采集并监控工业数据

> 原文标题：How to use AWS IoT SiteWise Edge and Grafana to collect and monitor industrial data on-premises
> 原文链接：https://grafana.com/blog/how-to-use-aws-iot-sitewise-edge-and-grafana-to-collect-and-monitor-industrial-data-on-premises/
> 发布日期：2021-09-10

---

## 核心要点

- AWS IoT SiteWise 插件新增 **SiteWise Edge** 支持：Grafana 可以直接查询存储在工厂本地（边缘）的资产数据，而不只查 AWS 云上的那份。
- 数据链路四步：配置并安装网关 → 在 SiteWise 里建 **asset model** 与 asset → 配置边缘处理方式 → 在 Grafana 里把 region 选为 "Edge" 并接入本地网关。
- 边缘处理有三种模式：全部属性在云上计算、全部在边缘计算、或者逐属性混合——按属性决定哪些上云、哪些留在厂内。
- SiteWise Edge 软件只能装在 **Linux** 的网关设备或工业计算机上，在 SiteWise 控制台配置后下载设备安装包。
- 资产模型只需配一次，其中的 context、transform、metric 会自动套用到由它创建的所有 asset 上。
- 网络不稳定也不影响本地监控；数据还能通过 SiteWise Edge 路由到 S3、QuickSight、SageMaker 等 AWS 服务。

## 导读

工业现场的监控难在两处：一边是产线上跑着 OPC-UA 之类五花八门的协议，另一边是厂区网络时断时续、带宽有限，而业务又要求近乎实时地看到设备状态和 OEE 这类指标。这篇由 AWS IoT SiteWise 产品经理写的文章，讲的是 Grafana 的 SiteWise 插件新增边缘支持之后，整条链路如何留在厂内完成：网关采集、资产模型补语境、边缘算指标、Grafana 出看板。读完你能拿到四步落地流程，理解 asset model / transform / metric 三者的关系，也能判断什么时候该把计算放在边缘、什么时候放回云上。

---

*Tajammal 热衷于打造从零到一的愉悦体验。他目前是 AWS IoT SiteWise 的产品经理，专注 SiteWise Edge，帮助工业客户从运营数据中获得洞察。你可以在 [LinkedIn](https://www.linkedin.com/in/tajammalsheikh/) 上联系他。*

[Grafana 的 AWS IoT SiteWise 插件](/grafana/plugins/grafana-iot-sitewise-datasource/?pg=how-to-use-aws-iot-sitewise-edge-and-grafana-to-collect-and-monitor-industrial-data-on-premises&plcmt=in-text)的初衷，是让 AWS IoT SiteWise 客户能用 Grafana 看板来可视化和监控工业设备数据。工业客户用 AWS IoT SiteWise 大规模地采集、处理并监控他们的工业数据。这个插件让他们可以用 Grafana 看板来监控由 AWS IoT SiteWise 存储在 AWS 云上的这些数据。现在，我们为 AWS IoT SiteWise 插件加上了对 SiteWise Edge 特性的支持，Grafana 用户因此可以监控由 AWS IoT SiteWise 在本地（也就是边缘）处理和存储的工业数据。

本文会介绍 SiteWise Edge 这一 AWS IoT SiteWise 的特性，以及如何用它来采集、处理和监控工业设备数据。

不过先讲点背景：制造业、消费品与包装品（CPG）、油气等行业的工业客户，都在寻找降低浪费的办法——提升运营效率、减少产品缺陷、减少非计划停机。他们希望通过近乎实时地监控工业设备，在问题被发现的第一时间就降低业务影响，从而获得对运营的洞察。同时，他们还要在自己的约束条件内运营和监控，比如车间里时断时续的连通性、低带宽的连接。这就要求采集、处理和监控这三类应用，在云端与本地都能无缝地、近乎实时地工作。

开发一套近乎实时的采集、处理、监控应用是相当有挑战的。开发者要写采集程序，用多种协议从各种来源取数；要给数据补上语境（比如关联到产生这条数据的资产、给数据加上计量单位），再处理成人类可读、可行动的形态；然后还得做出应用来可视化这些数据。此外，他们需要在本地和云端都建好存储这套数据的基础设施。对运营优先、资源有限的工业客户来说，自研并长期维护这些，既贵又耗时。

AWS 在 2020 年 7 月正式发布（GA）AWS IoT SiteWise，正是为了解决这些客户需求，让工业开发者不必再为工业应用自建并维护数据与分析基础设施。AWS IoT SiteWise 是一项托管服务，可以大规模地轻松采集、存储、组织和监控来自工业设备的数据，帮助客户做出更好的、数据驱动的决策。有了 SiteWise Edge，客户现在可以在本地处理和监控数据。在本地监控意味着即使连通性时断时续，也始终能看到工业设备数据。他们还能通过 AWS IoT SiteWise API 访问这些数据，供本地应用使用。SiteWise Edge 在所有提供 AWS IoT SiteWise 的区域均可使用。完整的区域列表见 [AWS 区域表](https://aws.amazon.com/about-aws/global-infrastructure/regional-product-services/)。

## AWS IoT SiteWise 如何工作

监控工业设备数据的第一步，是采集设备的原始数据。你可以用 SiteWise Edge 软件把本地服务器连到 AWS IoT SiteWise。在 AWS IoT SiteWise 控制台里配置好这个软件，再下载 SiteWise Edge 软件的设备安装包即可。该软件可以装在网关设备上，也可以装在运行 Linux 操作系统的工业计算机上。借助它，SiteWise Edge 会在本地采集、处理并存储工业数据。

下一步是给数据补上语境，让它可读、可从中获得洞察。语境包括设备信息、计量单位、状态码。补上语境之后，操作人员就能通过配置指标（比如整体设备效率，Overall Equipment Efficiency，OEE）从设备数据中推导业务指标。SiteWise 会使用语境和给定的指标公式，按固定周期从工业设备的原始数据算出指标。在 AWS IoT SiteWise 控制台里，你通过定义资产模型（asset model）来添加语境、指定指标（以及中间的数据变换 transform）。资产模型只需配置一次，这份配置（语境、变换、指标）随后会自动套用到由该模型创建的所有资产上。默认情况下，AWS IoT SiteWise 在云端处理数据、计算变换与指标；不过你也可以通过资产模型上的边缘配置选项，轻松把数据处理搬到本地。

> 💡 **译注**：为什么「asset model」这件事值得单独强调？因为工业数据本身只有一串时间戳加数值，`{ts: 1620000000, value: 74.2}` 这样的东西既不知道是哪个设备的、也不知道单位是什么、更不知道正常范围。asset model 的作用就是把这层语义固定下来：属性（attribute）是相对静态的元数据，测量值（measurement）是流式上报的原始读数，变换（transform）是逐点的表达式计算，指标（metric）是按时间窗聚合的统计量。四者分开定义的好处是「一次配置、多资产复用」——同型号的十台泵共用一个模型，改公式只改一处。也正是这层结构，让「哪些属性在边缘算、哪些上云」能按属性粒度做选择，而不是整台设备一刀切。

数据采集和处理好之后，客户通常希望近乎实时地把这些数据和指标分享给运维技师与厂长，好让他们在问题出现时立刻行动。AWS IoT SiteWise 提供了两种在云端或边缘可视化和监控数据的方式——AWS IoT SiteWise Monitor 或 Grafana。

用 SiteWise Monitor 特性，你可以在 AWS IoT SiteWise 控制台里搭建看板。想看的属性拖拽一下就能可视化，不需要写代码，也不需要开发工作量。这些看板在 AWS 云上的 AWS IoT SiteWise 控制台里配置，但也可以在本地查看。连通性时断时续期间，本地看板依然可用。这种简化的搭建体验让运维岗位的人也能自己动手，不必依赖 IT 同事来创建门户和可视化，从而更有生产力。

第二种可视化和监控数据的方式是用 Grafana 看板。Grafana 提供了一套灵活的、基于插件的方式来对接你的所有数据，原生支持多种可视化，覆盖各类使用场景。通过 [Grafana Live](/docs/grafana/latest/live/?pg=how-to-use-aws-iot-sitewise-edge-and-grafana-to-collect-and-monitor-industrial-data-on-premises&plcmt=in-text) 提供的内建流式能力，对实时应用来说是个额外的好处。在边缘自管理一个 Grafana 实例，还能对用户管理、升级和维护拥有细粒度的控制权。你可以用 Grafana 的 AWS IoT SiteWise 插件连上 AWS IoT SiteWise，在 Grafana 看板里查看 AWS 中存储的资产与数据。用 Grafana 监控 AWS IoT SiteWise 数据还有一个额外好处：可以把所有数据——来自 AWS IoT SiteWise 的、来自其他 AWS 来源的，以及来自 ERP 这类第三方来源的——放进同一块看板。举例来说，你可以在同一块看板里同时看到设备状态（来自 AWS IoT SiteWise 数据）和当前工单列表（来自 ERP 系统）。对操作人员来说，这让从分散在多个数据存储里的数据中获得洞察变得简单了。

随着 AWS IoT SiteWise for Grafana 插件这次更新，你可以把 Grafana 看板直接连到 SiteWise Edge 软件，访问存储在本地（on-premises）的资产数据。这样你就能用 Grafana 的实时监控看板来可视化和监控工业数据了。

{{< figure src="/images/posts/grafana/741-how-to-use-aws-iot-sitewise-edge-and-grafana-to-collect-and-monitor-industrial-data-on-premises/01-edge-topology.svg"
    caption="SiteWise Edge 的本地数据链路：网关从 OPC-UA 服务器采集，资产模型负责补语境与算指标，Grafana 以 Edge 区域接入本地网关。" >}}

## 如何在本地用 SiteWise 与 Grafana 监控数据

只需四步，你就能用 AWS IoT SiteWise 和 Grafana 监控工业数据。

1. **配置并安装网关。** 你可以在 AWS IoT SiteWise 控制台里配置网关，然后把它安装到工业计算机上。网关可以连到你的本地服务器（例如 OPA-UA 服务器）来采集数据。

2. **创建资产模型与资产。** 下一步是在 AWS IoT SiteWise 里用资产模型（asset model）和资产（asset）为你的设备建一个虚拟表示。你可以在 AWS IoT SiteWise 控制台里构建模型，并关联属性（attribute）、测量值（measurement）、变换（transform）和指标（metric）。模型建好之后，把资产加到模型下。资产模型的所有属性都会套用到资产上。然后你就可以把资产与网关上采集到的数据映射起来，开始处理。

   *（原文此处配有一张资产模型配置的界面截图。）*

   *（原文此处配有一张资产配置的界面截图。）*

3. **为边缘做配置。** 资产模型与资产建好之后，有三种方式配置模型以在边缘处理数据。

   1. 计算所有属性，并把所有数据留在云端。
   2. 计算所有属性，并把所有数据留在边缘。
   3. 混合搭配。选择哪些属性发送到云端、哪些留在边缘。

   *（原文此处配有一张在资产模型上配置边缘处理的界面截图。）*

4. **创建监控门户。** 数据在云端和边缘采集并处理完成之后，就可以用 AWS IoT SiteWise 插件在 Grafana 里可视化。在 Grafana 里以 AWS IoT SiteWise 插件新增一个数据源，就能连到装在工业计算机上的 SiteWise Edge 软件。填入本地网关凭据，把 region 选为 "Edge"，并为本地网关加上 SSL 证书。Grafana 连上本地网关之后，就可以搭建看板来可视化 AWS IoT SiteWise 数据和设备属性了。

   *（原文此处配有一张在 Grafana 中做数据可视化的界面截图。）*

{{< figure src="/images/posts/grafana/741-how-to-use-aws-iot-sitewise-edge-and-grafana-to-collect-and-monitor-industrial-data-on-premises/02-edge-vs-cloud.svg"
    caption="同一份资产模型可以只在云上算，也可以把变换与指标下推到边缘；三种模式的区别在于算力和数据分别落在哪一侧。" >}}

到这里就全部完成了。你可以[在这里](https://play.grafana.org/d/avzwehmz/demo-wind-farm?orgId=1)看到一块用 AWS IoT SiteWise 在 Grafana 中监控风电场的实时演示看板。

对工业客户来说，数字化旅程并不止于采集、处理和监控工业数据。借助 API 和连接器，客户可以把数据路由到任意 AWS 服务。SiteWise Edge 软件充当通往其他所有 AWS 云服务的网关。例如，客户可以配置该软件把数据路由到 Amazon S3 里的数据湖，把工业数据长期保存下来。他们也可以用 Amazon QuickSight 生成报表、搭建看板来查看历史数据与趋势。客户还可以把数据路由到 Amazon SageMaker 上跑机器学习模型，用于检测趋势、优化流程、减少停机。此外，他们能用 AWS IoT SiteWise API 与其他第三方工具（如维护系统或 ERP 系统）集成。

想了解更多或开始使用，请访问 [AWS IoT SiteWise 网站](https://aws.amazon.com/iot-sitewise/)。

---

## 总结

- **边缘支持补上的是「断网可用」**：在此之前，Grafana 只能查 AWS 云上的 SiteWise 数据；接入本地网关后，厂区网络抖动不再等于监控中断。
- **四步流程的关键在第 3 步**：网关和资产模型是准备工作，真正决定成本与可用性的是「哪些属性在边缘算、哪些上云」的配置。全边缘延迟最低但本地算力要够，混合模式最灵活但配置最费心。
- **asset model 是复用的基本单位**：context、transform、metric 定义在模型上，所有由它创建的 asset 继承同一套语义。改公式改模型即可，不要逐台资产改。
- **适用边界**：SiteWise Edge 只能装在跑 Linux 的网关设备或工业计算机上，且只在提供 AWS IoT SiteWise 的区域可用。别指望把它装到 Windows 工控机上。
- **容易踩的坑**：Grafana 侧接入时要把 region 选成 "Edge" 并配好本地网关的 SSL 证书，这一步漏了会表现为连不上而不是查不到数据；另外文中把 OPC-UA 写成了 "OPA-UA"，实为笔误。
- 一句话：这套组合的价值不在于「又一个看板」，而在于把工业数据的采集、语义化和计算沉到厂内，让监控不再依赖公网。

