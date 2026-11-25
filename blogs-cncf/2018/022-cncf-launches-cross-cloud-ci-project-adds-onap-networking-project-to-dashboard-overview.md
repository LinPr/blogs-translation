# CNCF 启动 Cross-Cloud CI 项目，并把 ONAP 网络项目加入 Dashboard 总览

> 原文标题：CNCF launches Cross-Cloud CI Project & Adds ONAP networking project to dashboard overview
> 原文链接：https://www.cncf.io/blog/2018/03/27/cncf-launches-cross-cloud-ci-project-adds-onap-networking-project-to-dashboard-overview/
> 发布日期：2018-03-27
> 原文作者：Sarah Conway

---

## 核心要点

- [CNCF CI 工作组](https://github.com/cncf/wg-ci)的 Cross-cloud CI 项目目标很具体：保证 CNCF 生态里的项目在**所有**云厂商上都能集成、测试、部署，为此发布了遵循 Apache License 2.0、每日发布结果的 [CI Dashboard v1.3.0](https://github.com/crosscloudci/crosscloudci/wiki/Release-Notes:-Dashboard-1.1.0)。
- 该项目由三块组成：跨云测试系统、状态仓库服务器、dashboard；其中测试系统又分 build / cross-cloud / cross-project 三个组件，对 stable 与 head 两条线上的每次提交持续验证互操作性，测试结果由状态仓库收集、dashboard 呈现。
- 团队以大约每月一个的速度往 [dashboard](https://cncf.ci/#/) 里加 CNCF 项目，每个项目同时显示最新 release 与最新开发版（head）的状态；v1.3.0 首次纳入 Linux Foundation 的 ONAP 项目。
- ONAP（Open Network Automation Platform）用 Kubernetes 获得「跑在任何公有云、私有云、混合云上」的能力，其定位是实时、策略驱动的物理/虚拟网络功能编排与自动化。
- 支撑方与规模：ONAP 由 Amdocs、AT&T、Bell、中国移动、中国电信、Cisco、Ericsson、Cloudify、Huawei、IBM、Intel、Jio、Nokia、Orange、Tech Mahindra、Verizon、VMware、Vodafone、ZTE 等支持，覆盖全球近 60% 的移动用户；Vodafone 在 MWC 上称相比 VM，容器带来约 40% 的资源使用率改善。
- 项目由 CNCF 委托 Vulk Coop 团队设计、构建、维护与部署；CNCF 参加洛杉矶 ONS 的目的是把关注点从企业市场扩展到网络行业。

## 导读

这是两条同日的消息被并在一篇里：一条是工程侧的 Cross-cloud CI 上到 v1.3.0 并首次纳入 ONAP，另一条是市场侧的 ONS 演示——用 Kubernetes 让电信级编排平台 ONAP 跑在任意云上。它们共同的论点是「可移植性需要被持续验证，而不是被声明」：CI 系统每天对每个项目的 stable 与 head 提交跨云跑一遍，dashboard 把结果摊开；而 ONAP 就是这条验证链上最难啃的一块骨头，因为它背后是全球运营商的核心网。读完你能理解 cross-cloud 测试的三个组件各自负责什么、ONAP 为什么需要 Kubernetes，以及为什么 2018 年 CNCF 要专门去 ONS 讲这件事。

---

***CNCF 本周在 Open Networking Summit 上演示 Kubernetes 让 ONAP 能跑在任何公有云、私有云或混合云上***

为了确保 CNCF 项目能在所有云厂商上工作，[CNCF CI 工作组](https://github.com/cncf/wg-ci)一直在推进 Cross-cloud CI 项目，在 CNCF 生态内完成项目的集成、测试与部署。该小组最近发布了 [CI Dashboard v1.3.0](https://github.com/crosscloudci/crosscloudci/wiki/Release-Notes:-Dashboard-1.1.0)，采用 Apache License 2.0 许可，每日发布结果。

Cross-Cloud CI 团队一直以大约每月一个的速度往 [dashboard](https://cncf.ci/#/) 里添加 CNCF 项目。dashboard 同时展示最新 release 与最新开发版本（即 head）的状态。最新版本首次纳入了 Linux Foundation 的 Open Network Automation Platform（ONAP）项目，可在 [https://cncf.ci](https://cncf.ci/) 查看。

*CNCF 与来自 Vulk Coop 的团队签约，由后者设计、构建、维护与部署这个跨云项目。*

下图示意一条测试结果从构建产物到 dashboard 的完整链路：

{{< figure src="/images/posts/cncf/022-cncf-launches-cross-cloud-ci-project-adds-onap-networking-project-to-dashboard-overview/01-flow.svg" caption="跨云测试系统分 build、cross-cloud、cross-project 三个组件：build 复用项目原有 CI 的产物或重新生成，cross-cloud 把产物部署到各云厂商，cross-project 验证项目之间的互操作，结果统一进状态仓库，再由 dashboard 每日发布。" >}}

Cross-cloud CI 项目由一套跨云测试系统、一个状态仓库服务器和一个 dashboard 组成。跨云测试系统有三个组件（build、cross-cloud、cross-project），对所有支持的云厂商，持续验证每个 CNCF 项目在 stable 与 head 上每次提交的互操作性。该测试系统可以复用项目自选 CI 系统已有的产物，也可以生成新的构建产物。状态仓库服务器收集测试结果，dashboard 把它们展示出来。想更好地理解项目的由来与至今的工作，可阅读这份更新过的 [High-Level Overview README](https://github.com/crosscloudci/crosscloudci/blob/master/README.md)。

> 💡 **译注**：这里说的「cross-project 测试」是最容易被忽略、也最有价值的一层。单项目自己的 CI 只能证明「我编译通过、我的单测过了」，证明不了「我和别的 CNCF 项目装在一起还能工作」——比如把 Prometheus 和某个 CNCF 网络项目部署在同一个集群里，CRD 命名、RBAC、端口、镜像版本都可能打架。cross-project 组件就是把这些组合固定成矩阵、每天跑一遍。它之所以要区分 stable 与 head 两条线，是因为「最新 release 之间能共存」只保证用户今天能装，「head 之间能共存」才提前暴露上游的不兼容改动——后者是给维护者看的预警，前者才是给用户看的承诺。

**CNCF 与 ONAP 本周在洛杉矶的 Open Networking Summit 上**

Kubernetes 正被用来让 ONAP 能跑在任何公有云、私有云或混合云上。Kubernetes 让 ONAP 这个实时、策略驱动的物理与虚拟网络功能编排自动化平台，能够无缝部署到所有这些环境中。

今天在洛杉矶 [Open Networking Summit](https://events.linuxfoundation.org/events/open-networking-summit-north-america-2018/program/schedule/) 的开场主题演讲将[演示并测试 ONAP 1.1.1 与 1.9.4 Kubernetes](https://events.linuxfoundation.org/events/open-networking-summit-north-america-2018/program/lfn-booth-demos/) 跨多个公有云与裸金属的部署。这也会在 ONS 的 CNCF 展台上演示。

ONAP 得到众多全球最大服务提供商与技术领导者的支持，包括 Amdocs、AT&T、Bell、中国移动、中国电信、Cisco、Ericsson、Cloudify、Huawei、IBM、Intel、Jio、Nokia、Orange、Tech Mahindra、Verizon、VMware、Vodafone 和 ZTE；它把全球运营商与厂商聚在一起，让最终用户能够自动化、设计、编排与管理服务及虚拟功能。ONAP 覆盖全球近 60% 的移动用户。

[Comcast](https://www.youtube.com/watch?v=7g4da6-JXfE) 与 [AT&T 等公司正在使用 Kubernetes](https://www.sdxcentral.com/articles/news/kubernetes-to-power-atts-next-gen-aic/2017/11/)，而 Vodafone 在上个月的 MWC 上表示，相比虚拟机（VM），采用容器带来约 [40% 的资源使用率改善](https://www.sdxcentral.com/articles/news/vodafone-finds-containers-drastically-more-efficient-than-vms/2018/03/)。

「容器化的承诺就是能部署到任何公有云、私有云或混合云。CNCF 持续看到从 VM 到容器的迁移，我们的架构支撑这一迁移，」CNCF 执行董事 Dan Kohn 说。「CNCF 本周在洛杉矶参加 ONS，是为了把关注点从企业市场扩展到网络行业。我们在 ONS 的 CNCF 演示将向运营商说明，Kubernetes 与 ONAP 是网络虚拟化未来的关键。」

想了解更多，请务必参加 5 月 2 日至 4 日哥本哈根 [KubeCon + CloudNativeCon Europe](https://events.linuxfoundation.org/events/kubecon-cloudnativecon-europe-2018/?utm_source=kubecon-speaker&utm_medium=twitter&utm_campaign=cnckeu18&utm_content=email) 上的「Intro to Cross-cloud CI」与「Deep Dive for Cross-cloud CI」。

参与方式：

- 加入 CNCF CI 工作组：<https://github.com/cncf/wg-ci>
- 订阅 CNCF CI 公共邮件列表：<https://lists.cncf.io/g/cncf-ci-public>
- 在 CI Public Discussion Group 发帖：[cncf-ci-public@lists.cncf.io](mailto:cncf-ci-public@lists.cncf.io)
- 在 GitHub 上提交 issue：<https://github.com/crosscloudci/cross-cloud/issues>

## 总结

- 这篇的真正技术含量不在 ONAP 演示，而在 cross-cloud 测试系统的三组件划分：build 管「产物从哪来」，cross-cloud 管「部署到哪些云」，cross-project 管「装在一起是否互操作」——三者任一环节缺失，可移植性就只是口头承诺。
- 「stable + head 双线」的设计意图要分清：stable 是对用户的兼容性承诺，head 是对维护者的预警；只盯 release 的 dashboard 会让你在下一个版本发布时才发现不兼容。
- ONAP 之所以成为这条链路的试金石，是因为它代表电信级编排：背后是全球近 60% 的移动用户与一批运营商核心系统，它能在多云上跑通，比任何企业级 demo 都更有说服力。
- Vodafone 的「约 40% 资源使用率改善」是容器替代 VM 的量化证据，但要注意这是运营商场景下 VM 开销本就偏高的环境，直接外推到其他负载会失准。
- 想跟进这类跨云验证，实际入口是 wg-ci 仓库与 cncf.ci 站点：前者是测试矩阵的定义，后者是每日结果，遇到「某项目在某云上挂了」应当先看是 stable 还是 head 线失败，再判断该找项目方还是 CI 方。
