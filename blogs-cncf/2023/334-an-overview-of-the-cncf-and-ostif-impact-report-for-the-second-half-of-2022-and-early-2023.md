# CNCF 与 OSTIF 2022 下半年及 2023 年初影响力报告概览

> 原文标题：An overview of the CNCF and OSTIF impact report for the second half of 2022 and early 2023
> 原文链接：https://www.cncf.io/blog/2023/03/13/an-overview-of-the-cncf-and-ostif-impact-report-for-the-second-half-of-2022-and-early-2023/
> 发布日期：2023-03-13
> 原文作者：Chris Aniszczyk、Amir Montazery

---

## 核心要点

- 这份报告覆盖 2022 年下半年到 2023 年初的独立安全审计，审计对象是 CNCF 的毕业（Graduated）与孵化（Incubating）项目。
- 本轮审计共修复 50 个严重、高危或中危级别的问题，累计完成 196 项安全改进。
- 除修洞之外，还新建或改进了 73 个工具，用于持续监控开源项目的安全问题。
- 报告中的项目清单共 13 个：Argo、Backstage、containerd、Cilium、CRI-O、CloudEvents、Envoy、Falco、Flux、Istio、TUF、KubeEdge、KEDA。
- 报告原文以 PDF 形式发布在 OSTIF 站点，同期 OSTIF 也发布了自己的解读博文。

## 导读

这篇文章是一份「元报告」：它本身不是审计结果，而是对 CNCF 与 OSTIF 三年合作中某一批审计的阶段性汇总。文章交代了双方合作的方式——CNCF 出钱与流程、OSTIF 找独立审计机构、项目维护者配合——以及这套流程已经沉淀成可重复的指导策略、项目成熟度模型和审计执行流程。读者能从中拿到的关键信息是三个数字（50 个高中危问题、196 项改进、73 个工具）和一份 13 个项目的清单，以及两位 KEDA 维护者对审计价值的直接评价。如果关心「基金会级安全投入到底买到了什么」，这篇是抽样入口；具体技术细节需要回到 PDF 报告里看。

---

CNCF 与[开源技术改进基金（Open Source Technology Improvement Fund，OSTIF）](https://ostif.org)在过去几年里一直合作，为 [CNCF 的毕业与孵化项目](https://www.cncf.io/projects/)开展安全审计。得益于 CNCF 对提升项目安全状态的坚定投入，基金会与 OSTIF 已经建立了一套可靠的指导策略、项目成熟度模型，以及可重复的审计执行流程。在过去三年里，CNCF 项目的维护者与贡献者有机会与独立审计专家合作，识别风险与威胁向量，并落地相应工具来提升项目的安全状态。

关于 CNCF 与 OSTIF 合作、安全审计以及上一份影响力报告[更多背景](https://www.cncf.io/blog/2022/08/08/improving-cncf-security-posture-with-independent-security-audits/)，可以看去年那篇博客。

这份最新的 OSTIF 报告，概述了 2022 年下半年到 2023 年初开展的独立安全审计。

## 被审计的项目

本轮报告覆盖的项目为：Argo、Backstage、containerd、Cilium、CRI-O、CloudEvents、Envoy、Falco、Flux、Istio、TUF、KubeEdge、KEDA。

## 改进一览

报告给出的一张汇总卡片把成果压缩成三个数字：

- 修复 50 个严重（critical）、高危（high）或中危（medium）级别的问题；
- 累计完成 196 项安全改进；
- 新建或改进 73 个工具，用于持续监控开源项目的安全问题。

> 💡 **译注**：为什么「73 个工具」这一项值得和「修了多少洞」并列看？一次审计修掉的洞，其收益会随时间衰减——下一个版本可能又引入新的同类问题。而检测手段（fuzzer、静态分析配置、回归测试）是可以长期运行的资产，它让同一个问题在下次提交时就被拦下。所以「问题数」衡量的是这一次清扫量，「工具数」衡量的是清扫能力有没有留下，后者才决定三年合作结束之后项目还能不能自己守住。

## CNCF 项目维护者的反馈

> “多亏了这次审计，我们得以修补一些小漏洞，并扩充了现有的安全工具链，防止新漏洞被引入。”
>
> *– Tom Kerkhove – KEDA 维护者，微软高级软件工程师*

> “我们非常感谢 OSTIF 和 Trail of Bits 对 KEDA 所做的详尽安全审计，以及我们获得的大力配合。KEDA 社区一直在努力让项目对用户更好、更安全，审计中给出的洞见会帮助我们实现这一点。”
>
> *– Zbynek Roubalik – KEDA 维护者，红帽首席软件工程师*

## 更多信息

报告[直接链接](https://ostif.org/wp-content/uploads/2023/03/CNCF-OSTIF-Impact-Report-v2.pdf)

[OSTIF 关于这份报告的博文](https://ostif.org/the-ostif-impact-report-for-the-cloud-native-computing-foundation/)

---

## 总结

- **这是一份阶段汇总，不是新的审计**：它把 2022 下半年到 2023 年初的一批独立审计收拢成可对外沟通的成果，适合当作入口，技术细节要回到 PDF。
- **三个数字各有含义**：50 是当次清扫出的高中危问题，196 是全部改进项的累计，73 衡量的是可持续检测能力，别只看第一个。
- **流程已经产品化**：指导策略、项目成熟度模型、可重复的审计执行流程三者齐备，意味着新项目接入的成本在下降，而不是每次从头谈。
- **审计由第三方执行**：报告里点名的是 Trail of Bits 这类独立机构，CNCF 与 OSTIF 的角色是出资、定流程、组织协调，这保证了结论的可信度。
- **维护者的评价点出了真实收益**：KEDA 的反馈强调的是「工具链被扩充」而非「洞被修完」，这和报告把工具单列的做法一致。
