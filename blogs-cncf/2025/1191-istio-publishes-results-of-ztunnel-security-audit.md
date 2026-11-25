# Istio 公布 ztunnel 安全审计结果

> 原文标题：Istio publishes results of ztunnel security audit
> 原文链接：https://www.cncf.io/blog/2025/04/23/istio-publishes-results-of-ztunnel-security-audit/
> 发布日期：2025-04-23

---

## 核心要点

- 审计由 [Trail of Bits](https://www.trailofbits.com/) 执行、[OSTIF](https://ostif.org/) 协调、CNCF 出资，结果**无任何代码漏洞类发现**；3 项发现（1 项中危、2 项信息级）均指向外部因素：软件供应链与测试覆盖。
- 评价原话是「ztunnel 的代码库编写良好、结构清晰」——对一个用 Rust 从零重写的数据面来说，这是最关键的结论。
- 审计范围限定在 ambient 模式新增代码：**L4 授权、入站请求代理、传输层安全（TLS）、证书管理**；waypoint proxy 仍是 Envoy，已有独立审计，不在本次范围内。
- 3 项发现分别落地为三项具体修复：用 **Dependabot** 自动化依赖更新、替换两个单一维护者/无维护的 crate、为 HTTP `Forwarded` 头**自写解析器并配 fuzzing harness**。
- 论据侧还有性能数据：ztunnel 提供比 IPsec、WireGuard 这类内核数据面更高的 TCP 吞吐，且性能在最近 **4 个版本内提升了 75%**。
- 项目的目标明确写成「默认在每个 Kubernetes 集群中安装都是安全的」，安全审计是这个目标的一环，而不是可选项。

## 导读

这是一篇安全审计结果公告：它回答的是「ztunnel 这个用 Rust 从零重写的数据面，到底经不经得起第三方审查、查出了什么、怎么修的」。可读的价值在于三点——审计范围的划法（为什么只查 ambient 新增代码而不查 Envoy）、三项发现的性质（为什么都算不上漏洞）、以及每一项发现如何变成可验证的代码动作（Dependabot、换 crate、自写 fuzz 过的解析器）。文中还顺带给出性能结论，说明这个组件在设计上并不需要在吞吐与安全之间做取舍。

---

ztunnel 安全审计尘埃落定，结果令人满意。

Istio 的 ambient 模式把服务网格拆成两个不同的层：L7 处理层（「[waypoint proxy](https://istio.io/latest/docs/ambient/usage/waypoint/)」），仍由传统的 Envoy proxy 驱动；以及一个安全覆盖层（「zero-trust tunnel」或「[ztunnel](https://github.com/istio/ztunnel)」），它是[一套全新的代码库](https://istio.io/latest/blog/2023/rust-based-ztunnel/)，用 Rust 从底层开始重写。

我们的意图是让 ztunnel 项目在每一个 Kubernetes 集群里默认安装都是安全的；为此，它必须既安全又高性能。

我们此前已经全面展示了 ztunnel 的性能，表明它是[在 Kubernetes 中实现零信任安全网络的最高带宽方式](https://istio.io/latest/blog/2025/ambient-performance/)——提供比 IPsec、WireGuard 这类内核数据面更高的 TCP 吞吐——并且它的性能在过去 4 个版本中提升了 75%。

今天，我们很高兴为 ztunnel 的安全性提供验证，公布由 [Trail of Bits](https://www.trailofbits.com/) 执行的[代码库审计结果](https://ostif.org/wp-content/uploads/2025/04/Istio-Ztunnel-Final-Summary-Report-1.pdf)。

我们要感谢[云原生计算基金会](https://cncf.io/)为这项工作出资，感谢 [OSTIF 的协调](https://ostif.org/istio-ztunnel-audit-complete/)。

## 范围与整体发现

Istio 曾在 [2020 年](https://istio.io/latest/blog/2021/ncc-security-assessment/)和 [2023 年](https://istio.io/latest/blog/2023/ada-logics-security-assessment/)接受过评估，Envoy proxy 也[接受过独立评估](https://github.com/envoyproxy/envoy#security-audit)。本次审查的范围是 Istio ambient 模式中的新代码，即 ztunnel 组件：具体是 L4 授权、入站请求代理、传输层安全（TLS）与证书管理相关的代码。

审计方表示「ztunnel 代码库编写良好、结构清晰」，并且**没有与代码漏洞相关的发现**。他们的三项发现——一项中危、两项信息级——都是关于外部因素的建议，涉及软件供应链与测试。

下图是 ambient 模式的两层结构与本次审计的边界：

{{< figure src="/images/posts/cncf/1191-istio-publishes-results-of-ztunnel-security-audit/01-ambient-layers.svg"
    caption="ambient 的两层结构：ztunnel 负责 L4 授权与 mTLS，waypoint 才做 L7；审计只覆盖两侧 ztunnel 的 Rust 代码，Envoy 侧沿用已有评估。" >}}

## 处理方式与改进建议

### 改进依赖管理

审计当时，ztunnel 依赖项的 [cargo audit](https://crates.io/crates/cargo-audit) 报告显示有三个版本存在当前的安全公告。并没有证据表明 ztunnel 依赖中任何有漏洞的代码路径可以被触达，而且维护者会定期把依赖更新到最新的合适版本。为把这件事做得更顺，我们[采用了 GitHub 的 Dependabot](https://github.com/istio/ztunnel/pull/1400) 做自动化更新。

审计方指出，ztunnel 依赖链中可能存在无人维护或由单一维护者维护的 Rust crate。这在 Rust 生态（事实上整个开源世界）中是常见状况。我们替换了被明确点出的两个 crate。

### 增强测试覆盖

Trail of Bits 团队发现 ztunnel 的大部分功能测试得不错，但识别出一些未被 [mutation testing](https://mutants.rs/) 覆盖的错误处理代码路径。

我们评估了这些建议，发现这些结果所凸显的覆盖缺口落在测试代码上，以及不影响正确性的代码上。

虽然 mutation testing 有助于识别可改进之处，但目标并不是做到「报告返回零结果」。在很多预期场景下，变异并不会触发测试失败，例如没有「正确」结果的行为（如日志消息）、只影响性能不影响正确性的行为（在工具感知范围之外度量）、有多条路径达到同一结果的代码，或者仅用于测试的代码。测试与安全是 Istio 团队的核心优先事项，我们在持续改进测试覆盖——用 mutation testing 这类工具，也通过[开发新的方案](https://blog.howardjohn.info/posts/ztunnel-testing/)来测试 proxy。

### 加固 HTTP 头解析

此前用一个第三方库来解析 HTTP [Forwarded](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Forwarded) 头的值，该头可能出现在发往 ztunnel 的连接上。审计方指出，头解析是常见的攻击面，并表达了对我们所用库未做 fuzz 测试的担忧。考虑到我们只用一个库解析一个头，我们[为 Forwarded 头自写了解析器](https://github.com/istio/ztunnel/pull/1418)，并配套一个 fuzzing harness 来测试它。

> 💡 **译注**：为什么「只解析一个头」也要自写解析器？因为依赖的信任成本与代码量无关，而与「它能否被攻击者直接触达」有关。`Forwarded` 头的值完全由对端控制，解析器就在最外层信任边界上，任何越界、死循环或未定义行为都直接成为远程攻击面。用一个只在这个位置被调用、且未做过 fuzz 的通用库，等于把一整个通用解析器的攻击面接进来只为了一个字段的语法；而写一个只支持该头文法的专用解析器，代码量小到可以被穷举 fuzz，责任边界也变得清晰。审计方点出这一点，本质上是在说：攻击面应由「你实际需要的语法」决定，而不是「库碰巧支持多少」。

## 参与其中

凭强劲的性能与已经得到验证的安全性，ambient 模式持续推动着服务网格设计的技术前沿。我们鼓励你现在就试一试。

如果你想参与 Istio 的产品安全工作，或者成为 maintainer，我们非常欢迎！加入[我们的 Slack 工作区](https://slack.istio.io/)或[我们的公开会议](https://github.com/istio/community/blob/master/WORKING-GROUPS.md)，提出问题，或了解我们正在为保持 Istio 安全做些什么。

---

## 总结

- **「没有代码漏洞类发现」是这次审计最有信息量的一句话。** 1 项中危 + 2 项信息级，全部指向供应链与测试，而非 L4 授权、TLS、证书管理这些核心逻辑——这正是审计范围所覆盖的部分，因此结论可以直接用于判断 ztunnel 的默认安装风险。
- **审计范围的划法本身就是一种结论。** 只查 ambient 新增代码、不含 Envoy，依据是 Envoy 已有独立评估。这意味着本次结果不能外推到 waypoint proxy 的行为，如果你的 L7 策略复杂，那部分风险仍由 Envoy 的审计历史承担。
- **三项发现都变成了可验证的代码动作。** Dependabot 自动化依赖更新、替换两个 crate、自写并 fuzz `Forwarded` 解析器——这类「发现 → PR」的闭环，比发现清单本身更能说明项目的响应能力。
- **mutation testing 的零结果是不可达目标，这点值得记住。** 项目明确说明日志、纯性能代码、多路径等价代码都不会被变异杀死，因此覆盖率报告需要人读，不能当成 KPI。
- 一句话：一个明确以「默认可安装」为目标的组件，用第三方审计把「我们认为它安全」换成了「有人验证过它安全」。
