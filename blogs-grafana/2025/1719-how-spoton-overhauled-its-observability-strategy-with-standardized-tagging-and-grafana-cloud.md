# SpotOn 如何用标准化标签与 Grafana Cloud 全面改造其可观测性策略

> 原文标题：How SpotOn overhauled its observability strategy with standardized tagging and Grafana Cloud
> 原文链接：https://grafana.com/blog/how-spoton-overhauled-its-observability-strategy-with-standardized-tagging-and-grafana-cloud/
> 发布日期：2025-04-12

---


## 核心要点

- "实施时我们有 1,800 多个仓库，我们要求每一个 GitHub 仓库都提供这个 catalog info 元数据文件，"White 说
- 1. 产品/服务（Products/services）：客户购买并使用的产品与服务
- 2. 域/团队（Domain/teams）：产品与工程团队内的员工分组
- 3. 系统/组件（System/components）：被构建、托管并部署的工程资产
- 在使用 Grafana Cloud 之前，团队有 870 多条告警且归属不清

## 导读

很多工程师都会同意：迁移到一个新的可观测性平台可能是项大工程。但它同时也是绝佳机会，让你退后一步、重新审视那些驱动可观测性策略的基础实践——并由此收获重大收益。（全文分 3 个小节展开。）

---

SpotOn 就是这样的例子。这家餐厅 POS 系统与商业软件提供商最近从四个各自为政的可观测性工具迁移出来，整合到 Grafana Cloud 上。作为该项目的一部分，工程团队实施了一套标准化标签分类法（tagging taxonomy），它与 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 一起帮他们简化了告警与事故响应、降低了成本，并向关键干系人提供了数据驱动的洞察。

"归根结底，在我们看来，可观测性团队的目标是为组织提供有用的数据，以便做出高质量决策，"SpotOn 工程经理 Sai Soundararajan 今年早些时候在旧金山湾区的 [ObservabilityCON on the Road](https://grafana.com/events/observabilitycon-on-the-road/2025/san-francisco-bay-area/how-standardized-tagging-in-grafana-cloud-transformed-spoton-observability-approach/?pg=blog&plcmt=body-txt) 上说。

继续读下去，了解更多关于 SpotOn 迁移历程的细节，也可以观看下方点播视频中的完整 ObservabilityCON on the Road 演讲。

## 穿透复杂性：SpotOn 为何需要改变

SpotOn 的产品与技术格局多样且相当复杂，从你常在餐厅见到的手持 POS 与厨房显示系统，到支撑在线点单与忠诚度计划的后端服务。

公司内部不同团队负责不同的产品与技术领域，所以一旦出了问题，很难知道该找谁要答案、要解决方案。很多情况下，工程团队干脆退回到用 [git-blame 工具](https://git-scm.com/docs/git-blame)来判断谁最后修改了某个文件。

"我们最大的挑战之一就是搞清楚谁拥有某个服务，"SpotOn 工程 VP Jeremy White 解释说。"这在紧急情况下不太妙。我们需要一种能稳定得到正确答案的方式，而不只是找到一个几年前写过那个系统的人。"

第二个大挑战是：对于从日志到数据库，究竟是哪些底层资源在支撑各个产品或服务，缺乏清晰度。

"我们发现很多团队并不熟悉自己的系统由哪些资源、哪些不同部件构成，"White 说。"他们主要关注代码，未必理解所有其它一起协作的部分。"

面对这些挑战，团队知道是时候改变了。"我们的目标是让'我们如何组织所有系统、这些系统与组件属于谁'这件事具备一定透明度，"White 说。

## 打标签：SpotOn 标准化标签分类法概览

团队发现，解决方案是迁离多个可观测性工具、整合到 Grafana Cloud，并在此过程中在基础设施与应用环境中建立一套健壮且标准化的标签体系。

从最高层看，他们的分类法围绕三部分构建：

1. **产品/服务（Products/services）**：客户购买并使用的产品与服务。
2. **域/团队（Domain/teams）**：产品与工程团队内的员工分组。
3. **系统/组件（System/components）**：被构建、托管并部署的工程资产。包括软件组件（如微服务）、基础设施资源（如数据库）与 API。

借助 [Backstage](https://backstage.io/)——一个用于构建开发者门户的开源框架——工程团队开始实施这套标签体系。他们把"在 GitHub 仓库中定义 `catalog-info.yaml` 文件以声明域"设为了硬性要求。

"实施时我们有 1,800 多个仓库，我们要求每一个 GitHub 仓库都提供这个 catalog info 元数据文件，"White 说。"在那个文件里我们定义了很多东西，但关键部分是我们要声明 domain。这意味着我们从域的角度知道谁拥有那个仓库，于是就知道他们的负责人是谁，需要更多信息时就能继续往下追。"

一旦这些标签被应用到基础设施层，它们就成为 Grafana Cloud 可以直接抓取的 Prometheus label。

要在应用层应用标签，工程团队拥抱了 [OpenTelemetry](https://opentelemetry.io/) 作为标准化手段，并为开发者提供了自定义 SDK。

"要把这套标准化技术延伸到应用层……我们的答案是双管齐下，"Soundararajan 说。"OpenTelemetry 是基础，然后我们为开发者提供自定义 SDK，这从集中式可观测性的角度看至关重要，因为你可以把它当作加速公司内 OpenTelemetry 采用的抓手。"

通过使用零代码插桩（zero-code instrumentation），团队显著降低了开发者给应用插桩的"认知负担"，让他们转而专注于业务遥测与指标。此外，借助 [Grafana Cloud Application Observability](https://grafana.com/products/cloud/application-observability/?pg=blog&plcmt=body-txt)——一个用于监控应用并最小化 MTTR 的开箱即用方案——他们可以快速轻松地实时跟踪应用性能。

"我们跨四种语言的所有 SDK 都注入了同一套标签，比如 service name、service version 与 deployment environment，"Soundararajan 说。"而对任何开发者来说，真正促使他们开始做应用可观测性插桩的激励在于：如果你用 Grafana Cloud，那么一旦你给应用插桩并在集群里部署，就会开箱得到一个 RED 指标 dashboard。"

![](https://grafana.com/media/blog/2025/04/spoton/spoton-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

最后，工程团队希望把这种标准化延伸到遥测 pipeline，以避免出现缺失标签或标签不一致。团队指出，幸好用 [Grafana Alloy](https://grafana.com/docs/alloy/latest/?pg=blog&plcmt=body-txt) 作为可编程遥测 pipeline，这块相当直接。本质上，pipeline 接收任意原始或非结构化数据，让它经过处理层做抽取、转换与标准化，然后在到达 Grafana Cloud 之前应用标签。

"借助 Grafana Alloy 的服务发现，我们取用 pod 的 domain 与 sub-domain 标签，并把它们用于所有信号，"Soundararajan 说。"所以你的所有信号——指标、Trace 与日志——都会有同一套标签。"

## 成果：更快的排障、成本节省与可观测性文化转变

迁移到 Grafana Cloud 并实施标准化标签体系之后，SpotOn 看到了多项收益，从简化排障到一场远远超出工程团队本身的可观测性文化转变。

### 用于更快排障的"基础性" dashboard

现在问题出现时，工程团队不再需要靠 git-blame 的游戏来寻找干系人与答案。

取而代之，他们依赖"基础性"（foundational）Grafana Cloud dashboard，按业务域（例如 guests 或 payments）快速轻松地过滤。因为标签一致，团队不必为每个服务单独做 dashboard；每个人看到的都是同一份带标签的数据，让跨团队排障更快更容易。

![](https://grafana.com/media/blog/2025/04/spoton/spoton-2.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

"既然我们已经解决了'给来源打标签'的问题，那之后要做的事就是整合并按域创建 dashboard。现在你可以按业务域过滤，而不必操心技术细节，"Soundararajan 说，并补充道："你能从一个单一上下文里获得所有基础设施部件的鸟瞰视图。"

### 成本优化

迁移之前，SpotOn 工程团队还因为缺少"哪个团队负责哪个项目或资源"的可见性，在成本分摊上挣扎。结果，每月成本超支很常见。

"我们不得不像寻宝一样，试图搞清楚哪个团队开了某个特性、多加了日志、或多加了指标，"White 说。"非常困难。"

现在，团队能轻松找出高资源利用率的来源，并围绕 AWS 资源的合理规格（right-sizing）做出明智决策——这一改变已在年度成本上带来数百万美元的节省。

"这快速推进了我们之前很多[成本]讨论，那时候我们往往会撞墙、得不出结论，"White 说。

### 简化告警

通过使用 [Grafana Cloud IRM](https://grafana.com/products/cloud/irm/?pg=blog&plcmt=body-txt)，并利用资源标签与 label 作为告警系统背后的路由智能，SpotOn 工程团队还能显著简化告警。

在使用 Grafana Cloud 之前，团队有 870 多条告警且归属不清。那些告警常常被路由给错误的团队成员（甚至前员工），而告警疲劳与噪音也在妨碍事故响应。现在，他们把基础设施即代码（infrastructure as code）的原则应用到告警管理上，并受益于集中式告警策略、一致的标签与团队级定制。

"Grafana 让从 dashboard 创建告警变得极其简单，"Soundararajan 说。"告警一触发，所有告警实例都会带上 domain 与 subdomain 信息，而这些实际上是作为通知策略通过代码配置好的。"

结果是，事故响应现在是有序的，而不是混乱的。

"不用再试着一次把所有人都拉进来，"White 说。"我们现在可以聚焦，只把与特定问题真正相关的团队拉进来。"

### 一场"重大"的文化转变

总体而言，迁移到 Grafana Cloud——配合新的标准化标签实践——帮 SpotOn 工程团队更专注于业务成果，并向团队之外的干系人提供强大、数据驱动的洞察。

"因为有了那些基础性 dashboard，我们不再要求工程师去创建包含 CPU、内存之类内容的 dashboard。那些[技术细节]已经被内置了，"White 解释说。"我们得以转向关注真正重要的指标，因为 dashboard 应该是在讲故事，"White 说，并补充："现在产品与销售团队可以看这些 dashboard，快速回答'什么在起作用、什么没起作用'这类问题。"

最终，SpotOn 如今把可观测性视为一项"团队运动"。

"就像一场 powwow，每个人都参与发言，每个人也都有回报可得，"Soundararajan 说。"对我们来说，关键在于研发团队、基础设施团队的支持，以及让 Grafana 成为这同一个团队的一部分。"

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。*[*立即免费注册！*](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

下图示意 SpotOn 的三层标签体系如何从仓库一路流到 dashboard：

```
  ① 定义与归属层                    ② 采集与注入层                ③ 消费层
 ┌────────────────────────┐     ┌──────────────────────────┐   ┌──────────────────┐
 │ Backstage catalog-info │     │ 基础设施：               │   │ 基础性 dashboard │
 │  .yaml（1,800+ 仓库）  │     │  标签 → Prometheus label │   │  按 domain 过滤  │
 │  domain 必填           │     │                          │   │                  │
 └───────────┬────────────┘     │ 应用：                   │   │ · 鸟瞰全部基础设施│
             │                  │  OTel 零代码插桩         │   │ · 免写 CPU/内存  │
             │ domain/team      │  + 自定义 SDK（4 语言）  │   │   panel          │
             ▼                  │  → service.name /        │   │                  │
   ┌──────────────────┐         │    service.version /     │   │ 告警：           │
   │ 谁拥有这个仓库？ │         │    deployment.environment│   │  IRM 按域路由    │
   └──────────────────┘         │                          │   │  （870+ → 有序） │
                                │ 管道：Grafana Alloy      │   └──────────────────┘
                                │  取 pod 的 domain/sub-   │
                                │  domain label，统一打   │
                                │  到 metrics/traces/logs  │
                                └──────────────────────────┘
```

> 💡 **译注**：这套做法的核心可归纳为"**标签即契约**"——先在组织层（Backstage catalog）确定 domain 归属，再让这个归属通过 OpenTelemetry Resource 属性与 Alloy 的标签注入，一致地出现在 metrics/traces/logs 三种信号上。只有当同一组 key（`service.name`、`deployment.environment`、domain）在三种信号里语义完全一致时，后端才能做信号关联与统一路由；否则你在 dashboard 上的过滤条件只能覆盖一部分数据。

> 💡 **译注**：文中的 **RED 指标** 指 Rate（请求速率）、Errors（错误数）、Duration（延迟分布）。它是面向请求/服务的三个黄金指标，与面向资源的 USE（Utilization/Saturation/Errors）相对。Grafana Cloud Application Observability 在应用完成 OTel 插桩后自动生成 RED dashboard，这也是文中说的"插桩即得 dashboard"激励的来源。

---

## 总结

**关键结论**

- "实施时我们有 1,800 多个仓库，我们要求每一个 GitHub 仓库都提供这个 catalog info 元数据文件，"White 说
- 1. 产品/服务（Products/services）：客户购买并使用的产品与服务
- 2. 域/团队（Domain/teams）：产品与工程团队内的员工分组

**行文脉络**

- 穿透复杂性：SpotOn 为何需要改变
- 打标签：SpotOn 标准化标签分类法概览
- 成果：更快的排障、成本节省与可观测性文化转变

*（本段由正文结构与核心要点自动整理。）*
