# Grafana、Loki 和 Tempo 将改用 AGPLv3 许可

> 原文标题：Grafana, Loki, and Tempo will be relicensed to AGPLv3
> 原文链接：https://grafana.com/blog/grafana-loki-tempo-relicensing-to-agplv3/
> 发布日期：2021-04-21

---

## 核心要点

- Grafana、Grafana Loki、Grafana Tempo 三个核心开源项目将从 Apache License 2.0 换到 AGPLv3；插件、agent 和部分库继续保持 Apache 许可。
- 选 AGPLv3 而不是 SSPL 的关键理由是它是 OSI 认可的许可证，符合自由/开源软件的完整定义——Grafana Labs 明确表示不做「重新定义开源」这件事。
- AGPL 的义务是：修改后对外分发或通过网络提供服务，就必须共享源码；未修改的分发不受影响。
- 同时把 contributor license agreement（CLA）换成基于 Apache Software Foundation CLA 的新版本，理由是社区熟悉、条款清晰、在贡献者利益与 Grafana Labs 的再许可权之间平衡。
- 用户能做的事没变：仍然可以使用、修改、把软件提供给他人，前提是遵守 AGPL 的源码共享条件。

## 导读

这篇是 2021 年 4 月那次引发广泛关注的许可证变更的正式公告，回答的是三件事：改什么（Grafana / Loki / Tempo 从 Apache 2.0 到 AGPLv3）、为什么改（在「开源的价值创造」与「商业化的价值获取」之间重新找平衡）、以及为什么是 AGPL 而不是 SSPL。结论是 Grafana Labs 选择了 OSI 认可的那条路，宁可少一点法律上的「保护」，也要保住「我们是开源公司」这个身份。读完你会清楚哪些代码变了、哪些没变、AGPL 对你自己部署 Grafana 到底有没有影响，以及为什么这件事在 2021 年被整个行业盯着看。

---

Grafana Labs 成立于 2014 年，目标是围绕开源项目 Grafana 建立一门可持续的生意，让商业产品带来的收入能够再投资回技术和社区。此后我们在开源世界里继续扩展——创造了 [Grafana Loki](https://grafana.com/oss/loki/?pg=grafana-loki-tempo-relicensing-to-agplv3&plcmt=in-text) 和 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=grafana-loki-tempo-relicensing-to-agplv3&plcmt=in-text)，并大量贡献给 [Graphite](https://grafana.com/oss/graphite/?pg=grafana-loki-tempo-relicensing-to-agplv3&plcmt=in-text)、[Prometheus](https://grafana.com/oss/prometheus/?pg=grafana-loki-tempo-relicensing-to-agplv3&plcmt=in-text)、[Cortex](https://grafana.com/oss/cortex/?pg=grafana-loki-tempo-relicensing-to-agplv3&plcmt=in-text) 等项目——同时为客户打造 [Grafana Cloud](https://grafana.com/products/cloud/?pg=grafana-loki-tempo-relicensing-to-agplv3&plcmt=in-text) 和 [Grafana Enterprise Stack](https://grafana.com/products/enterprise/?pg=grafana-loki-tempo-relicensing-to-agplv3&plcmt=in-text) 产品。

公司一直在试图平衡开源的「价值创造」（社区）与我们商业化策略的「价值获取」。许可证的选择是这套策略的关键支柱，也是我们从公司成立起就反复权衡的事。

过去几年里，我们密切关注着几乎每一家我们所敬佩的规模化开源公司——Elastic、Redis Labs、MongoDB、Timescale、Cockroach Labs 等等——对许可证制度的演进。在几乎所有这些案例里，结果都是转向一个非 OSI 认可的、source-available 的许可证。

2021 年的头几个月，我们围绕这个话题进行了时而激烈、但始终健康的内部辩论，今天我们宣布自己的改变。

接下来，我们会把核心开源项目（Grafana、Grafana Loki、Grafana Tempo）从 Apache License 2.0 换成 Affero General Public License（AGPL）v3。插件、agent 以及某些库将继续保持 Apache 许可。关于具体哪些部分被重新许可，可以在 GitHub 上查看 [Grafana](https://github.com/grafana/grafana/blob/HEAD/LICENSING.md)、[Loki](https://github.com/grafana/loki/blob/HEAD/LICENSING.md) 和 [Tempo](https://github.com/grafana/tempo/blob/HEAD/LICENSING.md) 的说明。

> 💡 **译注**：Apache 2.0 与 AGPLv3 的差别不在「能不能用」，而在「改了之后要不要公开」。Apache 2.0 只要求保留版权与许可声明，你 fork 一份改成内部定制版、甚至对外提供服务，都没有义务回馈源码；这正是云厂商能拿开源项目直接做成托管服务的法律基础。AGPLv3 在此之上加了第 13 条：只要修改过的版本通过网络对外提供服务，就必须向使用者提供对应源码。所以这次变更真正约束的对象是「改了代码还拿去卖服务」的一方，而不是在自己机房跑原版 Grafana 看板的普通用户。Grafana Labs 选择 AGPL 而放弃 SSPL，本质是放弃了更宽的「保护」，换取 OSI 认可带来的社区信任。

[AGPLv3](https://opensource.org/licenses/AGPL-3.0) 是一个 [OSI 认可的许可证](https://opensource.org/licenses/alphabetical)，满足自由与[开源](https://opensource.org/osd)软件的全部标准。

确保我们为社区守住这些自由，是我们的重要优先事项。虽然 AGPL 对我们的「保护」程度不如其他许可证（例如 SSPL），但我们认为它取得了恰当的平衡。开源永远是我们身份的核心，我们相信采用 AGPLv3 能让我们的社区和用户大体上继续享有自公司创立以来就拥有的那些自由。

需要说明的是，这一变更并不妨碍用户使用、修改我们的开源软件，或把它提供给他人——但前提是，在 AGPL 之下，用户如果在修改后把它提供给他人（无论是分发还是通过网络提供服务），就必须共享源码。对分发者而言，AGPL 的源码共享要求与 GPL 相同。这些条件的目的，是鼓励那些想修改软件的第三方同时回馈项目与社区。我们认为这是一条更公平的道路，也有助于我们建立更强的社区。

作为这次变更的一部分，我们也在更新 [contributor license agreement（CLA）](https://grafana.com/docs/grafana/latest/developers/cla/?pg=grafana-loki-tempo-relicensing-to-agplv3&plcmt=in-text)，换成一份基于 Apache Software Foundation 所提出 CLA 的新协议。选择这份 CLA 是因为它普及度高、社区成员熟悉。我们也认为它非常清楚地写明了许可条款，并在贡献者利益与 Grafana Labs 对改动进行再许可的权利之间取得了平衡。

我们知道社区成员会对这次许可变更有很多疑问——很可能和我们自己团队成员问的是同一批问题。我的回答在[博客上的这篇 Q&A](https://grafana.com/blog/2021/04/20/qa-with-our-ceo-on-relicensing/?pg=grafana-loki-tempo-relicensing-to-agplv3&plcmt=in-text) 里。

---

## 总结

- **变更范围有明确边界**：只有 Grafana、Loki、Tempo 三个核心项目换到 AGPLv3，插件、agent 和部分库仍是 Apache 2.0；动手之前先看仓库里的 `LICENSING.md`，别按「整个 Grafana 生态都变了」来判断。
- **普通用户基本无感**：自己部署原版、不修改、不外部分发，AGPL 的义务根本不会触发；真正被约束的是「改完再对外提供」的场景。
- **AGPL 与 SSPL 的分水岭是 OSI**：这是 Grafana Labs 公开给出的核心理由，也是它和 Elastic、MongoDB 那批公司选择的分野——代价是法律保护弱一些。
- **CLA 同时换了**：换成 Apache 风格 CLA 不只是形式，它保证了 Grafana Labs 有再许可权，也就是「未来还能再改许可」这件事在法律上是成立的。
- **公告不是全部答案**：真正的操作细节（合规边界、enforcement 尺度、不能接受 AGPL 的用户怎么办）都放在同日的 CEO Q&A 里，两篇要一起读。
- 一句话：这是一次「留在 OSI 体系内、但把网络服务场景纳入传染范围」的调整。
