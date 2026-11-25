# Keycloak 完成模糊测试审计

> 原文标题：Keycloak completes fuzzing audit
> 原文链接：https://www.cncf.io/blog/2024/11/19/keycloak-completes-fuzzing-audit/
> 发布日期：2024-11-19
> 原文作者：Adam Korczynski（ADA Logics）

---

## 核心要点

- Keycloak 完成由 CNCF 出资、英国安全公司 Ada Logics 执行的模糊测试审计，并正式接入 Google 的 **OSS-Fuzz**。
- 审计团队为 Keycloak 编写了 **24 个**新的 fuzz harness，全部纳入 Keycloak 的 OSS-Fuzz 构建，在 OSS-Fuzz 基础设施上**持续运行**。
- harness 覆盖两类代码：复杂处理例程，以及依赖第三方服务的逻辑——后者通过在 fuzz 测试中 **mock 第三方服务**来触达。
- 审计过程中发现 **1 处低危崩溃**，已通过上游补丁修复。
- 接入 OSS-Fuzz 意味着审计结束后测试不会停：Keycloak 的代码会在高算力下被持续锤打，抢在攻击者之前暴露缺陷。

## 导读

这是一篇安全审计结项公告，但重点不在「通过了审计」，而在于审计的**产出去哪了**：24 个 harness 被永久并入 OSS-Fuzz，测试从一次性投入变成持续运行的公共基础设施的一部分。文章交代了审计的执行方、资金来源、覆盖范围、发现的问题，以及完整报告的下载地址。想了解 CNCF 项目的安全审计是怎么做的、模糊测试在真实项目上能拿到什么，可以把它当作一份短小的实例记录。

---

Keycloak 项目已完成其模糊测试审计。审计由英国安全公司 Ada Logics 执行，该公司在 fuzz testing 方面有深厚专长，审计由 CNCF 出资。这项审计是 CNCF 通过安全审计对安全的投入的一部分，Keycloak 由此加入了一长串已经接受过模糊测试审计的 CNCF 项目。想进一步了解 CNCF 项目的模糊测试工作，可阅读[这篇博文](https://www.cncf.io/blog/2023/04/18/cncf-fuzzing-open-source-projects-for-security-and-reliability/)。

> 💡 **译注**：fuzzing（模糊测试）与常规单元测试的差别在「输入从哪来」。单元测试的输入是人写的、有明确预期；fuzzing 则让程序自己生成大量畸形、边界、随机组合的输入，只观察一件事——进程会不会崩、会不会断言失败、会不会内存越界。它为什么值得 CNCF 花钱：认证与授权代码的输入面天然极宽（各种畸形 token、极端 header、异常编码），人工枚举根本覆盖不完；而一旦崩溃，往往就对应一个可被远程触发的漏洞。所以 fuzzing 的产出通常不是「文档」，而是「一串能稳定复现崩溃的输入样本」。

这次审计的结果之一是 Keycloak 接入了 [OSS-Fuzz 项目](https://github.com/google/oss-fuzz)——这是 Google 为关键开源项目开发并提供的开源模糊测试计划。被接受的项目可以把自身的 fuzz 测试纳入 OSS-Fuzz 构建，OSS-Fuzz 会用高额算力运行它们，从而放大项目在恶意攻击者之前发现潜在 bug 与漏洞的机会。

下图示意这次审计的落地路径：

{{< figure src="/images/posts/cncf/1039-keycloak-completes-fuzzing-audit/01-fuzzing-audit.svg"
    caption="从 Ada Logics 编写 harness，到并入 OSS-Fuzz 构建后持续运行：审计的产出不是报告，而是长期跑的测试。" >}}

审计过程中，审计团队还为 Keycloak 编写了一套覆盖面很广的模糊测试套件，既针对复杂的处理例程，也针对与第三方服务交互的那部分代码——后者是通过在 fuzz 测试中 mock 这些第三方服务来实现的。审计团队共编写了 24 个新的 harness，并将它们全部加入 Keycloak 的 OSS-Fuzz 集成，使其在 OSS-Fuzz 基础设施上持续运行。随后，审计团队评估了 OSS-Fuzz 的反馈，根据这些反馈调整并改进 fuzz 测试，还为部分 fuzz 测试补充了种子语料库（seed corpus）。

> 💡 **译注**：为什么要专门 mock 第三方服务？因为 fuzzing 需要「可重复、可隔离」的执行环境。如果 harness 一跑就去连真实的外部服务，那结果既不可复现（网络抖动、对端状态变化），也无法把算力开大（每个用例都产生真实调用）。mock 掉对端之后，第三方交互代码才变成可以被高频调用的纯本地路径——这也是很多项目的 fuzz 覆盖率卡在「只测纯函数」的原因：不是不想测，是没有把外部依赖切开。

审计期间的 fuzz 测试发现了 1 处低严重度的崩溃，审计团队通过上游补丁完成了修复。借助 Keycloak 与 OSS-Fuzz 的集成，其 fuzz 测试在审计结束后会继续测试 Keycloak 代码。

审计的完整报告可在[这里](https://github.com/keycloak/keycloak-community/blob/main/security-audit/2024-11-8_fuzzing_audit.pdf)获取。

---

## 总结

- **审计的价值在「留下什么」**：报告会过期，24 个并入 OSS-Fuzz 的 harness 不会——它们把一次性的安全投入转成了持续运行的回归防线。
- **只发现 1 处低危崩溃，不代表审计没价值**：fuzzing 的收益是长尾的，真正的产出是覆盖率和「已接入持续运行」这两个能力项。
- **mock 第三方服务是扩展 fuzz 覆盖面的关键手法**，否则测试只能停留在不依赖外部状态的纯处理逻辑上。
- **CNCF 的出资模式值得注意**：由基金会出钱、外部专精公司执行、产出回馈上游并接入公共基础设施（OSS-Fuzz），是一条可复制的开源安全路径。
- **适用边界**：fuzzing 擅长发现崩溃、内存安全、断言失败这类「硬故障」，对逻辑越权、业务规则绕过这类问题帮助有限，仍需配合威胁建模与人工审计。
