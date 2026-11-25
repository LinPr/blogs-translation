# Lima 完成模糊测试审计

> 原文标题：Lima completes fuzzing audit
> 原文链接：https://www.cncf.io/blog/2024/10/10/lima-completes-fuzzing-audit/
> 发布日期：2024-10-10
> 原文作者：Adam Korczynski、Jan Dubois

---

## 核心要点

- Lima 是 CNCF sandbox 项目，用于启动带自动文件共享与端口转发的虚拟机；它已完成一次模糊测试审计（fuzzing audit）。
- 审计的直接产出是把 Lima 接入 Google 的 OSS-Fuzz，为代码库中多个 package 补上了 fuzz 覆盖。
- OSS-Fuzz 会持续拿 Lima 最新源码构建 fuzzer 并用大量算力运行，因此缺陷即使在依赖里也能在发版前被发现。
- fuzzer 在第三方库中发现了若干问题：处理 YAML 解析的依赖出现多次崩溃，还连带引发了一场「为什么 Lima 要引入三个 YAML 库」的讨论。
- Lima 自有的底层镜像处理库在镜像转换例程中也发现了崩溃；项目已在 GitHub 开公开 tracker 跟进。
- OSS-Fuzz 集成与 fuzz 测试的构建文件都放在 Lima 自己的仓库里，由项目自行维护后续新增的 fuzz 测试。

## 导读

这是一篇项目进展通报：Lima 在 Adalogics 的协助下完成了模糊测试审计，把 fuzzer 接进了 OSS-Fuzz 的持续运行体系。文中交代了三件事——做了什么（补覆盖、接持续运行）、发现了什么（YAML 解析依赖与镜像转换例程的崩溃）、以及结果怎么跟踪（公开 issue tracker 与审计报告）。篇幅不长，但清楚地展示了 CNCF 项目引入 fuzzing 之后实际能换来什么：不是一份报告，而是一条会一直跑下去的测试流水线。

---

Lima 是 CNCF 的 sandbox 项目，用于启动带自动文件共享与端口转发的虚拟机，它最近完成了一次模糊测试审计。作为审计的一部分，Lima 接入了 Google 的 OSS-Fuzz 项目，并为 Lima 代码库中多个 package 增加了 fuzz 覆盖。OSS-Fuzz 是 Google 提供的一项服务，用大量算力持续运行关键开源项目的 fuzzer。OSS-Fuzz 还负责这些基础设施工作：针对接入项目的最新源码树构建 fuzzer，把崩溃报告给 maintainer，并在无法再复现时自动把问题标记为已修复。因此，OSS-Fuzz 会定期用 Lima 的最新源码构建其 fuzzer，并以富余算力运行。这样一来，如果缺陷进入了 Lima 代码库——无论是直接引入还是来自某个依赖——OSS-Fuzz 都能在缺陷进入正式发布之前把它拦住。

> 💡 **译注**：fuzzing 与单元测试的根本差别在于「谁来决定输入」。单元测试的输入是人写的，只能覆盖作者想到的情况；fuzzer 会自己生成畸形、超长、结构错乱的输入去撞解析器和转换例程，专挑「没被想到的分支」。文中 Lima 的问题恰恰出在 YAML 解析与镜像转换这两类代码上——它们都在处理外部数据，是典型的攻击面。把 fuzzer 接入 OSS-Fuzz 的意义也不是「跑一次审计」，而是让这条流水线跟着每次提交一直跑，把「偶然修掉一个 bug」变成「持续不再引入这类 bug」。

Lima 的 OSS-Fuzz 集成构建文件与 Lima 的 fuzz 测试都存在于 Lima 自己的仓库中，因此项目本身可以管理构建过程以及未来新增的 fuzz 测试。

执行本次审计的 Ada Logics 为 Lima 中的多个 package 补上了 fuzz 覆盖。这些 fuzzer 在第三方库中发现了若干问题，在为处理 YAML 解析的依赖里发现了多次崩溃。巧的是，这些崩溃引发了一场[讨论](https://github.com/lima-vm/lima/issues/2597)：Lima 为什么要引入三个不同的库来处理 YAML。fuzzer 还在 Lima 自有的底层镜像处理库的镜像转换例程中发现了崩溃。

Lima 已为审计带来的这些崩溃开了一个[公开 tracker](https://github.com/lima-vm/lima/issues/2650)。此外，Ada Logics 也发布了一份关于本次审计的[报告](https://github.com/lima-vm/lima/blob/master/docs/reports/Ada-Logics-Lima-fuzzing-audit-2024.pdf)，可以在这里找到。

随着模糊测试审计完成，Lima 加入了众多已经把 fuzzing 纳入测试工作、并接入 OSS-Fuzz 的 CNCF 项目之列。其他值得一提的项目包括 Kubernetes、containerd、Helm、Dapr、Envoy、Vitess 与 Linkerd。CNCF 一直在推动其生态内的采纳工作，这一努力在 sandbox 与 graduated 项目中都发现了缺陷与漏洞。

---

## 总结

- **接入 OSS-Fuzz 比一次审计更有价值**：审计是一次性的，接入之后每次提交都会重新构建并运行 fuzzer，缺陷可能在进入发布前就被拦下。
- **发现的问题集中在「处理外部数据」的代码上**：YAML 解析依赖与镜像转换例程，正是输入不可控、最容易被畸形数据打穿的地方。
- **顺带暴露了架构问题**：三个 YAML 库并存这件事，是崩溃把维护者引过去才被认真讨论的——fuzzing 常常不只报 bug，还报设计债。
- **维护权留在项目内**：构建文件与 fuzz 测试放在 Lima 自己的仓库，意味着新增覆盖不需要等外部机构排期。
- **Lima 站在一条成熟路径上**：Kubernetes、containerd、Helm、Dapr、Envoy、Vitess、Linkerd 都已经在这条路上，说明 CNCF 生态的 fuzzing 基础设施是可复用的。
- 一句话概括：这次审计换来的不是一个「已修完」的结论，而是一条会持续运行的测试流水线和一个公开的缺陷跟踪入口。
