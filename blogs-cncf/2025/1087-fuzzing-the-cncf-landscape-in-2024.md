# 2024 年 CNCF 全景的模糊测试（fuzzing）进展

> 原文标题：Fuzzing the CNCF landscape in 2024
> 原文链接：https://www.cncf.io/blog/2025/01/13/fuzzing-the-cncf-landscape-in-2024/
> 发布日期：2025-01-13
> 原文作者：Chris Aniszczyk（CNCF）、Adam Korczynski（Ada Logics）、David Korczynski（Ada Logics）

---

## 核心要点

- 2024 年 OSS-Fuzz 在 CNCF 项目里以**每月约 10 个 bug** 的稳定速率发现问题，全年报告 60 多个，多数集中在后半年。
- 内存不安全语言的项目仍然占据问题榜首：全年修复约 **50 个** issue，且这些项目**占 CNCF 全部问题的一半**——考虑到它们数量更少，其 bug 密度显著更高。
- 2024 年完成 **3 项** fuzzing 审计（Lima、Keycloak、OpenTelemetry Collector），第 4 项在进行中；三个项目分别接入 **8 / 24 / 49 个** fuzz 测试。
- 审计结束并不等于发现问题结束：Keycloak 的 fuzzer 在审计完成后继续运行，抓到一个 **CVSS 7.1** 的 REDoS（正则表达式拒绝服务）漏洞；cert-manager 的 fuzzer 则发现恶意 PEM 输入可导致严重降速。
- 近五年 OSS-Fuzz 在 CNCF 项目里累计报告超过 **2000 个**已验证 issue，其中内存安全语言项目接近 **800 个**；新问题的发现速率自 2023 年初起放缓。
- OSS-Fuzz 已为 CNCF 的 fuzz harness 累计运行**数万 CPU 小时**；下一步是用 LLM 自动生成 fuzz harness（[oss-fuzz-gen](https://github.com/google/oss-fuzz-gen)）。

## 导读

模糊测试（fuzzing）是安全审计里性价比最高、也最容易被忽视的一环：它不需要理解业务语义，只要把海量畸形输入灌进 API，就能撞出崩溃、挂起和资源耗尽。这篇文章是 CNCF 2024 年 fuzzing 工作的年度复盘，由 CNCF 的 CTO 与 Ada Logics 的两位研究者共同撰写。它先解释为什么把整套工作建在 Google 的 OSS-Fuzz 之上（规模、自动化、语料维护），再逐个讲 2024 年完成的三个审计（Lima、Keycloak、OpenTelemetry Collector）各自接入了多少测试、发现了什么，然后用数据回答一个更有意思的问题：内存安全的语言是不是真的更少 bug。最后是两个「审计结束后才被发现」的漏洞案例，以及 OSS-Fuzz 正在做的 LLM 自动生成 harness 的方向。

---

CNCF 通过一系列举措为旗下项目维持着高水平的安全性，例如安全审计、供应链评估和安全自动化工作。本文将回顾 CNCF 的 fuzzing 举措及其在 2024 年的成效。

Fuzzing 是一种通过向给定 API 或代码库执行海量任意输入来发现安全与可靠性缺陷的技术。我们此前写过 fuzzing [CNCF 项目全景](https://www.cncf.io/blog/2022/06/28/improving-security-by-fuzzing-the-cncf-landscape/)的影响，以及 [2023 年](https://www.cncf.io/blog/2023/11/07/cncf-fuzzing-updates-2023/) CNCF Fuzzing 成效的详细更新。此外，CNCF Fuzzing 还发布了一本[深入的 fuzzing 手册](https://github.com/cncf/tag-security/blob/main/community/resources/security-fuzzing-handbook/handbook-fuzzing.pdf)，详细说明 fuzzing 是什么、如何应用。

> 💡 **译注**：为什么一个开源基金会要专门做 fuzzing，而不是只做代码审计？因为这两件事的产出物性质不同。审计的产物是一份报告，它在某个时间点有效，之后随代码演进逐渐过期；fuzz harness 的产物是一段可以持续运行的测试资产，一旦接入 OSS-Fuzz 就会每天跟着主干跑。换句话说，审计是资本支出，fuzzing 是运营支出——后者才可能跟上 CNCF 项目每周都在合并的代码量。

为一个项目管理 fuzzing 可以是一件繁琐而庞杂的工作。项目的 fuzz harness 越多，运行这些 fuzz 测试所需的时间或硬件资源就越多。fuzzer 会不断积累语料（corpus），项目需要以动态的方式长期管理它，因为每次跑 fuzz 测试它都可能变化。最后，fuzzer 还可能在其目标源码中发现崩溃，项目团队需要评估并有可能修复它们。

我们把 CNCF 的 fuzzing 工作建立在 OSS-Fuzz 之上。OSS-Fuzz 是一项持续运行的 fuzzing 服务，以 GitHub 项目的形式托管在[这里](https://github.com/google/oss-fuzz)，由 Google 运营。关键开源项目可以接入 OSS-Fuzz，并指示它构建和运行自己的 fuzz 测试。这样做能获得两个层面的好处：1）OSS-Fuzz 用数千个 CPU 核以规模化方式运行这些 fuzz 测试，使测试探索代码的速度远快于开发者在本地机器上一个一个地跑；2）OSS-Fuzz 在后台以全自动方式管理整个 fuzzing 工作流——从运行测试、优化累积的语料到通知维护者发现了什么（优化过程称为「pruning」）。运行 fuzz 测试的工作流可能很复杂，而且随着测试数量增加会越来越复杂。

下图示意一个项目接入 OSS-Fuzz 之后，工作流被托管到了哪些环节：

{{< figure src="/images/posts/cncf/1087-fuzzing-the-cncf-landscape-in-2024/01-oss-fuzz-pipeline.svg"
    caption="项目只需提交 fuzz harness 与构建脚本，构建、规模化运行、语料 pruning、崩溃去重与通知都由 OSS-Fuzz 承担——这是 CNCF 能把 fuzzing 铺到几十个项目的前提。" >}}

大量 CNCF 项目通过 OSS-Fuzz 运行 fuzzing 套件，而且每年都有更多 CNCF 项目接入 OSS-Fuzz。为给出一个大致规模，原文附有一张时间线，列出当前已接入 OSS-Fuzz 的 CNCF 项目以及它们完成接入的时间。

## CNCF Fuzzing 审计

CNCF 项目在其毕业流程的不同阶段都会接受专门的 fuzzing 审计，从 sandbox 阶段一直到毕业之后。在一次 CNCF fuzzing 审计中，审计方会评估项目现有的 fuzzing 工作，找出需要改进的地方，然后由审计团队实施这些改进。

2024 年我们完成了三项 fuzzing 审计，第四项正在进行中。第一项审计针对 Lima——CNCF 旗下用于启动虚拟机的命令行工具。在这次审计中，Lima 接入了 OSS-Fuzz，其 fuzzing 套件新增了 8 个 fuzz 测试。这些 fuzzer 在第三方解析库中发现了若干 bug，并且在审计结束之后仍在持续发现崩溃。Lima fuzzing 审计的报告可以在[这里](https://github.com/lima-vm/lima/blob/master/docs/reports/Ada-Logics-Lima-fuzzing-audit-2024.pdf)找到。第二项审计针对 Keycloak——一个在生产环境中被广泛用于管理应用与服务身份和访问的项目。审计的结果是 Keycloak 接入 OSS-Fuzz，共 24 个 fuzzer，覆盖 Keycloak 中差异极大的各类 API，从解析例程到需要结构化随机化与大量 mock 的目标。审计期间，这些 fuzzer 只发现了一个问题；然而在审计完成、fuzzer 运行更长时间之后，其中一个 fuzzer 在一处正则表达式中发现了一个高危安全漏洞——它可能通过耗尽系统资源导致拒绝服务。Keycloak fuzzing 审计的报告见[这里](https://www.cncf.io/blog/2024/11/19/keycloak-completes-fuzzing-audit/)。第三项审计针对 OpenTelemetry Collector，审计方将其接入了 OSS-Fuzz，为其核心仓库和[collector-contrib 仓库](https://github.com/open-telemetry/opentelemetry-collector-contrib)新增了 49 个 fuzz 测试。OpenTelemetry fuzzing 审计的报告见[这里](https://opentelemetry.io/blog/2024/fuzzing-audit-results/)。

下图把这三项审计的投入（接入的 fuzz 测试数）放在一起对比：

{{< figure src="/images/posts/cncf/1087-fuzzing-the-cncf-landscape-in-2024/02-audits-2024.svg"
    caption="2024 年三项审计的 fuzz 测试接入量：Lima 8 个、Keycloak 24 个、OpenTelemetry Collector 49 个（核心仓库 + collector-contrib）；第四项审计当时仍在进行。" >}}

## 发现

本节我们来看 CNCF 项目在其 OSS-Fuzz fuzz 测试中发现的问题。数据提取自 OSS-Fuzz 的 bug 跟踪系统 <https://issues.oss-fuzz.com/>：我们按项目名检索，并提取 OSS-Fuzz 报告的全部 issue。我们剔除了与构建失败相关的 issue——这类情况指 OSS-Fuzz 无法成功构建项目构建脚本中的所有 fuzzer。OSS-Fuzz 报告的 issue 可能包含由 flake（偶发不稳定）引起的误报，或在该项目威胁模型下并不成立的「bug」。我们估计，在「不属于安全或可靠性缺陷」这个意义上，误报约占数据集的 20%。

下面我们给出两组数据，每组由三张图组成。第一组中，第一张图是 2024 年全年在所有 CNCF 项目中发现的问题；第一组的第二张图是 2024 年全年在两个运行在 OSS-Fuzz 上的内存不安全 CNCF 项目中发现的问题；第一组的第三张图是 2024 年全年在所有内存安全 CNCF 项目中发现的问题。

第二组由三张类似的图组成，覆盖 2019 年到 2024 年 12 月。

在下面的图中，「New」表示 OSS-Fuzz 中当前处于打开状态的 issue 数量，「Verified」表示已被验证不再复现的 issue 数量，也就是该数据集内已修复的问题数量。

### 2024 年全年发现的问题

#### 2024 年全年在所有 CNCF 项目中发现的问题

整个 2024 年，OSS-Fuzz 以每月 10 个 bug 的稳定速率在 CNCF 项目中发现缺陷。

#### 内存不安全

与往年一样，内存不安全的语言继续占据「OSS-Fuzz 报告 issue 最多」的榜首。下图展示了已接入 OSS-Fuzz 的内存不安全 CNCF 项目中的 OSS-Fuzz issue：2024 年全年修复了约 50 个 issue，还有一些未修复的处于打开状态。这些项目占了 CNCF 项目全部已发现 issue 的一半，从 bug 密度的角度看，这个比例偏高——毕竟内存不安全的项目数量比内存安全的项目少得多。

#### 内存安全项目

内存安全语言中发现的问题数量也不容小觑。在整个 CNCF 项目中，OSS-Fuzz 在 2024 年全年报告了略多于 60 个 issue，其中多数是在下半年发现的。

### 有史以来的问题

上面展示的是 2024 年的问题。本节我们回顾过去五年的情况。

#### 所有 CNCF 项目

过去五年间，OSS-Fuzz 在 CNCF 项目中报告了超过 2000 个已验证 issue。新问题的发现从 2023 年初到 2024 年底有所放缓，而 2022 年是 CNCF 项目中新问题发现非常高产的一年。

#### 内存不安全

过去五年里，内存不安全的项目一直是 fuzzing 发现问题最多的项目。自 2022 年初以来，新问题的发现速度有所下降。尽管如此，这两个项目在首次接入 OSS-Fuzz 多年之后，仍在从 fuzzing 中获益。

#### 内存安全项目

下图展示了 OSS-Fuzz 在内存安全的 CNCF 项目中报告的 issue。Fuzzing 仍在内存安全的 CNCF 项目里持续发现问题，累计约 800 个。从图上可以看到，多数内存安全项目是在 2021 年底接入的；从那时到 2023 年初，fuzzing 大约发现了 400 个 issue，此后进展放慢。这很合理：随着每个项目被持续 fuzzing，我们预期每个项目被发现的问题数量会下降。

## 2024 年 CNCF fuzzer 发现的部分安全漏洞

2024 年我们多次看到，在完成 fuzzing 安全审计之后，不同 CNCF 项目的 fuzz harness 仍在各自项目中发现了安全漏洞。这说明把 CNCF 生态的 fuzzing 工作建在 OSS-Fuzz 之上是有价值的：fuzzer 可以持续运行，包括在一次主动合作结束之后。下面我们重点介绍两个案例，都是 fuzzer 在 fuzzing 审计完成后发现的安全漏洞。第一个是 Cert-Manager，它在[自身的安全审计](https://cert-manager.io/announcements/2024/03/18/cert-manager-security-audit/)期间搭起了一套 fuzz 测试。第二个是 Keycloak，其[ fuzzing 审计](https://www.cncf.io/blog/2024/11/19/keycloak-completes-fuzzing-audit/)中的一个 fuzzer 在我们完成审计之后立刻发现了一个安全漏洞。

**Cert-Manager：解析特制 PEM 输入时可能导致降速 / DoS**

一个 fuzzer 在 Cert-Manager 中发现了一个漏洞：攻击者可以让 Cert-Manager 在处理 PEM 数据时变慢。攻击者需要让 Cert-Manager 处理其恶意构造的 PEM 数据，进而使 Cert-Manager 显著变慢。这可能阻止集群中的其他用户使用 Cert-Manager；因此，只要攻击者持续发送少量会让 Cert-Manager 变慢的请求，就能对其他用户造成拒绝服务。

Fuzzing 特别擅长发现这类漏洞，因为它的根因位于一段复杂的解析例程中。有意思的是，OSS-Fuzz 并没有把这个问题报告为指向某一行代码的单点故障。原因在于，这个漏洞并不是由某一行代码上的 panic 触发的。相反，OSS-Fuzz 检测到的是：某个测试用例在 OSS-Fuzz 运行环境中能够稳定地耗费超过 60 秒才处理完。因此，通过监控执行时间，OSS-Fuzz 得以把它报告为一个真实的阳性发现。

GHSA：<https://github.com/cert-manager/cert-manager/security/advisories/GHSA-r4pg-vg54-wxx4>

**Keycloak：恶意搜索查询触发的 REDoS**

就在我们完成 [Keycloak 的 fuzzing 审计](https://www.cncf.io/blog/2024/11/19/keycloak-completes-fuzzing-audit/)之后，Keycloak 的一个 fuzzer 在 `SearchQueryUtils` 类中发现了一个 REDoS。该漏洞可让恶意行为者以精心构造的字符串调用这个有漏洞的方法，从而耗尽系统资源，使其他用户无法使用任何系统资源。

该漏洞为高危，CVSS 评分 7.1，详情可见：<https://github.com/advisories/GHSA-wq8x-cg39-8mrr>。

## 结论

Fuzzing 在持续为 CNCF 全景的安全态势带来正面影响，不断发现同时具有可靠性与安全性意义的新代码级问题。截至 2024 年底，OSS-Fuzz 已为 CNCF 的 fuzzing harness 运行了数万 CPU 小时，并报告了 2000 多个各类崩溃。这些成果得益于 fuzzing 社区多年构建并改进的最先进 fuzzing 引擎与技术，也离不开为相关项目编写 fuzz harness 的大量人工投入。OSS-Fuzz 处于开源 fuzzing 的中心，迄今已通过发现数千个崩溃对 CNCF 全景产生了很大影响。与此同时，新的举措正在酝酿，目标是进一步提升开源 fuzzing 的成果。例如，OSS-Fuzz 正在 <https://github.com/google/oss-fuzz-gen> 上研发由 LLM 驱动的能力，以自动构建 fuzz harness，目标是让接入项目也能用上。CNCF 项目只要接入 OSS-Fuzz，就能从 fuzzing 的新用法中受益；OSS-Fuzz 的改进往往只需项目在集成文件里做极少甚至零改动即可获得。我们很期待看到 fuzzing 在 2025 年继续影响 CNCF 项目。

---

## 总结

- **别把「审计完成」当成终点。** 文章最有说服力的两个案例都发生在审计之后：Keycloak 的 24 个 fuzzer 在审计期只报 1 个问题，审计结束、跑得更久之后才抓到 CVSS 7.1 的 REDoS。持续性才是 fuzzing 的核心价值，一次性交付的只有 harness。
- **内存不安全项目的 bug 密度问题被数据坐实。** 两个项目占了一半的 issue——这个数字比「内存安全语言更安全」的口号更有说服力，因为它把分母（项目数量）也摆出来了。
- **问题发现速率下降不等于风险下降。** 从 2022 到 2024 的曲线在放缓，作者的解释是「每个项目被 fuzz 得越久，剩下的越难撞」。这是饱和效应，但对读者更实用的推论是：**新接入的项目**往往能在头一两年挖出最多东西。
- **时间维度也能当判据。** cert-manager 那个漏洞不是 panic，而是「某个用例超过 60 秒」被 OSS-Fuzz 判为阳性。这说明超时监控本身就是一类检测器，写 harness 时不要只看进程是否崩溃。
- **接入成本低是整篇文章的隐含结论。** 项目侧只需要提供 harness 与构建脚本，规模化的算力、语料维护、去重和通知都由 OSS-Fuzz 承担。对想开始做 fuzzing 的团队，这也是最低门槛的起步路径。
- 一句话：把 fuzz harness 交给一个会持续跑的公共基础设施，比每年做一次安全审计更接近「真的在防守」。
