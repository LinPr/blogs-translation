# Dapr 完成模糊测试审计

> 原文标题：Dapr completes fuzzing audit
> 原文链接：https://www.cncf.io/blog/2023/06/30/dapr-completes-fuzzing-audit/
> 发布日期：2023-06-30

---

## 核心要点

- Ada Logics 于 2023 年 5–6 月为 Dapr 完成模糊测试（fuzzing）审计，新增 **39 个 fuzzer**，覆盖 Dapr Runtime、Dapr Kit 和 Components-Contrib 三个仓库。
- 39 个 fuzzer 只找出 **3 个问题**，其中 1 个在 Dapr 的日志工具里、1 个在 Go 语言本身、1 个在 Dapr Kit crypto 包的第三方依赖中——这个数量被审计方视为代码库成熟度高的证据。
- 3 个问题都不足以触发安全公告（security advisory），已直接修复。
- 审计把 Dapr 接入了 **OSS-Fuzz**，因此 fuzzer 在审计结束后仍会持续运行，并始终针对最新的 master/main 分支。
- 覆盖的入口包括 Dapr Kit 的 crypto 包（密钥解析与序列化）、Runtime 的 HTTP/gRPC 端点、Components-Contrib 广泛使用的元数据解码、Apache Dubbo 序列化、sidecar injector、Raft 日志处理与访问控制。
- 所有 fuzzer 已开源在 CNCF 的 fuzzing 仓库，并已启动向上游迁移的工作。

## 导读

这是一份模糊测试审计的结项公告，回答的是「给一个已经相当成熟的 Go 项目做大规模 fuzzing，还能挖出什么」。结论有点反直觉：39 个 fuzzer 只找到 3 个问题，而且没有一个是需要发安全公告的严重漏洞。这不是 fuzzing 没用，而是说明 Dapr 的代码基线已经比较干净——审计的价值从「找漏洞」转向了「建立持续运行的防线」。对打算给自己的项目接入 fuzzing 的团队来说，文中 OSS-Fuzz 的集成方式和入口选择更有借鉴意义。

---

Dapr 项目很高兴宣布已完成模糊测试（fuzzing）审计，本次审计新增了 **39 个 fuzzer**，覆盖 Dapr Runtime、Kit 和 Components-Contrib。该审计是 CNCF 通过[模糊测试](https://www.cncf.io/blog/2022/06/28/improving-security-by-fuzzing-the-cncf-landscape/)提升开源云原生项目安全水平这一倡议的一部分。审计由 Ada Logics 在 2023 年 5 月至 6 月期间执行。Ada Logics 团队感谢有机会帮助提升 Dapr 的安全水平，并且对「在创建了如此多 fuzzer 的情况下发现的问题数量之少」印象深刻。这印证了 Dapr 项目代码库编写良好、维护良好。

本次审计的完整报告可在[这里](https://docs.dapr.io/docs/Dapr-june-2023-fuzzing-audit-report.pdf)查看。

## 模糊测试

模糊测试（fuzzing）是发现软件缺陷的一项有价值的技术。在 Go 中，这类缺陷包括空指针解引用、越界 panic、越界范围 panic、内存不足 panic，以及逻辑错误。要用模糊测试来检验软件，需要两样东西：

- 一个模糊测试引擎（fuzzing engine）
- 一个测试桩（test harness）

模糊测试引擎负责生成输入测试用例，并把它们提供给测试桩。用户要做的是搭建好测试桩，把测试用例传给测试桩所要测试的 API。Dapr 用 Go 实现，因此审计人员使用 Go 原生的模糊测试引擎编写测试套件。

模糊测试是保持 CNCF 项目安全与健壮的重要一环，它已经在[多个 CNCF 托管项目](https://www.cncf.io/blog/2023/04/18/cncf-fuzzing-open-source-projects-for-security-and-reliability/)中发现了安全漏洞与可靠性问题。

> 💡 **译注**：为什么 Go 原生 fuzzing 强调「引擎 + 测试桩」这两件事分开？因为引擎只负责变异输入，真正决定覆盖深度的是测试桩——它把随机字节喂给哪个 API、如何断言、如何避免副作用（比如别真去连数据库）。一个写得好的 `FuzzXxx` 函数能让引擎在几分钟内走到深层的解析分支；写得差的话，90% 的输入都在参数校验层被拒绝，跑再多 CPU 小时也没用。审计报告里「39 个 fuzzer」这个数字的意义，其实在于它们各自锁定了一个高暴露面的入口。

## 对 Dapr 做模糊测试

本次审计为 3 个 Dapr 项目新增了 fuzzer：Dapr runtime（github.com/dapr/dapr）、Dapr Kit（github.com/dapr/kit）和 Components-contrib。Ada Logics 首先把 Dapr 接入 [OSS-Fuzz](https://github.com/google/oss-fuzz)——这是 Google 用来大规模运行关键开源项目 fuzzer 的开源项目。完成初始接入后，Ada Logics 编写了 39 个 fuzzer 并把它们加入 Dapr 的 OSS-Fuzz 集成。持续性对一套健壮的模糊测试套件很重要：有些缺陷是在 fuzzer 连续运行数个 CPU 年之后才被发现的。Dapr 的 OSS-Fuzz 集成确保即使审计结束，其 fuzzer 仍会继续运行、持续探索代码库。

这既保证 fuzzer 会在旧代码中测试难以发现的缺陷，也会测试所有新的代码改动，因为 OSS-Fuzz 测试的是范围内 Dapr 项目的最新 master/main 分支。

Ada Logics 为一批复杂且暴露面尤其大的端点编写了 fuzzer，其中一部分包括：

- Dapr Kit 的 crypto 包：密钥解析与序列化。
- Dapr Runtime 的 HTTP/GRPC 端点。
- Components-Contrib 中大量使用的元数据解码。
- Apache Dubbo 序列化。
- Dapr sidecar injector 的请求处理。
- Raft 日志处理。
- 访问控制。

## 发现的问题

fuzzer 共发现 3 个问题：一个在 Dapr 的日志工具中，一个在 Golang 本身，一个在 Dapr Kit crypto 包的第三方依赖中。

3 个问题是一个低得令人印象深刻的数字，说明代码库已达到成熟水平。尽管已经如此成熟，模糊测试仍然有所贡献——它找出了 3 个影响 Dapr 的问题。

fuzzer 发现的这些问题都没有严重到需要发布安全公告，均已就地修复。

## 参与贡献

本次审计的所有 fuzzer 均已开源，最初添加在 [CNCF 的 fuzzing 仓库](https://github.com/cncf/cncf-fuzzing)中，向 Dapr 上游迁移的工作已在[这里](https://github.com/dapr/dapr/pull/6569)启动。我们欢迎在 CNCF-fuzzing 仓库和 Dapr 自己的项目上为 Dapr 的模糊测试工作做贡献。

---

## 总结

- **「问题少」本身就是结论**：39 个 fuzzer、2 个月、3 个问题、0 个安全公告，说明 Dapr 的解析与边界处理逻辑已有较好基础；报告把这一点明确写出来，而不是把审计包装成「挖到了大洞」。
- **持续运行比一次性审计更值钱**：接入 OSS-Fuzz 后 fuzzer 跟随 master/main 长期跑，新代码改动也会被覆盖；审计结束时建立的是一条流水线，不是一份报告。
- **入口选择决定产出**：crypto 密钥解析、HTTP/gRPC 端点、元数据解码、Dubbo 序列化、Raft 日志——都是「外部可控字节直接进入解析器」的位置，这类入口最适合 fuzzing。
- **3 个问题的归属值得注意**：Dapr 自己的日志工具、Go 语言本身、第三方依赖，各占一个。fuzzing 的收益往往外溢到上游，这也是开源项目愿意投入的原因之一。
- **对使用方而言**：这类审计不改变 Dapr 的功能，但可以把它当作评估「项目安全工程成熟度」的一个信号；具体修复细节需以报告与 PR 为准。
