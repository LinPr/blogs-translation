# 与 CEO 的问答：Grafana Labs 为何改许可证

> 原文标题：Q&A with Grafana Labs CEO Raj Dutt about our licensing changes
> 原文链接：https://grafana.com/blog/qa-with-our-ceo-on-relicensing/
> 发布日期：2021-04-21

---

## 核心要点

- 时机没有单一触发点：Grafana Labs 内部讨论这个话题已经多年，其他人转向 SSPL 只是让收到的询问变多，促使他们「做出决定、继续往前」。
- 选 AGPLv3 而非 SSPL 的决定性理由是 OSI 认可——用非 OSI 许可证的公司「很难自称开源公司」。
- 未修改的分发不受影响；Red Hat OpenShift、Cloud Foundry 这类已经把 Grafana 源码开出去的项目不存在问题。
- AWS 因与 Grafana Labs 有 AMG 的商业合作而不受此次变更影响；其他 XaaS 提供商需自行遵守 AGPLv3。
- 无法接受 AGPL 的用户有三条退路：留在旧版 Apache 版本、改用 Grafana Cloud、或者在**不修改代码**的前提下使用免费的、专有许可的 Enterprise 编译版。
- 最坏情况设想被明确写出：多家公司联合 fork 并另立基金会；Grafana Labs 认为概率很低，防御靠社区关系、团队与商标。

## 导读

这是许可证变更公告的配套问答，回答的是「公告里没写透的那些问题」：为什么是现在、为什么不是 SSPL、会不会影响采用率、fork 了怎么办、云厂商怎么办、以及最坏能坏到什么程度。Raj Dutt 的回答给出了一条清晰的取舍逻辑：宁可放弃 SSPL 那种更强的法律保护，也要留在 OSI 认可的许可证体系内，因为「开源公司」这个身份本身就是资产。读完你会对 AGPL 在实际合规中的边界有一个可操作的判断——尤其是「不修改就用 Enterprise 编译版」这条很多人不知道的退路，以及 Grafana Labs 自己承认的、关于 fork 与「hypocrisy」质疑的正面回应。

---

*当 Grafana Labs 的 CEO 兼联合创始人 Raj Dutt 向团队宣布公司会把[核心开源项目从 Apache 2.0 重新许可为 AGPLv3](https://grafana.com/blog/2021/04/20/grafana-loki-tempo-relicensing-to-agplv3/?pg=qa-with-our-ceo-on-relicensing&plcmt=in-text) 时，他开放了讨论，并鼓励有任何进一步问题的人直接来找他。我们相信诚实与透明，所以从 Grafanistas 那里收集了尖锐的问题，由 Raj 在这篇公开 Q&A 中作答。*

## 为什么是现在？有没有什么具体事件触发了这次变更？

时机到了。正如我之前公开说过的，这个话题我想了好几年。最近其他人转向 SSPL 让收到的询问变多了，我们想做个决定，然后往前走。

## 为什么偏偏是 AGPL？为什么不是 SSPL？看看 MongoDB 和 Elastic 的趋势，我很好奇你们为什么没选 SSPL。

我们相信开源，也无意去重新定义开源的含义。

[AGPLv3](https://opensource.org/licenses/AGPL-3.0) 是一个 [OSI 认可的许可证](https://opensource.org/licenses/alphabetical)，满足自由与[开源](https://opensource.org/osd)软件的全部标准。SSPL 不是 OSI 认可的。

我们考虑过 SSPL，也观察了社区对 MongoDB 和 Elastic 所做决定的反应。我们非常尊重他们的决定，但我们决定让 Grafana Labs 的软件保持在 OSI 认可的许可证之下，因为开源社区的支持对我们非常重要。

当你使用的许可证不被 OSI 接受时，很难说自己是一家开源公司。开源是我们身份的核心，我们相信采用 AGPLv3 能让我们的社区和用户继续享有自公司创立以来的那些自由开源软件的核心自由。

## Grafana Labs 预计这会影响采用率吗？AGPL 可能给很多在互联网上跑服务的公司带来内部使用我们项目的合规负担。

由于 AGPL 是 OSI 认可的许可证，而且大多数公司里早已普遍存在 AGPL 软件，我们不认为这会成为问题。不过，我们当然愿意与任何担心这次变更影响的组织沟通。

## 哪些转到 AGPL，哪些不转？

我们的核心项目（Grafana、Grafana Loki、Grafana Tempo）转到 AGPL。插件、agent 以及某些库继续保持 Apache 许可。关于具体哪些部分被重新许可，可以在 GitHub 上查看 [Grafana](https://github.com/grafana/grafana/blob/HEAD/LICENSING.md)、[Loki](https://github.com/grafana/loki/blob/HEAD/LICENSING.md) 和 [Tempo](https://github.com/grafana/tempo/blob/HEAD/LICENSING.md) 的说明。

## 如果我们的项目出现 fork 会怎样？

fork 早就有了；事实上 Grafana 最初就是 Kibana 的一个 fork。需要说明的是，fork 的原因在于 Kibana 没做 Torkel Ödegaard（Grafana 的创造者）想让它做的事（时序数据），而 Kibana 项目团队也没有计划把它从 Elasticsearch 后端解耦。显然我们在这件事上有偏见，我们认为这类 fork 正是开源演进的一个绝佳例子。Elasticsearch 也出自 Lucene——不完全是 fork，而是在 Lucene 之上实现，以提供水平可伸缩性。

很多人没有意识到的是，随着开源项目的采用率提高，支撑它所需的时间和资源也会急剧增加——包括识别、分诊和修复 bug，接收功能请求，修复安全问题，构建新功能，以及保证向后兼容。大多数 fork 都不成功；成功项目背后的大部分努力是看不见的，而正是那些真正在做事的人拥有（或需要拥有）做长期决策所需的上下文。

拥有 fork 一个项目的权利，是开源应有之义的一部分。但这不足以成就一个成功的项目——你还需要社区、采用率、品牌认知（例如商标）和承诺。

> 💡 **译注**：这段回答其实给出了理解「fork 威胁论」的关键：许可证只授予了 fork 的权利，却没有附带 fork 成功所需的东西。Grafana 自己就是 Kibana 的 fork，这个例子被用来说明 fork 可以是健康的演进；但反过来，作者强调「大多数 fork 都不成功」，因为工作量都藏在看不见的地方——分诊 issue、修安全漏洞、保 API 兼容，这些活没人愿意在 fork 上重复做一遍。这也解释了后面「最坏情况」那一问里，为什么他认为联合 fork 的概率很低：不是法律挡得住，而是工程与社区的复利挡得住。

## 有少数用户和客户把 Grafana 作为服务的一部分、或作为监控自家产品的方式分发出去，比如 Red Hat OpenShift 和 Cloud Foundry。AGPL 会阻止他们这样做吗？

未修改的分发不受影响。只要遵守许可证条款，AGPL 并不阻止客户分发 Grafana。就 OpenShift 和 CloudFoundry 而言，那些源码本来就是开放的，所以没有问题。

## 那像 AWS 这样的云厂商呢？这次变更如何影响 Amazon Managed Service for Grafana（AMG）？

AWS 是我们的战略合作伙伴，考虑到 AWS 就 AMG 与我们之间的商业关系，AWS 及其 AMG 客户不受此次变更影响。我们希望其他 XaaS 提供商能效仿 AWS，以同样可持续的方式与开源软件公司合作。

## 这对我们的竞争对手有什么影响？

我们不盯着竞争对手，我们盯着用户和客户。:)

这个问题的答案取决于说的是哪个竞争对手、哪个开源项目。遵守 AGPLv3 条款将是他们自己的责任，如果我们得知有不合规的情况，会相应地跟进处理。

## Grafana Labs 会给用户提供如何遵守 AGPL 的指导吗？我猜我们会收到大量咨询。

虽然我们不处于提供法律意见的位置，但我们承诺会持续关注这次变更以及用户提出的各种顾虑，并随着时间推移，就我们的软件在 AGPLv3 下能做什么、不能做什么，继续提供指导和澄清。现实中的情形太多，无法提前一一覆盖，但我们会提供后续指引。

## Grafana Labs 在许可证执行上打算多严格？

绝大多数用户从第一天起就会符合 AGPL 的要求。AGPL 其实并不难遵守。我们预计很多用户会有疑问，但他们也会发现适应 AGPL 并不困难。

我们的策略是胡萝卜，不是大棒。虽然我们会执行许可条款，但我们从根本上相信，把生意做好的最佳路径很简单：做出优秀的开源软件，听取用户/社区的反馈，帮助人们成功，赢得足够的信任，让他们愿意给我们时间去解释和教育他们我们商业产品（Grafana Cloud 和 Grafana Enterprise Stack）的价值。我们在 Grafana Cloud 上也尝试了类似的做法，提供了[一个非常慷慨的免费套餐](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=qa-with-our-ceo-on-relicensing&plcmt=in-text)：和开源一样，用户不必与我们发生商业往来，也能用上完整的 Grafana Stack。随着时间推移，很大比例的用户依然不会成为商业客户，但会有很多人成为。

## 这次变更与 Grafana Labs 的 CLA（贡献者许可协议）有什么关系？

在重新许可的同时，我们也在更新[我们的 CLA](https://grafana.com/docs/grafana/latest/developers/cla/?pg=qa-with-our-ceo-on-relicensing&plcmt=in-text)，以避免许可不兼容。是否愿意按新条款继续贡献，将由每位贡献者自己决定。不过我们的新 CLA 基于 Apache Software Foundation 提出的 CLA，因此我们不认为它会打击社区的积极性。

## 我们是否应该担心 AGPL 还没有经过充分的司法检验？

AGPLv3 已经存在 14 年了。事实上，有非常多流行的开源技术采用 AGPL 许可，各种规模的组织每天都在使用它们。[这里是维基百科的列表](https://en.wikipedia.org/wiki/Category:Software_using_the_GNU_AGPL_license)。无论如何，真正上法庭被检验过的开源许可证如此之少，原因之一是几乎没人怀疑它们可以被强制执行。这听起来可能反直觉，但当结果可预测时，人们通常不会去打昂贵的官司。

## 我们会再次更改许可证吗？

这是当下对我们公司正确的决定。我们没有计划再改。作为我们软件的主要版权持有者，Grafana Labs 可以在法律允许的范围内再次更改许可。我们会继续思考这些话题，并关注开源社区的讨论。

我们相信过去的行动已经展示了我们对社区的善意，我们也非常珍视所赢得的信任。我们打算继续赢得这份信任。

## 用不了 AGPL 的人该怎么办？

这取决于他们想满足的使用场景。在某些情况下，我们建议他们重新审视那个认定 AGPL 不可接受的组织的政策。我们听说过一些案例：AGPL 项目在某些组织内的采用率显著增长（例如 MongoDB），这引发了进一步评估，并最终接受了 AGPL 项目。如果组织政策没有内部变化，用户还有一些选择。

他们可以继续使用旧的 Apache 版本，可以考虑采用 Grafana Cloud，或者**对于不打算修改代码的用户，直接使用我们的 [Enterprise 下载版](https://grafana.com/grafana/download?edition=enterprise&pg=qa-with-our-ceo-on-relicensing&plcmt=in-text)。这是一个免费使用、专有许可的编译产物，功能与 AGPL 版本一致**，并且购买 license key 之后可以升级以使用 Grafana Enterprise 的全部商业功能（企业插件、高级安全、报表、支持等）。

作为最后一个选项，对于想修改 AGPL 版本、并以分发或通过网络提供服务的方式对外提供、同时又不愿承担 AGPL 公开修改义务的客户，可以按我们的付费专有许可条款对 AGPL 版本进行再许可，这能满足上述需求。

> 💡 **译注**：这一条是整篇 Q&A 里最具操作性、也最容易被忽略的信息：Grafana 从 2021 年起提供两个功能等价的编译产物——AGPLv3 版和专有许可的 Enterprise 免费版。很多人以为「不想碰 AGPL」只能买商业授权，其实只要你不修改代码，直接下 Enterprise 版就是合规的，而且这个版本还能在购买 license key 后解锁企业功能。反过来说，真正会撞上 AGPL 义务的只有一种组合：**修改了代码 + 对外提供**。判断自己属于哪种情形，比争论 AGPL 是否「太激进」有用得多。

## 我们是否愿意使用我们并不持有 CLA 特权的 AGPL 许可软件？

目前，我们的商业产品中不使用第三方 AGPL 软件。（**编者注，为澄清而加**：我们的 Grafana Enterprise 和 Grafana Cloud 产品以商业许可方式提供。）我们希望转向 AGPL 能推动 AGPL 被更广泛地采用，并带来更多我们能从中获益的 AGPL 软件。如果我们的商业产品中确实使用了 AGPL 软件，我们会遵守该许可证的条款。

## Grafana Labs 还会为 Apache 版本的 Grafana 回移植修复吗？这些回移植将采用什么许可？

Grafana 的安全修复始终会为最近两个大版本中的至少两个最新稳定小版本发布。其他修复需要逐案决定。如果修复被回移植到 Apache 许可的版本，该修复也将采用 Apache 许可。

## 如果 Kibana 当初就是 AGPL 项目，Grafana 还会存在吗？我们是不是很虚伪？

我问过 Torkel，他说如果 Kibana 当初是 AGPL 项目，Grafana 很可能从第一天起就是 AGPL 的。

这当然是个假设性问题，所以很难判断那会如何影响公司此后可能做出的商业决策。

基于新信息和不断变化的形势，为了让公司的商业成功更有可能、同时维护我们蓬勃发展的 Grafana 社区的健康而做商业决策，这并不虚伪。

## 我们有想过最坏的情况会是什么吗？

最坏的情况是几家公司联合起来 fork 我们的项目。他们可以在某个现有基金会下协作，或者成立一个新基金会，投入大量工程力量 fork Grafana 并为它创建/维护一份 Apache 许可。他们可能在创新上超过我们，并把社区的主体转移到他们的 fork 上。不过这种情况发生的概率非常低。

概率很低的部分原因是：这要么需要从零重建一整个专家社区，要么得从 Grafana「挖走」好几位主要贡献者。我们对此的主要防御，是我们与社区长期的关系，以及我们重视并照顾团队的方式。我们在意社区，并回应他们的需求与请求。

另外，我们计划维护我们的品牌与商标，这对我们公司和社区都有好处。任何 fork 都得建立自己的声誉。

## Grafana Labs 会把专有的 Enterprise 与 Cloud 代码以 source-available 许可提供吗？

不会。虽然我们认可 source-available 专有软件的价值，但目前我们不会以 source-available 许可提供我们的专有软件产品。

## 借着 Elastic 重新许可的掩护来做这件事，不是更容易吗？

当然，但我们并不想隐瞒重新许可这件事。我们没有理由隐瞒。恰恰相反，我们在力求做到最大程度的透明。

---

## 总结

- **决策逻辑是「身份优先于保护」**：Grafana Labs 明确承认 AGPL 的保护力度弱于 SSPL，但 OSI 认可是不可让渡的底线——失去它，「开源公司」这个身份就不成立。
- **合规判断只需要回答两个问题**：改没改代码、有没有对外提供。两个都是「否」，就不必担心；两个都是「是」，才需要公开源码或买专有许可。
- **「不修改」的用户有一条免费退路**：Enterprise 下载版是专有许可的免费编译产物，功能与 AGPL 版一致，这是很多人不知道的合规捷径。
- **AWS 是例外，而且被公开点名**：AMG 因既有商业关系不受影响，这句话同时也是对其他 XaaS 提供商的喊话。
- **最坏情况作者自己写出来了**：联合 fork + 另立基金会 + 抢占社区。他的防御不是法律，而是社区关系、团队稳定和商标。
- 一句话：这次变更是把「云厂商拿开源做托管服务」这个灰色地带，用 OSI 认可的方式划了一条线。
