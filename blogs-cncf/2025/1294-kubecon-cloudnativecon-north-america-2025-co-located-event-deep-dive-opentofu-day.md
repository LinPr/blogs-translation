# KubeCon + CloudNativeCon 北美 2025 同场活动深度解析：OpenTofu Day

> 原文标题：KubeCon + CloudNativeCon North America 2025 Co-Located Event Deep Dive: OpenTofu Day
> 原文链接：https://www.cncf.io/blog/2025/09/12/kubecon-cloudnativecon-north-america-2025-co-located-event-deep-dive-opentofu-day/
> 发布日期：2025-09-12

---

## 核心要点

- OpenTofu Day 定位为「和同行聊实务」的场合：讨论基础设施与平台工程实践、交流最佳实践，甚至现场招聘与求职。
- OpenTofu 是 Hashicorp® Terraform™ 的开源延续；这个活动首届于 **2024 年** 在巴黎 KubeCon 举办。
- 议程假设听众已有 OpenTofu / Terraform / 其他 IaC 经验——不强制，但具备经验才能把收益拿满。
- 最适合人群：DevOps 工程师、平台工程师、基础设施负责人，尤其是计划在 **2026 年** 从 Terraform 迁移出来的团队。
- 今年的重点是「社区接下来往哪走」与「生产环境实战经验」，而非项目早期如何起步。
- 全天结构：项目进展与核心团队新增成员 → 开发者现场 panel → 社区成员分享生产经验与教训。

## 导读

这是 OpenTofu Day 的参会指南，作者是本届主席。文章虽然简短，但回答了三个实际问题：这个活动适合谁（有 IaC 经验、可能正在评估迁移的人）、讲什么（项目进展、路线方向、生产经验）、以及该做什么准备（真的用过 OpenTofu，最好规划过迁移并带着问题来）。对正在权衡 Terraform 与 OpenTofu 的团队来说，末尾那段对社区的致谢反而透露了更重要的信息：项目背后已经有可观的企业与个人贡献者基础。

---

[OpenTofu Day](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/opentofu-day/?ajs_aid=b4cbcea8-db3a-48a5-b9ca-81b8469a1e6a) 是与 OpenTofu 社区建立联系的最佳场合。它是一个和其他基础设施或平台工程师聊实务的绝佳场所：交换故事、讨论最佳实践，甚至可能招到人或者被招走。OpenTofu 是 Hashicorp® Terraform™ 的开源延续。这类活动的第一届于 2024 年在巴黎 KubeCon 举办，那是一个极好的起点！

## 谁最适合参加这个活动？

OpenTofu Day 的日程是建立在「听众已有 OpenTofu、Terraform 或其他基础设施即代码经验」这一假设之上的。这不是参会的硬性要求，但具备经验无疑能帮你把活动收益拿得更充分。

因此，它最适合 DevOps 工程师、平台工程师与基础设施负责人，尤其是那些计划在 2026 年从 Terraform 迁移的团队。

## 今年有什么新的、不一样的地方？

今年我们较少讲项目当初如何起步，更多讲社区接下来有什么可期待，以及分享社区在生产中使用该项目的经验。

## 这一天会是什么样？

活动以项目进展总结开场——包括新特性、项目增长、核心团队的新增成员。随后由开发者以现场 panel 的形式展开，最后是社区成员分享他们使用该项目的经验与教训。

## 需要提前做功课吗？

最好的准备是你已经下载并使用过 OpenTofu；更进一步，如果你是从 Terraform 迁移过来的。其次，如果参会者已经开始规划迁移，并带着相关问题来，那就更好了。

## 感谢社区！

衷心感谢 [Env0](http://env0.com)、[Gruntwork](http://gruntwork.io)、[Harness](http://harness.io)、[Scalr](http://scalr.com)、[Spacelift](http://spacelift.io)，以及超过 180 位向项目提交过代码的个人和超过 1,000 位贡献过想法、投票与评论的社区成员。

> 💡 **译注**：OpenTofu 的出现在于 Terraform 2023 年从 MPL 切换到 BUSL 许可证——BUSL 不是 OSI 认可的开源许可证，对商业使用设限。OpenTofu 因此以 MPL 2.0 分叉并交给 Linux Foundation 托管，这也是为什么文中强调它是「开源延续」而非「另一个 Terraform」。对企业的实际影响是：迁移的动因往往不是功能差异，而是合规与许可风险，所以 OpenTofu Day 的议程才会把「2026 年迁移」这条人群画像单列出来。

## 总结

- **这是一个实务型活动，不是产品发布会。** 从议程结构看，项目进展只占开场，主体是开发者 panel 与社区生产经验分享。
- **参会门槛是「用过」，不是「听过」。** 官方明确说日程假设你有 IaC 经验，并且建议最好已经规划过迁移、带着问题来。
- **迁移时间点被明确指向 2026 年。** 这是本文最具体的一条信息——如果你所在组织正在评估 Terraform 许可变更的影响，这个时间窗值得对齐。
- **社区规模可作为成熟度参考。** 180+ 代码贡献者、1,000+ 想法与投票贡献者，加上 Env0、Gruntwork、Harness、Scalr、Spacelift 这批厂商支持，说明生态已不是实验阶段。
- 一句话：把它当成一次「迁移前的尽调机会」比当成一场会议更有价值。
