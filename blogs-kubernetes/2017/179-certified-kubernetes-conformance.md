# Certified Kubernetes 一致性认证计划：发布庆祝汇总

> 原文标题：Certified Kubernetes Conformance Program: Launch Celebration Round Up
> 原文链接：https://kubernetes.io/blog/2017/11/certified-kubernetes-conformance/
> 发布日期：2017-11-16

---

## 核心要点

- CNCF 在 2017 年 11 月 16 日认证了首批 **32 家厂商** 的 Kubernetes 产品，这是 10 月 beta 阶段公开征集一致性测试结果之后的正式落地。
- 认证的含义是可移植性承诺：通过认证的产品保证完整 Kubernetes API 按规范工作，工作负载可以在不同认证发行版与平台之间迁移。
- 这篇文章本身是「发布庆祝汇总」，不含技术细节，主体是 10 篇媒体报道和 11 篇厂商/社区博客的链接清单。
- 认证名单与申请方式统一发布在 CNCF 的 software-conformance 页面；「Certified Kubernetes」及其设计是 Linux 基金会商标。

## 导读

首批认证之所以值得单独写一篇，是因为它把「Kubernetes 兼容」从一个模糊的营销词变成了可验证的检查项。此前厂商各自 fork、各自改默认值，用户一旦换平台就得重测一遍行为差异；一致性计划给出的答案是：跑同一套 conformance 测试，用结果说话。这篇是当天的庆祝汇总，干货在文末那两个链接清单里——它们记录了 2017 年整个生态对「标准化」这件事的第一反应。读的时候可以把链接列表当成一份快照：谁在第一时间表态，表态的角度是什么。

---

本周，CNCFⓇ 在 [Certified Kubernetes Conformance Program](https://www.cncf.io/certification/software-conformance/) 下[认证了第一批](https://www.cncf.io/announcement/2017/11/13/cloud-native-computing-foundation-launches-certified-kubernetes-program-32-conformant-distributions-platforms/) KubernetesⓇ 产品。首批认证延续了此前的 [beta 阶段](https://kubernetes.io/blog/2017/10/software-conformance-certification)——在那个阶段我们邀请参与者提交一致性测试结果。社区的响应非常热烈：CNCF 一共认证了来自 **32 家厂商**的产品！

![](https://1.bp.blogspot.com/-YasPeoIh8tA/Wg28rH4dzXI/AAAAAAAAAHg/Hfk2dnUoav4XMefGyjzMWdJMZbu1QJFagCK4BGAYYCw/s1600/certified_kubernetes_color.png)

新的 Certified Kubernetes Conformance Program 让企业组织有了信心：在任何 Certified Kubernetes 发行版或平台上运行的工作负载，换到其他 Certified Kubernetes 发行版或平台后依然能正确运行。一个 Certified Kubernetes 产品保证完整的 Kubernetes API 按规范工作，因此用户可以依赖无缝、稳定的体验。

以下是外界对 Certified Kubernetes Conformance Program 的评价。

媒体报道：

- [IBM、Google、Microsoft 以及另外 33 家厂商联手确保 Kubernetes 工作负载可移植](https://venturebeat.com/2017/11/13/ibm-google-microsoft-and-33-more-partner-to-ensure-kubernetes-workload-portability/)，VentureBeat。
- [CNCF 刚刚让 36 家公司就 Kubernetes 认证标准达成一致](https://techcrunch.com/2017/11/13/the-cncf-just-got-36-companies-to-agree-to-a-kubernetes-certification-standard/)，TechCrunch
- [CNCF 用新的认证计划确保 Kubernetes 互操作性](https://thenewstack.io/cncf-introduces-c/)，The New Stack
- [Cloud Native 推出 Certified Kubernetes 计划](https://sdtimes.com/cloud-native-launches-certified-kubernetes-program/)，SD Times
- [CNCF 提供 Kubernetes 软件一致性认证计划](https://www.rcrwireless.com/20171113/interoperability-standards-congealing-via-certified-kubernetes-program-tag27) RCR Wireless
- [新的 Kubernetes 认证计划公布](https://virtualizationreview.com/articles/2017/11/13/new-kubernetes-certification-program-announced.aspx) Virtualization Review
- [关键云计算组织为 Kubernetes 推出互操作性认证](https://www.geekwire.com/2017/key-cloud-computing-group-launches-interoperability-certification-kubernetes/) GeekWire
- [新的 Kubernetes 认证计划帮助在云上交付一致性](https://betanews.com/2017/11/13/kubernetes-certification-cloud/) BetaNews
- ​[Kubernetes 厂商就标准化达成一致](http://www.zdnet.com/article/kubernetes-vendors-agree-on-standardization/)，ZDNet
- [CNCF 推出 Kubernetes 一致性认证计划](https://www.sdxcentral.com/articles/news/cncf-kubernetes-conformance-program-provides-seal-of-approval/2017/11/)，sdxcentral

社区博客汇总：

- [介绍 Certified Kubernetes（以及 Google Kubernetes Engine！）](https://cloudplatform.googleblog.com/2017/11/introducing-Certified-Kubernetes-and-Google-Kubernetes-Engine.html)，Google
- [Certified Kubernetes：开源生态向前迈出的关键一步](https://blog.heptio.com/certified-kubernetes-a-key-step-forward-for-the-open-source-ecosystem-1f845df65898)，Heptio
- [Kubernetes 正在「跨越鸿沟」吗？是的！](https://developer.ibm.com/code/2017/11/13/is-kubernetes-crossing-the-chasm-yes/)，IBM
- [CoreOS Tectonic 是 Certified Kubernetes](https://coreos.com/blog/coreos-tectonic-is-certified-kubernetes)，CoreOS
- [VMware Pivotal Container Service 获得 Kubernetes 认证](https://blogs.vmware.com/cloudnative/2017/11/13/vmware-pivotal-container-service-achieves-kubernetes-certification/)，VMWare Pivotal
- [华为云容器引擎（CCE）获得首批 Certified Kubernetes 资格](http://www.huaweicloud.com/en-us/news/1510655878651.html)，Huawei
- [Cloud Foundry Container Runtime 通过 Kubernetes 认证](https://cloudfoundry.org/cloud-foundry-container-runtime-gets-kubernetes-certified/)，Cloud Foundry
- [SUSE CaaS Platform 2 通过 Kubernetes 一致性软件认证](https://www.suse.com/communities/blog/suse-caas-platform-2-certified-kubernetes-conformance-software-certification/)，SUSE
- [Mesosphere DC/OS 上的 Kubernetes 现已获得 CNCF 认证](https://mesosphere.com/blog/kubernetes-on-mesosphere-dcos-now-certified-by-cncf/)，Mesosphere
- [Rancher 加入 CNCF Kubernetes 软件一致性认证计划](https://rancher.com/joining-k8s-conformance-program/)，Rancher
- [StackPointCloud 成为首个通过 CNCF Certified Kubernetes 的多云产品](https://blog.stackpoint.io/stackpointcloud-becomes-first-multi-cloud-cncf-certified-kubernetes-offering-3c7983a71c5f)，StackPointCloud

访问 [https://www.cncf.io/certification/software-conformance](https://www.cncf.io/certification/software-conformance/) 了解 Certified Kubernetes Conformance Program 的更多信息，并看看如何加入这份不断增长的 Certified Kubernetes 提供商名单。

> 💡 **译注**：一致性认证之所以重要，是因为「Kubernetes 兼容」很容易被厂商做成口径不同的营销话术。Kubernetes 的对外契约不只是 API 路径，还包括默认行为、资源语义、准入与调度逻辑；厂商在 CNI、CSI、feature gate、默认参数上的每一个本地化改动，都可能让同一份 manifest 在另一家平台上表现不同。Conformance 测试把这些约定收敛成一个可执行、可复现的测试集，只有全量通过才发证——它约束的其实不是「跑得起来」，而是「跑得一样」。这也是后来云厂商把「通过 conformance」写进招标要求的原因：它把迁移风险变成了一个可以事先核对的清单。

*“Cloud Native Computing Foundation”、“CNCF” 和 “Kubernetes” 是 The Linux Foundation 在美国和其他国家的注册商标。“Certified Kubernetes” 以及 Certified Kubernetes 设计是 The Linux Foundation 在美国和其他国家的商标。*

---

## 总结

1. **首批 32 家厂商通过认证**，时间点是 2017 年 11 月，前置阶段是同年 10 月的 beta 征集。需要注意原文里两个数字并存：CNCF 认证的是 32 家厂商的产品，而引用媒体标题里出现的是 36 家（原文未解释统计口径差异），引用时不要混用。
2. **认证承诺的是 API 行为等价，不是性能或功能清单**。通过认证意味着完整 Kubernetes API 按规范工作，但具体云厂商的扩展能力、SLA、托管特性都不在认证范围内。
3. **这篇是社区公告而非技术文档**。想了解测试细节应去看 conformance 仓库与 CNCF 的 certification 页面，本文的链接清单才是它的实际内容。
4. **2017 年的生态语气值得留意**：媒体标题集中在「标准化」「互操作性」「跨越鸿沟」，说明当时行业的痛点不是功能缺失，而是碎片化带来的迁移成本。
5. **商标声明是这类公告的固定部分**。「Certified Kubernetes」是 Linux 基金会商标，厂商只能按规则使用该标识，不能自造变体——这既是法律要求，也是认证公信力的一部分。
