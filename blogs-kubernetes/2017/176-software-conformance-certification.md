# Kubernetes 软件认证计划登场

> 原文标题：Introducing Software Certification for Kubernetes
> 原文链接：https://kubernetes.io/blog/2017/10/software-conformance-certification/
> 发布日期：2017-10-19
> 原文作者：William Denniss（Google）

---

## 核心要点

- CNCF 与 Kubernetes 社区宣布 Certified Kubernetes Conformance Program 进入 beta，已登记的 Kubernetes 平台与发行版超过 60 个。
- 认证解决的是「可移植性承诺」：用户看到 Certified Kubernetes 标识，就能相信这套产品具备一致的公共功能子集，ISV 也能相信自己的软件在客户环境里行为符合预期。
- 认证与 Kubernetes 版本绑定，每个版本随特性增删而更新认证要求；变更归属由 SIG Architecture 把控，测试机制由 Testing SIG 负责，流程与政策由 Conformance Working Group 制定。
- 产品必须每年针对当前版本或上一版本做一次再认证（recertification），否则失去认证资格，以此保证标识背后是「最新特性」而不只是「当年合规」。
- beta 期间通过认证的厂商，会在当年晚些时候 GA 的发布公告中被列出；认证产品可在营销材料上使用带版本信息的 Certified Kubernetes 标志。

## 导读

这是一则计划公告，但背后是 Kubernetes 生态一个绕不开的问题：当 60 多个厂商都声称自己「支持 Kubernetes」时，用户怎么判断哪个是真兼容、哪个只是借了个名字？答案是把它变成可审计的合同——跑同一套 conformance 测试，把结果提交给 CNCF 审核，然后才有权使用标识。文章篇幅很短，但把三件事讲清楚了：认证保的是什么（一致的公共功能子集）、谁来管（三个社区组织的分工）、怎么维持有效（每年再认证）。读完你能知道 2017 年这个计划处在什么阶段，以及为什么「版本化认证」比「一次性认证」重要。

---

过去三年里，Kubernetes® 被一个活跃而多元的厂商社区广泛采用。事实上，目前已知的 Kubernetes 平台与发行版已经超过 [60](https://docs.google.com/spreadsheets/d/1LxSqBzjOxfGx3cmtZ4EbB_BGCxT_wlxW_xgHVVa23es/edit#gid=0) 个。从一开始，Kubernetes 的目标之一就是一致性与可移植性。

为了更好地服务这个目标，今天 Kubernetes 社区与 Cloud Native Computing Foundation®（CNCF®）宣布 beta 版 Certified Kubernetes Conformance Program 开放。Kubernetes 一致性认证计划让用户在使用 Certified Kubernetes™ 产品时能有信心——他们可以依赖一套高水平的公共功能。认证也让独立软件供应商（ISV）有信心：只要客户用的是 Certified Kubernetes 产品，他们的软件就会按预期运行。

CNCF 与 Kubernetes 社区邀请所有厂商[运行一致性测试套件](https://github.com/cncf/k8s-conformance/blob/master/instructions.md)，并提交一致性测试结果，交由 CNCF 审核与认证。当该计划在今年晚些时候升为 GA（generally available）时，所有在 beta 期间获得认证的厂商都会出现在发布公告中。

和 Kubernetes 本身一样，一致性认证是一个不断演进的计划，由社区贡献者管理。认证与 Kubernetes 版本同步演进：随着特性增加与架构变化，认证要求会随每个 Kubernetes 版本更新。Kubernetes 社区通过 [SIG Architecture](https://github.com/kubernetes/community/tree/master/sig-architecture) 控制变更、审视「Certified Kubernetes」到底意味着什么。[Testing SIG](https://github.com/kubernetes/community/tree/master/sig-testing) 负责一致性测试的机制，而 [Conformance Working Group](https://github.com/cncf/k8s-conformance) 负责制定认证计划的流程与政策。

一旦计划进入 GA，获得认证的产品就可以在营销材料上自豪地展示新的 Certified Kubernetes 标志，并带上样式化的版本信息。认证产品还可以利用 CNCF 为持续保持认证有效的 Certified Kubernetes 提供商新采用的组合商标规则。

产品必须每年针对当前或上一个 Kubernetes 版本完成一次再认证，才能保持认证状态。这样一来，当你在某个产品上看到 Certified Kubernetes™ 标识时，你得到的不仅是经过验证的一致性，还包含了社区最新的特性与改进。

> 💡 **译注**：为什么强调「每年再认证」，而不是一次通过终身有效？因为 Kubernetes 的 API 在 2017 年仍在快速演进（`extensions/v1beta1` 到 `apps/v1` 这类迁移持续了好几年），一次性的认证很快会变成「历史上曾经兼容」。把认证有效期压到一个版本窗口内，等于强制厂商跟上主线：用户看到的标识因此隐含了「这个产品跟得上最近一到两个版本」的信息。这也是为什么认证是「版本化的」而不是「产品化的」——同一个产品在不同版本上需要分别证明自己。

关于 Certified Kubernetes Conformance Program 的更多信息，以及如何让你的产品加入不断增长的 Certified Kubernetes 提供商清单，请访问 <https://github.com/cncf/k8s-conformance>。

*“Cloud Native Computing Foundation”、“CNCF”和“Kubernetes”是 The Linux Foundation 在美国及其他国家的注册商标。“Certified Kubernetes”及 Certified Kubernetes 设计是 The Linux Foundation 在美国及其他国家的商标。*

---

## 总结

1. **认证保的不是「全部功能」，而是「公共子集」**。它承诺的是各发行版之间那部分必须一致的行为，附加能力（厂商自己的控制台、网络插件、存储方案）不在承诺范围内。
2. **三方分工值得记住**。SIG Architecture 管「标准是什么」，Testing SIG 管「怎么测」，Conformance Working Group 管「谁来审核、政策怎么定」——标准、工具、治理分开，是这类跨厂商计划的常见形态。
3. **对 ISV 的意义大于对终端用户**。用户看到标识知道「不会被奇怪的定制坑到」，而软件厂商靠它省掉了「每个客户环境都要重新验证一遍」的成本。
4. **有效期是这套计划的关键设计**。年度再认证把「曾经合规」变成「持续合规」，也把厂商的升级节奏和认证状态绑在了一起。
5. **2017 年 10 月的时间点**：这是 beta，GA 要等到当年晚些时候；beta 期通过认证的厂商会被写进 GA 的发布公告，这也是厂商抢早鸟的动力。
