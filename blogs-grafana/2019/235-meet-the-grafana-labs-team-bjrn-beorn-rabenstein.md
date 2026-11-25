# 认识 Grafana Labs 团队：Björn “Beorn” Rabenstein

> 原文标题：Meet the Grafana Labs Team: Björn “Beorn” Rabenstein
> 原文链接：https://grafana.com/blog/meet-the-grafana-labs-team-bjrn-beorn-rabenstein/
> 发布日期：2019-08-03

---

## 核心要点

- Björn “Beorn” Rabenstein 的职位是 Grafana Labs 首席软件工程师（Principal Software Engineer），常驻柏林，工作内容几乎全部围绕 Prometheus。
- 他的工作分两半：一半是向外部 [Prometheus 项目](https://prometheus.io/) 提交代码，另一半是充当公司内部使用 Prometheus 的「管家兼顾问」。
- 绝大多数开源贡献都给了 Prometheus；他自评「不是第一个、也不是最活跃的贡献者，但这两个维度都排得比较靠前」。
- GitHub 账号是 `beorn7`；没有 Twitter，原文用「What is Twitter? :o)」一句带过。
- 他明确表示不遵守夏令时——「既不是 saving daylight，也不是 time」；业余最大爱好是桌游。
- 写代码必须在安静环境里，音乐对他等于看电影或读书，无法与编码并行；空格还是 Tab 交给 `go fmt` 决定。

## 导读

这是 Grafana Labs「周五团队介绍」系列的一篇，形式是固定问卷：坐标与时区、职责、开源经历、GitHub/Twitter 账号、业余爱好、编码环境偏好、空格还是 Tab。它没有技术结论，但透露了两个有用的事实：其一，2019 年年中 Grafana Labs 已经养得起一位「只做 Prometheus」的首席工程师，且这个岗位同时承担对外上游贡献与对内咨询；其二，时区、远程、个人习惯这类细节被当作团队文化的一部分公开写出来。读完你能知道这位工程师是谁、他在这家公司里的位置，以及一家把 Prometheus 当基础设施底座的公司如何组织这类岗位。

---

随着 Grafana Labs 不断成长，我们希望你能认识这些正在打造你所使用的酷东西的团队成员。这是最新一期周五团队介绍。

## 认识 Björn！

**姓名：** Björn “Beorn” Rabenstein

*（图：Grafana Labs 首席软件工程师 Björn “Beorn” Rabenstein）*

**目前所在地 / 时区：** 我在德国柏林。这里的时区每年要在 CET 和 CEST 之间切换两次，而且没什么站得住脚的理由。（我以不遵守所谓「夏令时」而（不）出名——它既不是 saving daylight，也不是 time。）

**你在 Grafana Labs 做什么？** 我主要在做 Prometheus。这包括向外部 [Prometheus 项目](https://prometheus.io/) 做贡献。同时，对内部使用 Prometheus 这件事，我某种程度上算是管家兼顾问。

**你为哪些开源项目做贡献？** 我的开源贡献绝大多数都给了 [Prometheus](https://github.com/prometheus)。我既不是第一个贡献者，也不是最活跃的贡献者，但这两个维度我都排得比较靠前。

**你的 GitHub 和 Twitter 账号是？** GitHub 上是 [beorn7](https://github.com/beorn7)。Twitter 是什么？:o)

**空闲时间你喜欢做什么？** 我的爱好多到过分，但最重要的是[桌游](https://www.boardgamegeek.com/user/Ursus%20Corvus%20Lapis)。

**你喜欢安静写代码、戴耳机听音乐或环境音，还是周围有人说话？** 我偏好安静，但也很擅长忽略周围的噪声——包括耳机里发出的那种，戴了也是浪费。我真的很喜欢音乐，但听音乐对我来说像看电影或者读书，没法同时写代码。

**空格还是 Tab？** 我很乐意把这个决定委托给 `go fmt`。

> 💡 **译注**：为什么一家做 dashboard 的公司要养一位「全职做 Prometheus」的工程师？因为 Grafana 的 metrics 产品线（Grafana Cloud 的 Hosted Prometheus、后来的 Cortex / Mimir）在数据模型与查询语义上直接建立在 Prometheus 之上——remote write 的协议、TSDB 的存储格式、PromQL 的求值语义，任何上游变更都会传导到产品。把上游的核心 maintainer 放在公司里，是「上游优先」策略的组织形态：产品需求先进上游，而不是先在私有分支里分叉。原文里「管家兼顾问」这个说法正是这种双重身份的写照——对外是 contributor，对内是内部用法的评审人。

## 总结

- 这是一篇人物介绍，不是技术文章；可提取的信息是岗位形态：Prometheus 相关工作在 Grafana Labs 是一个独立的首席工程师岗位。
- 这个岗位是「上游贡献 + 内部咨询」的混合体，说明公司把 Prometheus 视为需要长期投入的上游依赖，而不是拿来即用的第三方组件。
- 他的开源履历集中在单一项目上，且自评不是最活跃的那一类——深度参与一个项目与「到处刷 commit」是两条不同的路。
- spaces vs tabs 的答案和上一篇同系列访谈一致：交给工具（这里是 `go fmt`）统一，不要在人的层面争论格式。
