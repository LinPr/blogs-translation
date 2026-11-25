# LFX 2021 秋季项目：37 名实习生顺利结业的一季

> 原文标题：LFX fall program 2021: A successful season with 37 graduated interns!
> 原文链接：https://www.cncf.io/blog/2021/12/16/lfx-fall-program-2021-a-successful-season-with-37-graduated-interns/
> 发布日期：2021-12-16
> 原文作者：Ihor Dvoretskyi

---

## 核心要点

- CNCF 自 2019 年起通过 LFX 项目承办导师制实习，已帮助数百名开发者进入开源领域；2021 秋季这一期有 37 名实习生结业。
- 这 37 人分布在 16 个覆盖 Graduated、Incubating、Sandbox 三个成熟度层级的 CNCF 项目中，从 Buildpacks、Kubernetes、Vitess 到 Thanos、Kyverno、WasmEdge。
- 项目粒度普遍是「一个可交付的工程改动」，例如为 Thanos 增加 compaction 与 downsampling 进度指标、给 Kyverno 测试命令补上 generate 策略覆盖。
- 参与者反复提到的收益不是某项具体技术，而是读规格文档、遵循社区 coding guidelines、在周会里同步进度这三类工程习惯。
- 多名实习生因此获得正式岗位或持续贡献者身份，说明这类项目的产出不只是代码，还有人力管道的转化。

## 导读

这篇是 CNCF 对 2021 年 LFX 秋季实习项目的成果盘点，回答的是「一期导师制实习到底交付了什么」。文章先给出总量数据（37 名实习生、16 个项目），再逐个项目列出任务标题、导师与学员姓名，并附上学员本人的一段复盘，最后用一张 37 行表格完整列出全部项目与对应人选。它的价值不在技术深度，而在于你能看到 CNCF 生态里哪些子项目在缺人、缺的是哪类工作，以及社区对「一个合格的开源贡献」的具体期待。想申请下一期 LFX、或想在自己的项目里发起一个实习题目，这篇可以当作选题参考。

---

CNCF 自 2019 年起通过 LFX 项目承办实习生，积累了很好的经验，已帮助数百名开发者迈入开源技术的门槛。今年也不例外：37 名实习生分布在 CNCF 承办的 16 个 Graduated、Incubating 与 Sandbox 项目中。

下面分享结业班级的一些亮点，以及实习生们对自己这段经历的感想。

### **Cloud Native Buildpacks**

*Update Builder implementation to 0.1 Builder Spec*

**学员**：[Jimil Desai](https://twitter.com/jimil_desai)

**导师**：Javier Romero

*在 Buildpacks 团队工作的这三个多月确实是一次很好的学习经历。过程中需要大量批判性思考，并阅读 Buildpacks 的文档。写软件规格对我而言是个挑战，因为这是我第一次参与以写规格而非写代码为主的项目。一开始很有压力，但在导师 Javier 以及整个 Buildpacks 社区的指导下，我写出了符合社区要求的规格。我认为这次导师制是成功的，因为我学到了新鲜且重要的东西——写规格（这其实是软件开发中与写代码同等重要的一部分）。*

### **Chaos Mesh**

*Monitoring Metrics about Chaos Mesh*

**学员**：[Chunxu Zhang](https://twitter.com/TangliziTweets)

**导师**：Zhiqiang Zhou

*在这短短 12 周里我收获很棒。我对 Kubernetes、CRD 和可观测性有了更深的理解，但也意识到自己在如何改进代码结构、Linux 基础以及容器技术知识上还欠缺很多。感谢 CNCF LFX Mentorship 项目为大家提供了这么好的平台。*

### **Cloud Native Buildpacks**

*Web Redesign of Feature Comparison*

**学员**：[Harshita Kanal](https://www.linkedin.com/in/harshita-kanal-400563166/?originalSubdomain=in)（[博客](https://medium.com/@harshita.kgv/my-lfx-mentorship-journey-with-cncf-buildpacks-768b49679230)）

**导师**：Javier Romero

*“从收到入选邮件到最终结业，整个过程都很棒。*

*我和导师有过几次交流，讨论了对彼此的预期以及接下来的任务。*

*身处这样一个由优秀开发者组成、乐于互助且始终友好的社区里绝对是一件愉快的事，我从导师和社区身上学到了很多。我期待为这个项目做出更多贡献。”*

### **Thanos**

*Add metrics to track the progress for compaction and downsampling*

**学员**：[Aditi Ahuja](https://www.linkedin.com/in/aditi-ahuja-334394193/?originalSubdomain=in)

**导师**：Ben Ye

*这次导师制是我第一次接触可观测性领域。最好的部分在于我同时被挑战和被引导：门槛一直在抬高，从完成既定项目到接下一些延伸目标，从仅仅实现能跑的功能到以最优方式、并遵循 Thanos 的 coding guidelines（这些规范很有主见！）去实现。但在这个过程中，我始终得到耐心的指导，被教会如何克服工作中的不足，还收获了大量鼓励。指导不只来自我的导师，也来自 Thanos 团队的其他成员。导师制的第一个月安排了平滑的爬坡，让我补齐项目所需的概念与技能。总的来说，这次导师制结构清晰，为我开始给 Thanos 做贡献提供了一个具体的起跳板。*

### **OpenEBS**

*Enhance OpenEBS CLI with a sub-command to upgrade Jiva Volumes*

**学员**：[Abhishek Kumar](https://twitter.com/Abhi_dev_dude)

**导师**：Kiran Mova

*“考虑到 openEBS 内部导师和队友给予的支持，这段经历完整而令人兴奋。我参与过好几次头脑风暴，在云原生工具、Kubernetes、CLI 开发与 golang 上获得了大量曝光，也学会了写代码的最佳方式。这段经历是目前为止最好的。”*

### **Kubernetes**

*Improvements to Cluster API provider for GCP (CAPG)*

**学员**：[Sayantani Saha](https://mobile.twitter.com/NotSayantani)

**导师**：Davanum Srinivas 与 Carlos Panato

*“参与 LFX 导师制是一段很棒的体验。整段期间我学到了很多，人脉上的收获也非常好。此外我还得到 K8s-SIGS 社区许多人的认可，他们自愿推荐我成为 SIGS 组织的成员。我很感激能成为这个优秀社区的一员，也希望今后继续这样贡献。特别感谢我的导师，他一直推动我做得更好。”*

### **Kubernetes Policy WG**

*KubeArmor support for Policy Report CRD*

学员：[Haardik Dharma](https://twitter.com/haardikdharma10)（[博客](https://medium.com/@dharmahaardik08/linux-foundation-mentorship-lfx-project-kubernetes-policy-wg-kubearmor-support-for-policy-3afddba50f76)）

导师：Jim Bugwadia、Mritunjay Sharma

*“LFX 导师制对我的职业发展绝对是转折点。它让我爱上了 Go 和 Kubernetes。我在 Policy 工作组工作，项目是为 KubeArmor 构建一个 external adapter，接收 KubeArmor 的输出并按 Policy Report CRD 转换成 policy reports。这 3 个月获得的学习与知识对我的职业帮助极大，甚至已经有招聘 Go 开发者的公司向我发出邀约。项目成果可以看[这里](https://github.com/kubernetes-sigs/wg-policy-prototypes/tree/master/policy-report/kubearmor-adapter)。”*

### **Kyverno**

*Extend Kyverno test command to cover generate policies & improve test coverage*

**学员**：[Shubham Palriwala](https://github.com/shubhampalriwala)（[博客](https://medium.com/@shubhampalriwala/583bbfc881a1)）

**导师**：Jim Bugwadia

*“能为 Kyverno 社区做贡献并成为其中一员，对我而言是很重要的跳板。在 Jim、Shuting 以及整个社区的帮助下，我从零开始学到了很多关于 k8s、Kyverno、它的使用场景，以及 DevSecOps 世界的样子。能在会议上接触到 Kubernetes SIG Security 团队，为我后续的职业道路打开了门。如果没有 LFX Mentorship 项目帮助我们进入这个精彩的领域，这一切都会难得多。这个项目的结束，是我继续为云原生社区做贡献的起点。”*

### **Kyverno**

*Scalability testing for Kyverno*

**学员**：[Siddharth Lal](https://www.linkedin.com/in/siddharthlal25/?originalSubdomain=in)

**导师**：Shuting Zhao

*“非常感谢我的导师 Shuting Zhao，她持续的帮助是我们能完成项目的重要原因之一。她的技术非常扎实，和她一起工作我学到了很多新东西！同时也要感谢 Linux Foundation 与 CNCF 提供的机会，它让我接触到大型代码库与软件开发中的现代工业实践。”*

### **LitmusChaos**

*Develop/Enhance E2E test-cases for ChaosCenter*

**学员**：[Dhananjay Purohit](https://twitter.com/Dhananjaypuroh)（[博客](https://medium.com/@dhananjaypurohit/my-journey-with-lfx-mentorship-and-litmuschaos-6e420c4bbf20)）

**导师**：Vedant Shrotria、Raj Babu Das、Soumya Ghosh Dastidar、Udit Gaurav

*“这 3 个月里塞满了学习、乐趣、挑战和编码。这段旅程中我学到了很多，也探索了许多此前从未接触过的技术。我强烈推荐这个项目给任何希望踏入开源世界、并想通过为有影响力的项目做贡献来学习的人。”*

### **LitmusChaos**

*Develop E2E dashboard with CI/CD pipeline details and enhance litmus e2e website*

**学员**：[Aman Dwivedi](https://twitter.com/AD_Aman_Codes)（[博客](https://aman-codes.medium.com/kick-start-of-my-lfx-mentorship-with-litmus-chaos-eeb089a10951)）

**导师**：Soumya Ghosh Dastidar

*“总的来说，我的整段 LFX 导师制旅程不亚于一次充满惊喜的冒险。我怎样感谢我的导师都不为过，他们在我整个旅程中给了我最需要的指导与支持。我们每周定期开会，这帮助我确认项目在正轨上、没有阻塞。衷心感谢 LitmusChaos 与 CNCF 社区，他们让我不断突破自己的极限，并遵循行业级最佳实践交付项目。”*

### **Tremor**

*AWS (S3) connectors*

**学员**：[Daksh Chauhan](https://www.linkedin.com/in/dak-x/)（[博客](https://www.tremor.rs/blog/2021/12/04/lfx-blog-daksh/)）

**导师**：Matthias Wahl

*“这次导师制给我的体验非常正面。我了解了 OSI，并深受开源社区启发。我得以用自己最喜欢的语言即 rust 编程。我很喜欢 Tremor 社区那种快乐又包容的氛围。这 3 个月卓有成效，对我的开发能力有实实在在的影响，也让我变成一个更快乐的人。我希望将来能成为某个项目的导师。”*

### **Vitess**

*Add complete parsing support for MySQL constructs*

**学员**：[Ritwiz Sinha](https://www.linkedin.com/in/ritwizsinha/?originalSubdomain=in)，即将入职 Bloomberg 担任软件工程师

**导师**：Manan Gupta

*我做的项目是 Vitess，一个面向 MySQL 的开源数据库集群方案。我的工作包括改进 Vitess 中的 parser 支持，以支持 MySQL 5.7 与 8.0 中新增的语法结构。我还研究了 MySQL 中已有的测试，把它们移植到 Vitess，这样就能知道我们支持了哪些。3 个月里我更新了 Vitess parser 中的 select 语句、值表达式、collations 与字符集。*

### **WasmEdge**

*Support Wasm-Signature proposal*

**学员**：Xingzi Yu

**导师**：Hung-Ying Tai、Michael Yuan 与 Shen-Ta Hsieh

*“第一次在开源项目中当学员，体验远好于我的预期。我从导师 Hung-Ying Tai 那里学到了很多，包括各种编码技巧以及在开源项目中协作的一些基本原则。WasmEdge 是个好项目，这里的人也很好。我希望能继续在 Wasm 与 WasmEdge 上探索更多。”*

下面是全部 37 名实习生及其项目的总览，完整清单也公布在 [GitHub](https://github.com/cncf/mentoring) 与 LFX 平台上。

|  |  |  |
| --- | --- | --- |
| **Mentoring Project** | **Mentor Name(s)** | **Mentee Name** |
| CNCF – Kyverno: Scalability testing for Kyverno | Shuting Zhao | Siddharth Lal |
| CNCF – Kyverno: Security model and processes for Kyverno | Jim Bugwadia | Shubham Palriwala |
| CNCF – Buildpacks: Update Builder implementation to 0.1 Builder Spec | Javier Romero | Jimil Desai |
| CNCF – Kubernetes Policy WG: KubeArmor support for Policy Report CRD | Jim Bugwadia | Haardik Dharma |
| CNCF – Vitess: Add complete parsing support for MySQL constructs | Manan Gupta | Ritwiz Sinha |
| CNCF – Kubevela: Building An Machine Learning Platform on KubeVela | Hongchao Deng | Yantong Cai |
| CNCF – Service Mesh Performance: Definition of MeshMark | Lee Calcote | Bariq Nurlis |
| CNCF – Meshery: Service mesh playground | Lee Calcote | Nitihish Karthik |
| CNCF – Service Mesh Interface: Conformance Program | Lee Calcote | Rudraksh Pareek |
| CNCF – Meshery: Workflow engine | Lee Calcote | Ashish Tiwari |
| CNCF – Buildpacks: Web Redesign of Feature Comparison | Javier Romero | Harshita Kanal |
| CNCF – Tremor: AWS (S3) connectors | Matthias Wahl | Daksh Chauhan |
| CNCF – Tremor: Solidify and generalize error handling code in the runtime | Matthias Wahl | Rishabh Singh |
| CNCF – Vitess: Add support for comparing strings using collations and character-sets | Vicent Marti | Lakshya Singh |
| CNCF – Kubernetes: Improve SIG-Node testing using Kubetest2 | Davanum Srinivas | Naman Lakhwani |
| CNCF – etcd: Etcd.io Docs/SEO Improvement Plan Continuation | Nate Waddington | Somoshree Datta |
| CNCF – Kubernetes: Improvements to Cluster API provider for GCP (CAPG) | Davanum Srinivas | Sayantani Saha |
| CNCF – Chaos Mesh: Monitoring Metrics about Chaos Mesh | Zhiqiang Zhou | Chunxu Zhang |
| CNCF – OpenEBS: Enhance OpenEBS CLI with a sub-command to upgrade Jiva Volumes | Kiran Mova | Abhishek Kumar |
| CNCF – OpenEBS: A Kubernetes operator to remove stale PVs of failed statefulset replicas | Kiran Mova | Kumar Raj |
| CNCF – WasmEdge: Support Wasm-Signature proposal | Hung-Ying Tai | Xingzi Yu |
| CNCF – WasmEdge: Support WASI-NN proposal | Hung-Ying Tai | 郭泰佑 Kuo |
| CNCF – WasmEdge: Support WASI-Crypto proposal | Hung-Ying Tai | Yang WenShuo |
| CNCF – WasmEdge: Support Wasm-C-API proposal | Hung-Ying Tai | 牟展佑 牟展佑 |
| CNCF – Vitess: Add support for Upgrade/Downgrade Testing | Harshit Gangal | Arib Alam |
| CNCF – Kubernetes: Improvements to Cluster API provider for GCP (CAPG) | Davanum Srinivas | Jayesh Srivastava |
| CNCF – LitmusChaos: Develop/Enhance E2E test-cases for ChaosCenter | Vedant Shrotria | Dhananjay Purohit |
| CNCF – Thanos: Add metrics to track the progress for compaction and downsampling | Giedrius Statkevičius | Aditi Ahuja |
| CNCF – Thanos: Add groupcache (and improve) backend for the caching bucket in Thanos Store | Giedrius Statkevičius | Akansha Tiwari |
| CNCF – Thanos: Migrate Thanos to the New Protocol Buffers v2 API | Giedrius Statkevičius | Rahul Sawra |
| CNCF – Thanos: Migrate Thanos to the New Protocol Buffers v2 API | Giedrius Statkevičius | Rahul Sawra |
| CNCF – Thanos: Add groupcache (and improve) backend for the caching bucket in Thanos Store | Giedrius Statkevičius | Akansha Tiwari |
| CNCF – Thanos: Migrate Thanos to the New Protocol Buffers v2 API | Giedrius Statkevičius | Rahul Sawra |
| CNCF – Thanos: Add metrics to track the progress for compaction and downsampling | Giedrius Statkevičius | Aditi Ahuja |
| CNCF – Kubernetes: Improve SIG-Node testing using Kubetest2 | Davanum Srinivas | Naman Lakhwani |
| CNCF – LitmusChaos: Develop E2E dashboard with CI/CD pipeline details and enhance litmus e2e website | Soumya Ghosh Dastidar | Aman Dwivedi |
| CNCF – Kyverno: Extend Kyverno test command to cover generate policies & improve test coverage | Shuting Zhao | Pritish Samal |

> 💡 **译注**：这张表印了 37 行，但去重后只有 32 条记录——Thanos 的三条题目（`Migrate Thanos to the New Protocol Buffers v2 API` 出现 3 次，`Add groupcache...` 与 `Add metrics to track the progress for compaction and downsampling` 各出现 2 次），另外 `Kubernetes: Improve SIG-Node testing using Kubetest2` 也重复了一次，是同一份清单被重复拼接的结果。更值得注意的是 Kyverno：表格里 Shubham Palriwala 对应的是 *Security model and processes*，而正文他自述做的是 *Extend Kyverno test command to cover generate policies*，后者在表格里又归给了 Pritish Samal。这类活动总结稿通常是把平台导出数据和手写段落拼接而成，人名、题目错配很常见，所以「37」这个总数和表格可以互相印证，但具体某个人做了哪个题目，需要回 [GitHub](https://github.com/cncf/mentoring) 与 LFX 平台核对——照抄表格会把归属搞错。

---

## 总结

- **37 名实习生、16 个项目，这是 2021 年秋季 LFX 的规模。** 项目横跨 Graduated（Kubernetes、Vitess、Thanos）、Incubating（Kyverno、LitmusChaos、OpenEBS）与 Sandbox（WasmEdge、Tremor、Meshery）三层，说明导师制并不只挂在大项目下面。
- **题目几乎都是「一个能落地的工程改动」，不是研究型课题。** 加一组进度指标、给测试命令补一类策略覆盖、把 MySQL 的测试移植过来——这类题目的好处是边界清楚、能在 12 周内验收，也正好是各项目 backlog 里长期欠着的活。
- **真正的产出是工程习惯，不是那几行代码。** 学员反复提到的三件事——读规格文档、遵循社区 coding guidelines、在周会里同步与排障——在任何一个成熟开源项目里都是准入条件，而学校里基本不教。
- **人力管道效应明显。** Ritwiz Sinha 结业时已拿到 Bloomberg 的 offer，Haardik Dharma 说开始收到 Go 岗位邀约，Sayantani Saha 被推荐进入 SIGS 组织。这也是企业愿意投人做导师的动机。
- **读这类年度盘点要按「人 × 项目」去重。** 本文表格共 37 行，去重后只有 32 条，Thanos 的三条项目被重复列出，正文与表格的导师归属也有出入。数量结论以正文口径为准，逐条细节要回 [GitHub](https://github.com/cncf/mentoring) 核对。
- 一句话概括：一期导师制实习的成果单看代码量并不惊人，但它同时解决了两件事——给项目补上没人愿意做的工程杂活，给新人一条进入社区的可信路径。
