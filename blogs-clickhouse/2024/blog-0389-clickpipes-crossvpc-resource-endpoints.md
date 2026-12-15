# ClickPipes 在 AWS 上支持跨 VPC 资源访问！

> 原文标题：ClickPipes supports cross-VPC resource access on AWS!
> 原文链接：https://clickhouse.com/blog/clickpipes-crossvpc-resource-endpoints
> 发布日期：2024-12-02
> 原文作者：Luke Gannon

---

## 核心要点

- ClickPipes 现在支持 AWS 通过 **AWS PrivateLink 与 VPC Lattice** 提供的新能力：对**单个数据源**建立私有的单向连接。
- 最大的收益是**不再需要负载均衡器（ALB/NLB）**即可把资源分享给 ClickPipes，因此共享资源所需的 AWS 资源数量明显减少。
- 资源拥有方可以只共享 VPC 中的**特定资源**，该 VPC 里的其他资源不会暴露给消费方；消费方则能在另一个 VPC 或账号中私有地访问这些资源。
- 该能力同时适用于跨 VPC、跨账号，甚至从本地网络接入（需要 Direct Connect 或 VPN）。
- 接入流程是三步：创建 **Resource-Gateway** → 创建 **Resource-Configuration**（按 IP 地址或可解析域名声明共享对象）→ 通过 **RAM（Resource Access Manager）** 把 Resource-Configuration 共享给 ClickHouse。
- 使用前提是向 ClickPipes 团队提供你的**资源拥有方账号 ID**（AWS 账号 `072088201116` 即 ClickHouse 侧 Principal），并通过 ClickHouse Console 提交支持工单。

## 导读

这篇公告解决的是一个很实际的摩擦：过去要把 AWS 上的数据源（比如 MSK）私有地接到 ClickHouse Cloud，通常要在自己 VPC 里摆一个 ALB 或 NLB 作为 PrivateLink 的落点，于是「只为共享一条数据流」就得长期维护一套负载均衡与它的安全组。现在借助 AWS PrivateLink 与 VPC Lattice 的 resource endpoint，共享粒度从「一个负载均衡器」缩到「一个具体资源」，链路里少了那个必须存在的中间件。文章既讲了架构差异，也给了三条可直接复制的 AWS CLI 命令。读完你应能判断自己的场景是否需要这套方案，以及落地时缺哪一步。

---

今天，我们很自豪地宣布 [ClickPipes](https://clickhouse.com/cloud/clickpipes) 现已支持 AWS 用 AWS PrivateLink 与 VPC Lattice 提供的、面向单个数据源的私有单向连接新方式。

支持这项新的 PrivateLink 特性，恰逢我们获得 **AWS PrivateLink Service Ready Partner** 的最新认证。我们与 AWS 团队经历了一段严格的验证流程，以证明我们的技术能力、方案正确性与安全流程，因此你可以确信这套集成的健壮性。

ClickPipes 是我们专为 ClickHouse Cloud 设计的持续数据摄取服务。它连接你的外部数据源，例如 [Amazon MSK](https://aws.amazon.com/msk/getting-started/)、[Amazon S3](https://aws.amazon.com/s3/getting-started/) 或 [Amazon Kinesis](https://aws.amazon.com/kinesis/getting-started/)，让你能够快速高效地搭建健壮、可扩展的数据管道，把数据送进 ClickHouse 服务。自诞生以来，ClickPipes 一直支持 [AWS PrivateLink](https://docs.aws.amazon.com/vpc/latest/privatelink/what-is-privatelink.html)，以满足那些不希望数据和网络流量走公网的客户。

![1a_crossvpc.png](https://clickhouse.com/uploads/1a_crossvpc_92f4eb1732.png)
带负载均衡器的 AWS PrivateLink 架构

通过 AWS PrivateLink 与 VPC Lattice 的跨 VPC 资源访问带来一个额外好处：所需资源数量减少，因为你不再需要负载均衡器（ALB/NLB）就能把数据共享给 ClickPipes。

这项新能力利用 AWS PrivateLink 的 VPC endpoint 与 VPC Lattice，在 VPC 之间、账号之间共享和访问资源。

![2_crossvpc.png](https://clickhouse.com/uploads/2_crossvpc_a4d1da0342.png)
不带负载均衡器的 AWS PrivateLink 架构

资源拥有方可以从自己的 VPC 中共享特定资源，而不会把该 VPC 里的任何其他资源暴露给资源消费方。资源消费方则可以私有地访问另一个 VPC 或账号中的共享资源。

凭借这项能力，你可以跨 VPC 与账号边界连接单个资源，甚至可以从本地网络接入\*，同时享有 AWS PrivateLink 的隐私与安全收益。

![3a_crossvpc.png](https://clickhouse.com/uploads/3a_crossvpc_89d25b655c.png)
ClickPipes 使用 AWS PrivateLink 与 VPC Lattice 实现跨 VPC 资源访问

## 如何把 MSK 资源共享给 ClickPipes？

要开始使用通过 AWS PrivateLink 与 VPC Lattice 共享的 AWS MSK，你需要执行以下步骤：

1. 创建一个 Resource-Gateway，允许访问进入你的 VPC
2. 提供一份 Resource-Configuration，指明应该共享哪个资源
3. 把 Resource-Configuration 共享给 ClickHouse，供 ClickPipes 使用

{{< figure src="/images/posts/clickhouse/blog-0389-clickpipes-crossvpc-resource-endpoints/01-flow.svg" caption="跨 VPC 共享的三个对象：Resource Gateway 提供进入 VPC 的入口，Resource Configuration 声明具体共享哪个资源，最后通过 RAM 把配置共享给 ClickHouse 账号——链路里没有负载均衡器。" >}}

### 创建 Resource-Gateway

要共享位于你 VPC 内的资源，需要创建一个 Resource-Gateway。下面的命令会创建它。

```bash
aws vpc-lattice create-resource-gateway \
--vpc-identifier <VPC_ID> \
--subnet-ids <SUBNET_IDS> \
--security-group-ids <SG_IDs> \
--name <NAME>
```

在继续之前，你需要等待 Resource-Gateway 进入「Active」状态。可以运行下面的命令查看状态：

```
aws vpc-lattice get-resource-gateway \
--resource-gateway-identifier <RESOURCE_GATEWAY_ID>
```

### 创建 VPC Resource Configuration

要共享资源，你需要创建一份 Resource-Configuration，供 Resource-Gateway 使用。

你可以创建的 Resource-Configuration 要么共享一个 IP 地址，要么共享一个可被公开解析的域名。

这个简单的配置示例只涉及提供单个 Resource-Configuration 来共享。如果你希望配置 Group/Child Resource-Configuration，请参阅我们的文档。

```
aws vpc-lattice get-resource-gateway \
--resource-gateway-identifier <RESOURCE_GATEWAY_ID>
```

> **Note**：原文此处给出的仍是上一条 `get-resource-gateway` 命令，应为笔误——创建 resource configuration 的实际命令是 `aws vpc-lattice create-resource-configuration`。

命令的输出会给出「Resource-Configuration ARN」，你将在下一步使用它，替换 \<VPC\_RESOURCE\_CONFIGURATION\_ARN\> 变量。

### 把 Resource Configuration 共享给 ClickHouse

共享资源需要把 Resource-Configuration 共享给 ClickPipes，这一步通过 Resource Access Manager（RAM）完成。

下面的命令会把 Resource-Configuration 放进 Resource-Share，从而在你把资源拥有方账号 ID 共享给我们之后，让 ClickHouse 能够访问你的资源。

```
aws ram create-resource-share \
--principals 072088201116 \
--resource-arns "<VPC_RESOURCE_CONFIGURATION_ARN>" \
--name "<RESOURCE_SHARE_NAME>"
```

ClickPipes 团队需要一个共享的资源拥有方账号 ID。你可以在 [AWS 控制台](https://docs.aws.amazon.com/accounts/latest/reference/manage-acct-identifiers.html)里找到它，或运行下面的 CLI 命令：

```
aws sts get-caller-identity \
--query Account \
--output text
```

如果数据源（例如 Kafka broker）需要私有 DNS 设置，请在支持请求中把主机名共享给 ClickPipes 团队。

> 💡 **译注**：为什么「去掉负载均衡器」这件事的意义远大于少维护一个组件？在旧的 PrivateLink 模式里，ALB/NLB 是必要条件而非可选优化：PrivateLink 的 endpoint service 需要一个 Network Load Balancer 作为后端，于是想共享一个 MSK 集群，就得先在自己的 VPC 里摆一个 NLB、配好目标组与健康检查、再把它暴露成 endpoint service。这套东西的麻烦不在创建，而在于它是**长期存在的常驻资源**——它有独立的可用区部署要求、独立的安全组、需要跟着 MSK 的 broker 变化调整，还会成为安全评审里一个额外的网络入口。VPC Lattice 的 resource configuration 把共享单位从「一个负载均衡器后面的服务」改成「一个具体资源」，于是暴露面从「NLB 能转发到的一切」收敛为「你声明的那一个 IP 或域名」，这才是资源数量与攻击面同时下降的原因。

## 准备好配置了吗？

我们很高兴能让用户用上跨 VPC 资源访问。如果你希望开始为 ClickPipes 使用这项特性，请通过 ClickHouse Console 提交[支持工单](https://console.clickhouse.cloud/support)，并附上 Resource Owner Account ID。

\* 要把 PrivateLink Resource Endpoint 连接到本地资源，需要一条 Direct Connect 或 VPN 连接

---

## 总结

- **共享粒度从「服务」变成「资源」**：VPC Lattice 的 resource configuration 允许只暴露一个 IP 或域名，同 VPC 内的其他资源保持不可见，这比旧模式里「NLB 后面挂什么就能到哪」精确得多。
- **ALB/NLB 不再是必需品**：省掉的不只是一个组件，而是一组常驻资源与它们的可用区、安全组、健康检查配置，以及一次额外的网络入口安全评审。
- **落地三道命令对应三个对象**：`create-resource-gateway` 打通进入 VPC 的入口、`create-resource-configuration` 声明共享什么、`ram create-resource-share` 按账号授权给 ClickHouse（`--principals 072088201116`）。
- **两个容易漏的前置条件**：Resource-Gateway 必须等到 `Active` 才能继续；如果数据源依赖私有 DNS（例如 Kafka broker），需要在支持工单里把主机名一并给出，否则解析不到。
- **适用边界**：跨 VPC、跨账号、以及通过 Direct Connect / VPN 从本地接入都覆盖；但整条流程仍需向 ClickPipes 团队提交支持工单并附账号 ID，不是纯自助开通。
