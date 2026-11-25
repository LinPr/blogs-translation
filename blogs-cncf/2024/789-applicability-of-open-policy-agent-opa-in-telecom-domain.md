# Open Policy Agent（OPA）在电信领域的适用性

> 原文标题：Applicability of Open Policy Agent (OPA) in telecom domain
> 原文链接：https://www.cncf.io/blog/2024/04/08/applicability-of-open-policy-agent-opa-in-telecom-domain/
> 发布日期：2024-04-08
> 原文作者：Rakesh Girija Ramesan Nair、Sherni Liz Samuel（Infosys Limited）

---

## 核心要点

- 电信领域的策略触点集中在四处：**安全、编排、数据、集成**，每一处都要求策略能跨多云、多厂商、多域执行，而不是写死在某个系统里。
- OPA 的价值不在「能写规则」，而在**把策略从应用代码里解耦**：同一套 Rego 可以在校验、变换、关联、编排四个完全不同的场景中复用。
- 文中的 EVTF（抽取—校验—变换框架）用 **OPA + Rego** 同时承担数据校验和数据变换：前者做类型/完整性/范围检查，后者做字段映射、重命名、富化。
- COPE（关联与编排策略引擎）把 AIOPS 发现的异常模式沉淀为关联策略，运行时由 OPA 求值后驱动各域编排器，实现主动式保障。
- 落地形态上，OPA 从不直接暴露给上层系统：前面永远包一层**自定义微服务**做 façade，把电信域的网络复杂度挡在这层里。
- Rego 的语法接近自然语言，上手门槛明显低于 Drools 这类传统规则引擎，领域专家可以低代码地自助配规则。

## 导读

电信运营商（CSP）正在把基础设施、运维和服务一起推向云原生，但「策略」这件事在多厂商、异构的网络技术生态里格外难做：安全基线要跨集群执行，业务开通要跨域编排，数据质量要在入库前校验，集成契约要在接口处验证。这篇来自 Infosys 的成员文章先梳理电信域的四类策略触点，再介绍 CNCF 毕业项目 OPA 的四个关键特性，最后用两个真实落地案例把抽象讲实——一个是网络数据仓库前面的 EVTF，一个是 AIOPS 背后的 COPE。读完你会看到 OPA 在电信场景里的真实形态：**引擎很小，外面那层自定义微服务才是工程量的所在**。

---

## 摘要

*本文梳理电信领域中与策略相关的关键关注点和挑战，说明如何用 Open Policy Agent（OPA）——云原生计算基金会（CNCF）全景图中的毕业项目——来应对这些问题。文中还给出了用 OPA 解决类似问题的实际案例，以及在实践过程中的一些关键观察。*

## 引言

数字化转型一直是电信运营商的重点方向，它推动着每一家通信服务提供商（CSP）去现代化自己的基础设施、运维和服务，以满足多厂商、异构网络技术生态不断演进的需求。这场数字化转型的一个基本面就是「转向云原生」。已经踏上这条路的原始设备制造商（OEM）、电信运营商和服务提供商，都指出了许多需要作为协作活动来共同应对的挑战和实际问题。

CNCF 及其关联项目在把电信行业的关键参与者聚到一起、支撑这个云原生生态的建设方面，起着关键作用。CSP 正在走向云原生架构，因此对 OEM 的期望自然是提供符合云原生原则的解决方案。从基础设施的角度看，Kubernetes 处于核心位置，是承载所有网络工作负载和应用的事实运行时环境。

在这场全面的转型中，有多个触点需要强制执行策略与规则。我们的策略是：先点出电信领域的关键触点，再借助 CNCF 项目 Open Policy Agent 加速实现过程，从而缩短上市时间。

### 电信中的策略驱动区

本节讨论电信领域中策略与规则发挥关键作用的几个重要方面。

- **安全**

  如前所述，随着网络走向数字化、更加云原生，安全变得至关重要。安全横跨所有层次，覆盖基础设施、集群、开发和负载。互联网安全中心（Center for Internet Security）、美国国家标准与技术研究院（NIST）等行业组织，已经发布了清单、指南和对策，用于在电信技术栈中安全地配置和落地云原生原则。

- **编排**

  部署工作负载（网络功能、应用等）会涉及多个系统，例如域管理器、网元管理系统和域编排系统。同样地，要交付一个端到端的客户服务或任何 B2B 服务，就需要跨网络域、跨多厂商设备和功能去驱动配置。策略驱动的编排是跨各层实现完全按需、动态编排的关键。

- **数据**

  全球的电信运营商都在采用新技术来支撑转型。尤其是人工智能（AI）被用来改善服务、提升客户体验、创造更多收入。要在这样一个数据驱动的世界里胜出，电信提供商正努力利用数据分析，并建立数据存储，收集跨域、跨设备的多种数据（结构化、半结构化、非结构化等）。而要实现更好的分析洞察、更高的生产效率（自愈）这类期望结果，一个主要挑战就是数据质量。

- **集成**

  在任何大型转型项目中，简化各系统之间的集成都是根本。Tele Management Forum（TMForum）、欧洲电信标准化协会（ETSI）等标准组织，正在尽最大努力标准化网络环境中的各类接口。目标是避免任何形式的厂商锁定，并以标准化的方式暴露和消费数据。网络即服务（NaaS）正在兴起，它为网络提供了必要的敏捷性，从而释放更多收入来源和用例。而验证任何集成中涉及的契约约定，是一项非常重要的需求。

## Open Policy Agent（OPA）简介

Open Policy Agent（OPA）是一个开源、通用的策略引擎，帮助用户在整个技术栈的各个部分编写、管理和执行策略。OPA 提供一种名为 Rego 的高层声明式语言，用来定义治理系统/应用的规则。

OPA 的关键特性如下：

**通用性**：OPA 可以看作一个 policy-as-code 工具，提供跨多个应用/云网络等强制执行策略的灵活性。它的用途从简单的数据校验、API 鉴权，一直到基于晋升策略的云原生部署。

**可复用性**：在 OPA 中一次性定义的通用策略可以在多个平台上复用和执行，从而减少重复。这不仅节省开发时间、减少错误，还能在平台或基础设施扩容时简化策略维护。

**高性能的策略决策**：在某些用例中，OPA 具备并行化策略求值的能力，从而在处理庞大复杂的数据集和策略时优化性能。

**简化的策略管理**：OPA 把策略逻辑与应用代码解耦，使策略管理更容易、更高效。以 OPA 为核心在整个基础设施和技术栈中定义和维护策略，可以实现统一的策略管理。

> 💡 **译注**：OPA 之所以在电信场景成立，靠的是「决策与执行分离」这个结构：OPA 只回答「这个输入允不允许」，具体动作（拒绝请求、丢弃数据、下发配置）由调用方执行。正因如此，同一份 Rego 才能同时用在 API 网关的准入校验和批处理的数据质量检查上——调用方变了，决策逻辑不用变。

### 在电信领域使用 OPA 的实际案例

#### 案例一：面向网络的抽取、校验与变换框架

连续数据的质量决定了数据存储的价值能否被释放，而这又反过来帮助从网络数据中榨取最大收益。它让电信运营商能够运行高级分析，交付实时洞察和 ML 驱动的预测。

下图是我们在一个由 OPA 驱动的网络数据存储前搭建的抽取、校验与变换框架（EVTF）。

{{< figure src="/images/posts/cncf/789-applicability-of-open-policy-agent-opa-in-telecom-domain/01-evtf-pipeline.svg"
    caption="EVTF 的六个阶段：采集层把多协议数据推入消息总线，校验与变换两步都调用 OPA 执行 Rego 策略，合规数据落 Raw Store，变换后落 Transformed Store，最后由供数层组装成产品模型。" >}}

该框架的整体流程如下：

1. 数据采集层使用各种协议（例如 SNMP——简单网络管理协议、gNMI——gRPC 网络管理接口等）连接跨域的各种网络数据源（例如网络管理系统、网元管理系统、实际设备等），采集各类网络数据（例如清单、拓扑、告警、遥测），然后推送到消息总线供下游消费。

2. 数据随后被消费，并通过若干校验阶段——这些阶段按设备类型、域和厂商来配置。抽取、校验与变换框架（EVTF）利用 OPA 来执行 Rego 中定义的策略。

用 OPA 可以定义的部分校验规则包括：

- **数据类型检查**：确保数据符合预期类型（例如端口号必须是整数，IP 地址必须是字符串）。
- **完整性检查**：确保数据中没有缺失值，也没有丢记录。
- **范围检查**：校验数据落在特定区间内（例如合法的 IP 地址范围）。
- **自定义校验规则**：用 Rego 函数实现更复杂的校验逻辑。

我们还开发了一个自定义微服务，作为处理所有电信特定用例/场景的抽象层。它充当任何编排系统与 OPA 交互的门面。该服务包含一批定制 API（附 Swagger 文档），用于驱动网络设备模型的校验和变换。下面是一个校验 REST API 端点的示例，它接收四个参数：

- **Domain**：标识数据来自哪个网络区域
- **Device Type**：指明产生数据的设备类型（例如路由器、交换机、防火墙）
- **Vendor**：提供原始设备制造商的信息
- **Input Message**：真正要校验的数据载荷

每条校验规则都借助 OPA 开箱即用的 API 配置在 OPA 中。下面是一个执行数据类型校验的 Rego 策略示例：

```rego
package telecom.datatypestringcheck

import data.deviceheaders
import future.keywords.if
import future.keywords.in

default datatypestringcheck := false

datatype_string_check[message] {
    datafields := deviceheaders
    headers := input
    some key, value in headers
    key in datafields
    not is_string(value)
    message := sprintf("The input value is not a string for the column header %v", [key])
}

datatypestringcheck if {
    count(datatype_string_check) == 0
}
```

在这个例子里，`datatype_string_check` 这条 Rego 规则检查输入值是否符合约定好的数据类型。该 Rego 策略用于生成结果，并可为出错场景配置自定义消息。Rego 提供了导入外部数据文件的灵活性。上面这条 Rego 策略就引用了外部文件中的可配置数据，例如 `data.deviceheaders`。

这个框架的核心思路是采用低代码方式并与 OPA 对齐，让领域专家能以极小的技术依赖自行配置所需规则。

3. 校验成功后，数据被持久化到 raw store。不合法数据会通知到相应的源系统，并被隔离在 error store 中留档。

4. 变换脚本从 raw store 拉取已校验/已做数据质量检查的数据。

5. 在变换组件中，底层同样是 OPA 的 EVTF 再次被用来定义各类变换规则，把原始数据转换成通用建模格式。下面列出其中一部分变换规则：

- **数据映射**：把网络特定的数据格式转换成对齐某个行业标准的通用数据模型。
- **字段重命名**：重命名字段，使其与通用模型保持一致。
- **数据富化**：根据预定义规则或外部来源补充额外信息。

这里同样采用第 2 步详述的类似做法，展示了基于 OPA 的 EVTF 的灵活性：一套方案解决两个不同领域的问题。

例如，上面那条 Rego 策略展示了一个基于源与目标的简单变换映射逻辑。在这个例子里，设备类型是源，要映射到的数据模型类型是目标。实际的映射关系配置在外部 `data.json` 文件中，再导入 Rego 策略。

```rego
package telecom.dataformatmapping

allow[result] = mappings {
    input.device == "device1"
    input.model == "model1"
    mappings := data.device1_model1_data_mapping[_]
    result := device1_model1_data_mapping
}

allow[result] = mappings {
    input.device == "device2"
    input.model == "model2"
    mappings := data.device2_model2_data_mapping[_]
    result := device2_model2_data_mapping
}

allow[result] = mappings {
    input.device == "device3"
    input.model == "model3"
    mappings := data.device3_model3_data_mapping[_]
    result := device3_model3_data_mapping
}
```

6. 对齐通用数据模型的变换后数据被推送到 Transformed Store。

7. 数据服务层从 Transformed Store 拉取变换后的数据，按各类用例组装成产品模型，提供给不同的消费者。

#### 案例二：面向网络的关联与编排策略引擎

网络保障（Network Assurance）对电信运营商至关重要，它确保网络对最终客户的可用性。编排则帮助电信运营商更轻松地推出新产品，获得更好的上市时间。保障与编排相辅相成，共同支撑自治网络。

下图展示了人工智能运维（AIOPS）平台如何与各网络域编排器和系统集成，其间由 OPA 驱动的关联与编排策略引擎（COPE）承担策略职责。

{{< figure src="/images/posts/cncf/789-applicability-of-open-policy-agent-opa-in-telecom-domain/02-cope-loop.svg"
    caption="COPE 的闭环：AIOPS 平台用 AI/ML 挖出网络异常与模式，运维管理员审核后沉淀为关联策略，写入 COPE 供运行时求值，进而驱动各域编排器主动处置问题。" >}}

AIOPS 平台利用自身的 AI/ML 能力挖掘网络异常和模式。这些结果由运维管理员评审，进行新增、修改和批准，然后作为关联策略存储起来。随后这些策略被更新到 COPE，供运行时使用，以主动解决网络问题。

由 OPA 驱动的关联与编排策略引擎（COPE）带有一个自定义服务，作为任何对接应用的中介。所有网络层面的复杂性都在这层微服务中处理，而引擎本身仍然是 OPA。

下面是一个用于配置基于利用率的关联策略的 Rego 策略示例：

当网络利用率带宽超过设定阈值时配置一个动作。可以定义 Rego 策略，指明判定网络入向与出向流量是否超过阈值的条件。

```rego
package telecom.bandwidth_utilisation

import data.threshold
import future.keywords.if
import future.keywords.in

input_utilization[message] {
    input.in_bps > threshold.in_bps
    message := sprintf("Input utilization exceeds threshold!, Current: %v, Threshold: %v", [input.in_bps, threshold.in_bps])
}

output_utilization[message] {
    input.out_bps > threshold.out_bps
    message := sprintf("Output utilization exceeds threshold!, Current: %v, Threshold: %v", [input.out_bps, threshold.out_bps])
}
```

在上面的例子里，我们有两个函数 `input_utilization` 和 `output_utilization`。阈值可以通过 Spark Streaming 动态计算并配置。自定义微服务层利用这些信息对数据做富化，并针对已定义的 Rego 策略做校验。

下面是用于关联告警模式的 OPA 策略示例：

```rego
package telecom.alarmpattern

import data.alarmpattern
import future.keywords.if
import future.keywords.in

default check_alarm_pattern_result := false

check_alarm_pattern[message] {
    inputdata := input[_]
    some key, value in data.alarmpattern[_]
    some key1, value1 in inputdata
    key == key1
    value == value1
    message := sprintf("Alarm pattern present %v:%v", [key, value])
}

check_alarm_pattern_result if {
    count1 := count(alarmpattern)
    count(check_alarm_pattern) == count1
}
```

在上面的例子里，这条 Rego 策略检查一个输入告警数组，并用预先配置的告警模式数组来验证该告警集合。告警模式通过 AI/ML 识别，或基于经验配置，用于主动式保障。

## 结论

OPA 提供了一个很好的起点，并具备执行基于规则和策略的检查所需的灵活性。如上文示例所述，OPA 有大量开箱即用（OTB）能力，只需少量定制即可应用于覆盖电信技术栈各个角落的多个用例。OPA 可以作为任何规则或策略驱动解决方案的骨干。

开箱即用

- OPA 暴露带 CRUD 操作的 REST API 端点。
- OPA 的 Rego 策略用接近自然语言的方式书写，因此相比 Drools 等其他规则引擎能更快上手。未来的任何增强或实现都不需要特定的技能储备。

定制

- 借助 OPA，只需少量增强就能实现配置驱动的解决方案思路。这有助于消除对 IT/人员的依赖，从而支持自助服务并改善响应时间。

Rego playground 这类工具有助于我们随时随地开发和测试 Rego 策略。除此之外，OPA 还有一个广泛而活跃的社区，用起来很省心。

OPA 在电信领域有广泛的适用性。用 OPA 去探索、应用并改造你的网络环境吧。

## 参考资料

|  |  |
| --- | --- |
| **OPA 官方文档** | <https://www.openpolicyagent.org/docs/latest/policy-language/> |
| **Rego Playground** | <https://play.openpolicyagent.org/> |
| **GitHub 社区讨论** | <https://github.com/open-policy-agent/community/discussions> |
| **GitHub OPA Issue / 功能需求** | <https://github.com/open-policy-agent/opa/issues> |

---

## 总结

- **先找触点，再选工具**：电信域的四个策略触点（安全、编排、数据、集成）都有明确的「判定点」和「执行点」，OPA 只负责前者。判断一个场景该不该用 OPA，看的是「这条规则会不会被多个系统复用、是否需要领域专家自己改」。
- **EVTF 是「一条链路、两次求值」**：同一套 OPA + Rego 在入库前做校验，在变换时做映射，两个阶段共用同一个微服务门面。这样新增一家厂商，改的是外部 `data.json` 和几条 Rego 规则，不是改代码。
- **COPE 把「人审」留在回路里**：AIOPS 挖出的模式不会自动变成策略，必须经运维管理员审核、批准后才入库。这是自治网络落地时的现实约束——策略错误的影响面比告警漏报更大。
- **自定义微服务不是冗余**：文章反复强调「所有网络层面的复杂性都在这层微服务中处理，而引擎本身仍然是 OPA」。把域语义（设备类型、厂商、域）翻译成 OPA 能吃的 JSON 输入，比在 Rego 里堆逻辑更可维护。
- **适用边界**：OPA 擅长无状态、输入输出清晰的判定；它不负责状态管理、重试、限流，也不负责把决策下发到设备。这些仍要由编排器和采集层承担。
