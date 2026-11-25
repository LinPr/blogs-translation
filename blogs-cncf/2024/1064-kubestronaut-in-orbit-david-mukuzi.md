# Kubestronaut in Orbit：David Mukuzi

> 原文标题：Kubestronaut in Orbit: David Mukuzi
> 原文链接：https://www.cncf.io/blog/2024/12/17/kubestronaut-in-orbit-david-mukuzi/
> 发布日期：2024-12-17

---

## 核心要点

- 本期 Kubestronaut 是来自肯尼亚内罗毕的 DevOps 工程师 David Mukuzi，他从 2018 年开始在生产环境使用 Kubernetes。
- 他的第一个项目同时覆盖裸金属与云端两套 Kubernetes 工作负载，起点就是混合部署形态。
- 日常打交道的是 CNCF 毕业项目中「大部分」，其中他最偏爱 Kubernetes 与 CoreDNS 两个项目。
- 他认为认证里真正有用的部分是动手实践环节，而给项目做贡献是补充练习与学习的主要途径。
- 给新人的唯一建议是「练习把东西搞坏」——靠 hands-on 经验而不是背题通过认证。
- 拿到全部 Kubernetes 认证后，他下一步计划考 PCA（Prometheus Certified Associate）与 ICA（Istio Certified Associate）。

## 导读

这是 CNCF「Kubestronaut in Orbit」人物访谈系列的一期，受访者是肯尼亚内罗毕的 DevOps 工程师 David Mukuzi。访谈内容不长，但信息密度集中在三件事：他 2018 年起步时面对的是裸金属与云混合的 Kubernetes 环境；他把认证的价值归因于动手环节而非证书本身；以及他对后来者的建议——主动去破坏系统才是最快的学习方式。对正在规划云原生认证路径、或者想了解一线从业者日常使用哪些 CNCF 项目的人，这是一份可以直接参照的短样本。

---

## 认识 David

本周的 Kubestronaut in Orbit 是 David Mukuzi，他是肯尼亚内罗毕的一名 DevOps 工程师。David 有一种根植很深的热情：持续学习、不断探索新兴技术。他喜欢与协作型团队一起工作，去构建可靠、高性能且易于使用的解决方案。他的关注点在于理解并解决客户面临的真实难题，同时以创新加务实的方式解决问题。

如果你想成为像 David 一样的 Kubestronaut，可以在 [CNCF Kubestronaut](https://www.cncf.io/training/kubestronaut/) 页面了解详情。

> 💡 **译注**：Kubestronaut 是 CNCF 授予的称号，要求通过全部 5 张 Kubernetes 相关认证（KCNA、CKAD、CKA、CKS、KCSA）并保持有效。访谈里反复问「认证怎么帮到你」，是因为 CNCF 需要用真实样本回答一个长期质疑：证书到底是能力证明，还是只是刷题产物。David 的回答落在「动手环节」和「给项目做贡献」上，正是这套认证体系设计的意图所在。

### 你是什么时候开始接触 Kubernetes 和/或云原生的？第一个项目是什么？

我从 2018 年开始用 Kubernetes。当时我所在的公司同时在裸金属和云上运行 Kubernetes 工作负载。

### 你今天主要使用或参与哪些 CNCF 项目？职业生涯里最喜欢哪些项目？

我每天会接触 [CNCF 毕业项目](https://www.cncf.io/projects/)中的大部分；其中我最享受的是 [Kubernetes](https://www.cncf.io/projects/kubernetes/) 和 [CoreDNS](https://www.cncf.io/projects/coredns/)。

> 💡 **译注**：CoreDNS 之所以常被单独拎出来，是因为它是 Kubernetes 里少数「默认就会碰到、出错却极难定位」的组件——集群内所有 Service 域名解析都走它，DNS 抖动会表现为各种不相干的服务超时。所以把它列进「最喜欢的项目」，往往意味着这个人踩过、也修过这类线上故障。

### 这些认证或 CNCF 对你职业生涯有什么帮助？

认证中务实、动手的部分帮我真正把知识落到了实践上；而给不同项目做贡献，则提供了额外的练习和学习机会。

### 对想上手 Kubernetes 的人，你还有哪些书、网站或课程可以推荐？

James Strong 和 Vallery Lancey 写的 [Networking and Kubernetes](https://www.oreilly.com/library/view/networking-and-kubernetes/9781492081647/) 很有帮助。

### 空闲时间你会做什么？

我喜欢做饭和健身。

### 对刚刚踏上 Kubernetes 认证之路的人，你会说什么？有什么技巧或窍门？

去练习把东西搞坏，并且一定要动手实践。

### 今天云原生生态早已不止 Kubernetes。你打算考 CNCF 的其他云原生认证吗？

既然 Kubernetes 相关的认证我都已经拿到了，我计划接着考 [Prometheus Certified Associate（PCA）](https://www.cncf.io/training/certification/pca/)和 [Istio Certified Associate（ICA）](https://www.cncf.io/training/certification/ica/)。

---

## 总结

- **起步时间点很关键**：David 2018 年入场时 Kubernetes 已经能同时在裸金属和云上跑生产负载，这也解释了为什么他的经验天然是混合部署视角，而不是纯托管云服务的视角。
- **认证的价值在过程而非证书**：他明确把收获归给认证里的动手环节和社区贡献，这两者都需要真实操作环境，无法靠刷题替代。
- **「练习把东西搞坏」是一条可执行的方法论**：破坏再恢复的过程会强制你暴露并理解控制面的边界情况，这比按教程部署一个能跑起来的应用有效得多。
- **学习路径在向外扩**：从 Kubernetes 五连证走向 PCA 与 Istio，说明可观测性与服务网格正在成为云原生工程师的下一层基础能力。
