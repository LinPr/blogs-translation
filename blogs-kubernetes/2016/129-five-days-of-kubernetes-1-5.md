# Kubernetes 1.5 五日谈

> 原文标题：Five Days of Kubernetes 1.5
> 原文链接：https://kubernetes.io/blog/2016/12/five-days-of-kubernetes-1-5/
> 发布日期：2016-12-19

---

## 核心要点

- Kubernetes 1.5 由约 1000 名贡献者、约 5000 个 commit 推动，主题是「扩展对生产工作负载的支持」。
- 官方从众多新特性里挑了 5 个，用连续 5 篇深度文章展开，因此这个系列既是索引也是发布说明的精编版。
- 五篇分别是 Day 1 CRI、Day 2 StatefulSet、Day 3 Windows Server 支持、Day 4 集群联邦、Day 5 OpenAPI 支持。
- 这份清单本身就是 1.5 的「能力地图」：运行时接口、有状态应用、异构操作系统、多集群管理、API 规范化，各自对应一类生产障碍。
- 每篇都是完整的技术长文而非摘要，读这一个系列等于读完 1.5 的发布要点。

## 导读

这是一篇索引性质的短文，本身不展开技术细节。它要回答的是：Kubernetes 1.5 值得关注的新东西有哪些，官方认为哪些最值得投入时间读。答案是五个方向的五篇深度文章——从容器运行时接口到大集群联邦。读完这一页，你能得到一份阅读顺序和数据：这版发布背后是 1000 名贡献者、5000 个 commit。想深入某个方向，直接跳到对应那篇即可。

---

在 1000 名贡献者组成的不断壮大的社区帮助下，我们提交了约 5000 个 commit，以扩展对生产工作负载的支持，并交付了 [Kubernetes 1.5](https://kubernetes.io/blog/2016/12/kubernetes-1-5-supporting-production-workloads/)。虽然新增了许多改进与新特性，但我们从中挑选了少数几个，用下面这一系列深度文章来重点介绍。

这一进展是我们承诺的体现：持续让 Kubernetes 成为大规模管理生产工作负载的最佳方式。

|  | Kubernetes 1.5 五日谈 |
| --- | --- |
| Day 1 | [在 Kubernetes 中引入容器运行时接口（CRI）](https://kubernetes.io/blog/2016/12/container-runtime-interface-cri-in-kubernetes) |
| Day 2 | [StatefulSet：在 Kubernetes 中轻松运行与扩缩有状态应用](https://kubernetes.io/blog/2016/12/statefulset-run-scale-stateful-applications-in-kubernetes) |
| Day 3 | [Windows Server 支持来到 Kubernetes](https://kubernetes.io/blog/2016/12/windows-server-support-kubernetes) |
| Day 4 | [Kubernetes 1.5 中的集群联邦](https://kubernetes.io/blog/2016/12/cluster-federation-in-kubernetes-1-5/) |
| Day 5 | [Kubernetes 支持 OpenAPI](https://kubernetes.io/blog/2016/12/kubernetes-supports-openapi) |

> 💡 **译注**：这种「N 日谈」是 Kubernetes 官方博客的一种固定编排方式：先发一篇总览做索引，再按主题每天一篇深度长文，每篇开头都带一句「本文是该系列的一部分」。它的实用价值在于，系列里的每篇都会把当版发布的某一个横切面讲到底（例如 CRI 讲运行时边界、联邦讲多集群），而总览页负责告诉你哪几篇值得看。日后回查某个特性的设计动机时，从这类索引页进入往往比翻 release note 更快。

**连接**

- [下载](http://get.k8s.io/) Kubernetes
- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- 关注 Twitter [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态

---

## 总结

- 这是一篇索引文，价值在「选篇」而不在内容：官方用五篇长文划出了 1.5 的重点，等于给了一份带优先级的阅读清单。
- 五个主题覆盖了当时阻碍生产落地的五类问题：运行时是否可插拔、有状态服务能否稳定扩缩、能否跑 Windows、多集群能否统一管理、API 能否被工具描述。
- 数字（1000 名贡献者、5000 个 commit）是发布规模的粗略指标，不代表单个特性的成熟度——判断成熟度要看各篇里提到的 alpha/beta 状态。
- 读这类页面时容易忽略的一点是：链接指向的是当时版本的文档路径，多年后大多已迁移或失效，引用时最好补上当前文档地址。
