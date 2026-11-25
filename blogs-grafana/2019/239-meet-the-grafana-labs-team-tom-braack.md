# 认识 Grafana Labs 团队：Tom Braack

> 原文标题：Meet the Grafana Labs Team: Tom Braack
> 原文链接：https://grafana.com/blog/meet-the-grafana-labs-team-tom-braack/
> 发布日期：2019-08-10

---

## 核心要点

- Tom Braack 是 Grafana Labs 的暑期实习生，为期 5 周，主要贡献在 Loki 与 tanka 两个开源项目。
- 他的入职路径是「先在 KubeCon 上认识人」：2019 年巴塞罗那 KubeCon 遇到 Goutham Veeramachaneni 后被邀请加入。
- tanka 诞生的直接原因是 ksonnet 随 Heptio 并入 VMware 后被弃用，Grafana 和他同时失去了顺手的 Kubernetes 配置工具。
- 他自称对「过度工程」有特殊兴趣，用 35 美元的树莓派跑 Docker 甚至 k3s 上的 Kubernetes，用 4 美元的 ESP8266 做智能家居。
- 编辑器阵营答案是 spaces 而非 tabs，日常用 Spacemacs（Emacs），希望有天学会 Emacs LISP 和 Org-Mode。

## 导读

这是 Grafana Labs 周五团队介绍系列中的一篇，对象是当时还在读高中的德国实习生 Tom Braack。文章用问答形式交代了他的地理位置与时区、在公司的具体工作、参与的开源项目、硬件爱好和一堆生活化的小问题，本质上是一份「人」的快照而不是技术文档。读完你能知道 Loki 早期的一位活跃贡献者是谁、tanka 这个工具为什么会出现，以及 Grafana Labs 在 2019 年招人的真实路径——社区里先认识，再一起干活。

---

随着 Grafana Labs 不断壮大，我们希望你能认识这些正在打造你所用产品的团队成员。以下是本周五团队介绍的最新一期。

## 认识 Tom！

**姓名：** Tom Braack

**当前所在地/时区：** 我住在德国一座小城（大约 2 万人口），离荷兰边境不远。那里真的没什么东西，我打算高中毕业后搬到大一点的城市，也许是柏林。

**你在 Grafana Labs 做什么？** 我在 2019 年巴塞罗那的 KubeCon 上遇到 [Goutham](https://github.com/Gouthamve) 之后，他邀请我来公司工作。目前我在暑假里做 5 周实习生。主要做 [Loki](https://github.com/grafana/loki) 和 [tanka](https://github.com/sh0rez/tanka)。

**你为哪些开源项目做贡献？** 大部分时间我都在改进 [Grafana Loki](https://github.com/grafana/loki)，通常只是修 bug 和完善特性。但我也非常关注用户与开发者体验（如何上手、健康的讨论、issue 的管理、文档）。

另一件事是 [tanka](https://github.com/sh0rez/tanka)。[Heptio](https://heptio.cloud.vmware.com/) 并入 [VMware](https://www.vmware.com/) 之后，[ksonnet](https://ksonnet.io/) 被弃用了。这让我失去了一个好用的 Kubernetes 配置工具，后来我发现 Grafana 也是一样。为了改变这一点，我开始写一个最小化的替代品。欢迎反馈！

> 💡 **译注**：ksonnet 是 Heptio 主推的 Kubernetes 配置工具，用 Jsonnet 生成 YAML；Heptio 被 VMware 收购后它停止维护，于是「用 Jsonnet 管 Kubernetes 清单」这条路线出现了空档。tanka 补的正是这一层：它不做集群编排，只做 Jsonnet 求值加 `kubectl apply` 的封装，因此体量可以很小。这也是理解后来 Grafana 生态工具取舍的一条线索——它们倾向薄封装而不是平台化。

**你的 GitHub 和 Twitter 账号是？** 两个平台都能找到我，[Twitter](https://twitter.com/sh0rez) 和 [GitHub](https://github.com/sh0rez)，都是 @sh0rez。

**空闲时间你喜欢做什么？** 我对（过度）工程化有种特殊的兴趣，所以会尝试造任何我觉得不错的东西。

我非常喜欢树莓派。花 35 美元就能获得大量可能性。在一块口袋大小的单板计算机上跑 Docker、甚至跑 Kubernetes（感谢 [k3s](https://k3s.io/)），真的很迷人。

另一块有意思的硬件是 [ESP8266](http://esp8266.net/)。它基本上就是一块超配的、带 WiFi 的 Arduino，售价 4 美元。配上一台 3D 打印机和一点 C 代码，你很容易就能搭出自己的智能家居。 :)

**空格还是制表符？** 绝对是空格！`M-x untabify` 是我的得力助手！

**你最近一口气追完的是什么？** 是[《纸钞屋》](https://en.wikipedia.org/wiki/Money_Heist)第三季。它现在非常火，我强烈推荐！

**最爱的冰淇淋口味？** 这非常取决于当天的心情。有时是芒果，有时是 stracciatella（巧克力碎）。

**你希望拥有什么超级英雄能力？** 虽然我最爱的编辑器 [Spacemacs](http://spacemacs.org/) 已经很有魔法感了，我还是希望有一天能学会 Emacs LISP 以及所有好东西（Org-Mode 等）。

## 总结

- 这是一篇人事向的团队介绍，价值在于记录了 Loki 早期贡献者和 tanka 作者的背景，而不是技术细节。
- tanka 的起源值得注意：它不是因为「想造新轮子」，而是 ksonnet 被弃用后留下的真实工具空白，Grafana 内部同样是受害者。
- 招募路径是开源社区驱动的——先有 PR 和讨论，再有实习邀请，这种模式在 2019 年的 Grafana Labs 很典型。
- 文中所有金额（35 美元、4 美元）都是 2019 年的硬件价格，只能作为数量级参考，不要当作今天的采购依据。
- 想跟进他的工作，看 `grafana/loki` 与 `sh0rez/tanka` 两个仓库即可；他本人对文档和 issue 管理的兴趣，比代码本身更值得关注。
