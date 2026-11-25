# 为人类标注 Kubernetes Service

> 原文标题：Annotating Kubernetes Services for Humans
> 原文链接：https://kubernetes.io/blog/2021/04/20/annotating-k8s-for-humans/
> 发布日期：2021-04-20
> 原文作者：Richard Li（Ambassador Labs）

---

## 核心要点

- 排障真正的第一道门槛不是日志和指标，而是「这个 Service 归谁管、源码在哪、出事找哪个 Slack 频道」——这类信息属于人的服务发现。
- Kubernetes annotation 被设计用来挂「非标识性元数据」，可以是任意内容；label 则用于 Kubernetes 内部的标识与选择，字符集和长度都受约束。
- 建议把元数据挂在 Service 对象上，因为 Service 是最贴近「团队职责边界」的高层资源，并用 `a8r.io/` 之类的域前缀做命名空间隔离。
- a8r.io 给出 13 个约定 key，覆盖 owner、chat、bugs、logs、documentation、repository、runbook、incidents、uptime、performance、dependencies 等。
- 服务规模上来后 `kubectl describe` 不够用，service catalog（源自 Shopify ServicesDB、Spotify System Z 的做法）把注解读成开发者门户；注意它和基于 Open Service Broker API 的 Kubernetes Service Catalog 项目不是一回事。
- 注解应当写进 GitOps 清单，并作为每个服务「version 0」的必备项——等到生产着火再补就晚了。

## 导读

这篇短文讲的是一个常被忽略的运维现实：机器数据（日志、指标、链路）已经高度集中，而「人的数据」——谁拥有这个服务、去哪儿提问、runbook 在哪——还散落在 wiki 和记忆里。作者主张用 Kubernetes annotation 承载这些信息，因为 annotation 天生就是给非 Kubernetes 使用的元数据留的口子，而 label 不行。文章给出了 annotation 与 label 的边界、一套可直接抄的 key 约定、以及规模化之后靠 service catalog 聚合展示的路径。

---

你有没有遇到过这种情况：被叫去排查一个出故障的 Kubernetes Service，却连最基础的信息都找不到——源码仓库在哪、负责人是谁？

随着 Kubernetes 应用规模变大，一个问题就是 Service 数量的膨胀。Service 一多，开发者开始各自专精于某些 Service；但真到排障时，开发者需要能定位源码、理解这个 Service 及其依赖、并和负责它的团队聊上几句——面对任何一个 Service 都要能做到这些。

## 人的服务发现

排障永远从收集信息开始。机器数据（比如日志、指标）的集中化已经受到很多关注，但服务发现中「人」的那一面得到的关注要少得多。某个 Service 归谁？团队在哪个 Slack 频道？Service 的源码在哪？当前有哪些已知并正在跟踪的问题？

## Kubernetes annotations

Kubernetes annotation 正是为解决这个问题而设计的。它常被忽视，但它的用途就是给 Kubernetes 对象附加元数据。Kubernetes 文档说 annotation 可以「把任意的非标识性元数据附加到对象上」。也就是说，annotation 应当用来承载 Kubernetes 之外的元数据，即 Kubernetes 不会用来标识对象的那些元数据。正因如此，annotation 可以装任何类型的数据。这跟 label 形成对照：label 是给 Kubernetes 内部使用的，所以它的结构和取值都[受到约束](/docs/concepts/overview/working-with-objects/labels/#syntax-and-character-set)，以便 Kubernetes 能高效利用。

下图是两者的分工：

{{< figure src="/images/posts/kubernetes/376-annotating-k8s-for-humans/01-label-vs-annotation.svg"
    caption="label 进入选择器、参与对象筛选，因此取值必须受限；annotation 不参与选择，只被外部工具和人读取，于是能装 URL、负责人、自由文本。" >}}

> 💡 **译注**：为什么这个区分重要？因为 selector 要对 label 做等值匹配和集合运算，值必须是可索引的短字符串，Kubernetes 才能高效筛选；而 annotation 完全不进入任何索引路径，只随对象一起存取。把 owner、Slack 链接塞进 label 会撑爆长度限制、污染选择器语义，而塞进 annotation 则零成本——这就是「该放哪儿」的判断依据。

## 实战中的 Kubernetes annotations

举个例子。假设你有一个负责报价的 Kubernetes Service，名叫 quote service。你可以这么做：

```
kubectl annotate service quote a8r.io/owner=”@sally”
```

在这个例子里，我们刚添加了一个名为 `a8r.io/owner`、值为 @sally 的 annotation。现在就可以用 `kubectl describe` 把它读出来。

```
Name:              quote
Namespace:         default
Labels:            <none>
Annotations:       a8r.io/owner: @sally
Selector:          app=quote
Type:              ClusterIP
IP:                10.109.142.131
Port:              http  80/TCP
TargetPort:        8080/TCP
Endpoints:         <none>
Session Affinity:  None
Events:            <none>
```

如果你在实践 GitOps（你应该这么做！），就会希望把这些值直接写进 Kubernetes 清单，比如：

```
apiVersion: v1
kind: Service
metadata:
  name: quote
  annotations:
    a8r.io/owner: “@sally”
spec:
  ports:
  - name: http
    port: 80
    targetPort: 8080
  selector:
    app: quote
```

## 一套 annotation 约定

采用统一的 annotation 约定能保证一致性和可理解性。通常你会把 annotation 挂在 Service 对象上，因为 Service 是与团队职责对应得最清晰的高层资源。给 annotation 加上命名空间（前缀）也非常重要。下面是一套记录在 [a8r.io](https://a8r.io) 上的约定，转载如下：

面向人类可读服务的 annotation 约定

| Annotation | 说明 |
| --- | --- |
| `a8r.io/description` | 供人阅读的服务非结构化文本描述。 |
| `a8r.io/owner` | SSO 用户名（GitHub）、邮箱地址（关联到 GitHub 账号），或非结构化的负责人描述。 |
| `a8r.io/chat` | Slack 频道，或外部聊天系统的链接。 |
| `a8r.io/bugs` | 外部缺陷跟踪系统的链接。 |
| `a8r.io/logs` | 外部日志查看器的链接。 |
| `a8r.io/documentation` | 外部项目文档的链接。 |
| `a8r.io/repository` | 外部版本控制仓库的链接。 |
| `a8r.io/support` | 外部支持中心的链接。 |
| `a8r.io/runbook` | 外部项目 runbook 的链接。 |
| `a8r.io/incidents` | 外部事故看板的链接。 |
| `a8r.io/uptime` | 外部可用性看板的链接。 |
| `a8r.io/performance` | 外部性能看板的链接。 |
| `a8r.io/dependencies` | 供人阅读的服务依赖非结构化文本描述。 |

## 让 annotation 可见：Service Catalog

随着微服务数量和 annotation 数量膨胀，反复敲 `kubectl describe` 会变得很烦。而且 `kubectl describe` 要求每个开发者都对 Kubernetes 集群有某种直接访问权。过去几年，service catalog 在 Kubernetes 生态里获得了更多关注。这类东西由 [Shopify 的 ServicesDB](https://shopify.engineering/scaling-mobile-development-by-treating-apps-as-services) 和 [Spotify 的 System Z](https://dzone.com/articles/modeling-microservices-at-spotify-with-petter-mari) 等工具带火，本质是面向内部的开发者门户，把微服务的关键信息集中呈现出来。

注意，这些 service catalog 不要和 [Kubernetes Service Catalog 项目](https://svc-cat.io/)混为一谈。后者基于 Open Service Broker API 构建，让 Kubernetes 运维者能把不同的服务（比如数据库）接入集群。

> 💡 **译注**：两者同名但方向相反。Kubernetes Service Catalog 解决的是「集群里的应用如何消费外部托管服务」——由 Service Broker 提供、以 ServiceInstance 形式出现；而本文说的 service catalog 是「人怎么找到关于服务的信息」，纯粹是把 annotation 渲染成页面。区分它们，才不会在讨论「服务目录」时各说各话。

## 现在就给你的 Service 加 annotation，日后会感谢自己

很像在微服务系统中落地可观测性：你往往意识不到自己需要人的服务发现，直到为时已晚。别等到生产已经着火，才开始后悔当初没做好指标、也没记录该怎么联系组织里照看这块业务的那拨人。

构建一个有效的「version 0」服务收益巨大：一个[*跳舞的骨架*](https://containerjournal.com/topics/container-management/dancing-skeleton-apis-and-microservices/)应用，只做一条完整功能的薄切片，但能通过最小而有效的持续交付流水线部署到生产。

给服务加 annotation 应当成为所有服务「version 0」的必备部分。现在就加上，日后你会感谢自己。

## 总结

- **问题不是技术性的**：排障效率的瓶颈常常是「找不到人、找不到仓库」这类组织信息，而这类信息没有任何自动化系统会替你生成。
- **用对字段**：annotation 是给「Kubernetes 之外」的元数据准备的口子，可以放 URL、长文本、负责人；label 参与选择器，必须短、必须受约束。放错字段的代价是污染选择器语义或撞上长度限制。
- **约定优于自由发挥**：统一挂在 Service 上、统一用域前缀命名，才能让工具批量消费。a8r.io 的 13 个 key 可以直接作为起点。
- **规模化的答案是门户**：`kubectl describe` 要求集群访问权、也不适合浏览；service catalog 把 annotation 渲染成内部开发者门户，才是团队规模下的可持续形态。
- **趁早做**：把它当作服务「version 0」的一部分，和写 runbook、配 dashboard 一样，属于上线前的清单项而不是事故后的补救。
