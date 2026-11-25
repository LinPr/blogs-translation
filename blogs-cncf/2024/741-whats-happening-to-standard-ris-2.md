# 标准 RI 到底怎么了？

> 原文标题：What's happening to standard RIs?
> 原文链接：https://www.cncf.io/blog/2024/03/04/whats-happening-to-standard-ris-2/
> 发布日期：2024-03-04

---

## 核心要点

- AWS 更新服务条款：自 2024 年 1 月 15 日起，通过 EDP、Volume Discount 等企业折扣计划购入的折扣 RI 不得在 EC2 RI Marketplace 转售，除非事先获得批准。
- 过渡窗口：2023 年 10 月 1 日之前购入的折扣 RI，仍可在 2024 年 1 月 15 日前挂单出售。
- 无 AWS 折扣计划的账户不受影响，标准 SRI 的买卖规则照旧。
- 受影响账户的应对思路是按负载波动性分配三种工具：稳定部分用 Savings Plans（折扣可达 72%）、动态部分用 1 年/3 年 Convertible RI、短期峰值可捡市场上的高折扣 SRI。
- Volume Discount 的门槛是单笔 RI 采购超过 50 万美元；EDP 通常面向年支出达数十万美元量级的组织。

## 导读

AWS 在 2024 年 1 月悄悄关上了一扇门：企业折扣计划下买到的 Reserved Instance 不能再拿到二级市场转卖。对大量靠 RI Marketplace 调节容量与成本的组织来说，这意味着原本「买多了就卖掉」的缓冲垫消失了。这篇文章把条款变更讲清楚，然后按「大负载 / 小负载 / 周期波动负载」三种情形给出替代组合：Savings Plans、Convertible RI、以及剩余期限较短的标准 SRI 各管一段。读完你能判断自己是否受影响，以及该把预算挪到哪一类承诺上。

---

就 AWS 折扣计划而言，各家组织的管理方式差别极大。

标准预留实例（Standard Reserved Instance，SRI）常被忽视，但细看之下其实很有价值。它提供的折扣更深，这一点一直是最明显的吸引力；虽然很多人被它的刚性劝退，但能在二级市场上买卖，又给了它额外的吸引力。

然而最近 AWS 圈子里有很多关于 SRI 是否还能继续使用、以及能否继续在二级 EC2 RI Marketplace 上交易的讨论。不少人怀疑 SRI 的黄金时代是否已经结束，我想借这个机会摆一些事实，尽量消解周围的困惑与担忧。幸运的是，Zesty 有能力带客户穿过这片复杂而晦暗的水域，落到更坚实的地面上。不过这部分留到后面再说，先讲清楚发生了什么。

## 折扣 RI 的限制

根据 AWS [最近对服务条款的更新](https://aws.amazon.com/service-terms/)，账户持有人不能再在 EC2 RI Marketplace 上出售折扣 SRI。所谓折扣 SRI，是指在与 AWS 签订企业协议（例如 Enterprise Discount Plan，EDP，或 Volume Discount）之下购买的 SRI。

什么是 EDP？在 AWS 上年支出达数十万美元量级的组织，通常有资格获得企业级折扣，即 EDP。Volume Discount 同样存在，一旦你从 AWS 采购的 Reserved Instance 超过 50 万美元即会授予。折扣 RI 通常可以在 CUR（Cost and Usage Report）中以独立的行项识别出来。

AWS 客户如今无法在未经事先批准的情况下，把任何折扣 RI 卖到二级市场。过去几个月里，EDP 持有者收到了 AWS 的通知邮件：

> "We have identified that you may have listed or sold EC2 Reserved Instances ("RIs") that received a discount (RI Volume Discount or others) on the Amazon EC2 Reserved Instance Marketplace. AWS does not permit the resale of RIs obtained through a discount program under Section 5.5 of our AWS Service Terms and so, starting January 15, 2024, AWS may block all sales of discounted RIs on the RI Marketplace. However, as a sign of goodwill, until January 15, 2024, we will allow you to list discounted RIs on EC2 RI Marketplace, as long as such discounted RIs were bought before 1-Oct-2023."

作为折扣管理市场的领先者，Zesty 的研发与客户成功团队已经为每个客户定义了应对这次变更的最佳路径。

> 💡 **译注**：为什么 AWS 要堵这条口子？EDP/Volume Discount 本质上是「用量承诺换单价」的批发协议，折扣是绑定在你这个账户的规模上的；而 RI Marketplace 是个公开的零售二级市场。允许折扣 RI 转售，等于让批发价流进零售市场，AWS 既失去了对最终成交价格的控制，也会让折扣谈判失去意义。条款里写的 "Section 5.5" 就是那个禁止转售折扣价资源的条款——这次只是开始真正执行它。对用户的实际影响是：折扣 RI 从「可交易资产」退化成了「不可转让的承诺」，账面上那部分「残值」不再是流动性。

## 那么你该怎么办？SRI 的替代方案

对没有任何 AWS 折扣计划的人来说，没什么可担心的，一切照旧。而对持有 AWS 折扣计划的人来说，怎么走取决于应用的用量行为，以及工作负载随时间的波动程度。我们来看三种主要情形：

### 大负载

考虑混用 [AWS Savings Plans](https://zesty.co/blog/what-are-aws-savings-plans/)（SP）与 1 年期、3 年期 [Convertible Reserved Instance](https://zesty.co/blog/how-to-minimize-the-risk-of-aws-ec2-discount-plans-and-maximize-savings/)（CRI），既省钱又保持灵活。SP 最高能给出 72% 的折扣，非常适合工作中稳定、可预测的那部分，比如为了日常运行常驻一批 `m6.2xlarge` 实例。这样你的成本能持续保持在低位。

另一方面，CRI 非常适合工作负载中更动态的部分。它们可调整，允许变更实例类型与区域，这对不断演进的需求是至关重要的考量。此外与 SP 不同，CRI 还允许你调整每日使用费率，从而在不产生额外成本的前提下上下伸缩计算资源——代价是一定程度的复杂度。

你可能还需要保留一部分剩余期限不超过 12 个月的新一代 EC2 实例 SRI。这些适合用在用量高于常规水平、但相对稳定的负载上。

简而言之：用量相对稳定的部分用 SP 与 SRI，灵活、波动更大的部分用 CRI。

### 小负载

如果你的 AWS 账单低于 EDP 门槛，那么继续持有 SRI、继续享受更大折扣以及 RI Marketplace 带来的灵活性，可能仍然符合你的利益。

我建议保留 SRI，再搭配一部分 CRI 或 SP 来覆盖主要负载；对于规模较小且稳定、又没有关联其他折扣的任务，SRI 依然能带来很好的节省。

### 周期性或波动性负载

对于会周期性起落的实例，搞清楚 AWS 各类折扣计划的正确配比极其重要。Savings Plans 能给你大额折扣，但有个陷阱——你承诺的是每小时固定的美元金额，即使需求变了也不退。于是在低谷期，你可能会付得比实际需要更多。

反过来，CRI 可能给你所需的灵活性，可以调整每日使用费率来匹配变化的工作负载，这对那些不可预测的任务周期再合适不过。偶尔，充分利用市场上出现的高折扣短期 SRI 也符合你的利益：条款合适的话，你可以只买覆盖负载峰值期的那段 SRI，就能拿到大幅折扣。

聪明的混搭意味着：用 Savings Plans 拿到稳定的节省，用 SRI 拿到更深的节省，但工作负载的主体保持灵活、预算友好地由 CRI 承担。这非常适合应对应用那些不可预测的需求起伏。

下图把三种工具的取舍放在一起对照。

{{< figure src="/images/posts/cncf/741-whats-happening-to-standard-ris-2/01-selection.svg"
    caption="三种承诺工具的分工：SP 买的是「每小时基线」，SRI 买的是「最深的折扣但失去流动性」，CRI 买的是「可变更的弹性」，实际方案通常是三者的组合。" >}}

## 灵活性在于混搭

在 Zesty，我们的承诺不止于提供折扣，我们还努力帮客户找出最适合其负载环境的那套折扣组合。联系我们获取支持，让你在管理这些 AWS 折扣计划变更时能做出有把握的决策。

---

## 总结

- **变更的实质**：AWS 不是取消 SRI，而是禁止「折扣 RI」（EDP / Volume Discount 下购入者）转售，标准 SRI 及无折扣计划的账户不受影响。
- **判断自己是否受影响**：看 CUR 里是否存在独立的折扣行项；Volume Discount 门槛为 50 万美元 RI 采购额，EDP 面向年支出数十万美元级组织。
- **替代组合按波动性拆分**：稳定负载用 SP（最高 72% 折扣）+ 剩余期限 ≤12 个月的标准 SRI；动态负载用 CRI；峰值期可买市场上的短期高折扣 SRI。
- **SP 的硬伤是承诺制**：按小时承诺固定美元额，低谷期会为闲置承诺付费，因此不适合波动负载的主体。
- **CRI 的代价是复杂度**：可换实例类型与区域、可调每日费率，但操作与容量规划的心智负担明显高于 SRI。
- 一句话概括：转售通道关闭后，RI 从「可交易资产」变成了「不可转让的承诺」，选型逻辑必须从「买多了能卖」转向「按波动性分层承诺」。
