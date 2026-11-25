# Ingress NGINX 正式退休：你需要知道的一切

> 原文标题：Ingress NGINX Retirement: What You Need to Know
> 原文链接：https://kubernetes.io/blog/2025/11/11/ingress-nginx-retirement/
> 发布日期：2025-11-11
> 原文作者：Tabitha Sable（Kubernetes SRC）

---

## 核心要点

- Kubernetes SIG Network 与 Security Response Committee（SRC）宣布 [Ingress NGINX](https://github.com/kubernetes/ingress-nginx) 退休：2026 年 3 月前仅做「尽力而为」维护，之后不再发版、不再修 bug、不再修新披露的安全漏洞。
- 已有部署不会被破坏，Helm chart 与容器镜像等既有构件继续可用；变化的只是「不再有修复」这件事。
- 官方推荐迁移路径是 [Gateway API](https://gateway-api.sigs.k8s.io/guides/)，它被视为 Ingress 的现代替代；若必须继续用 Ingress，仍有[多个替代 controller](https://kubernetes.io/docs/concepts/services-networking/ingress-controllers/)，且需从 vendor 确认支持计划。
- 退休根因是**维护者长期只有一两人**在业余时间开发，加上功能面过宽带来的技术债；2024 年提出的替代项目 InGate 未能吸引到足够贡献者，尚未成熟也一并退休。
- 用一条命令自查：`kubectl get pods --all-namespaces --selector app.kubernetes.io/name=ingress-nginx`（需集群管理员权限）。

## 导读

Ingress NGINX 是 Kubernetes 历史上部署最广的 Ingress controller，几乎成了「Ingress 默认实现」的代名词。现在它进入倒计时：2026 年 3 月停止维护，仓库转只读，安全漏洞不再修。这篇文章解释了退休的来龙去脉——曾经的灵活性（比如 snippets 注解）如何变成今天的安全隐患，为什么 InGate 这条路走不通——并给出可执行的迁移建议。对运维来说，「不坏但不再修」比直接下线更麻烦，读完应该立刻去盘点集群里有多少工作负载依赖它。

---

为了优先保障生态的安全与稳定，Kubernetes SIG Network 与 Security Response Committee 宣布 [Ingress NGINX](https://github.com/kubernetes/ingress-nginx) 即将退休。在 2026 年 3 月之前，项目仍做「尽力而为」的维护。此后不再有新版本、不再有 bugfix，也不会再有更新去修复可能被发现的安全漏洞。**已有的 Ingress NGINX 部署将继续正常运行，安装构件也仍然可用。**

我们建议你迁移到众多替代方案中的某一个。可以考虑[迁移到 Gateway API](https://gateway-api.sigs.k8s.io/guides/)，它是 Ingress 的现代替代品。如果你必须继续使用 Ingress，Kubernetes 文档中[列出了许多替代 Ingress controller](https://kubernetes.io/docs/concepts/services-networking/ingress-controllers/)。下文将进一步介绍 Ingress NGINX 的历史与现状，以及后续步骤。

## 关于 Ingress NGINX

[Ingress](https://kubernetes.io/docs/concepts/services-networking/ingress/) 是把网络流量导向 Kubernetes 上运行的工作负载的最初的、对用户友好的方式。（[Gateway API](https://kubernetes.io/docs/concepts/services-networking/gateway/) 是实现许多相同目标的更新方式。）要让一个 Ingress 在你的集群中真正生效，必须有[某个 Ingress controller](https://kubernetes.io/docs/concepts/services-networking/ingress-controllers/) 在运行。可选的 Ingress controller 很多，它们服务于不同的用户和场景：有些是云厂商专属的，另一些则有更普遍的适用性。

[Ingress NGINX](https://www.github.com/kubernetes/ingress-nginx) 曾经就是一个 Ingress controller，它诞生于 Kubernetes 项目早期，最初是作为该 API 的示例实现开发的。凭借极高的灵活性、广泛的功能覆盖以及与任何特定云或基础设施提供商的解耦，它变得极受欢迎。此后，Kubernetes 项目内的社区团体与云原生厂商又创建了许多其他 Ingress controller。Ingress NGINX 一直是其中最流行的之一，被许多托管 Kubernetes 平台以及数不清的独立用户集群所部署。

## 历史与挑战

Ingress NGINX 的广度与灵活性也带来了维护难题。云原生软件不断变化的期望又增加了复杂性。有些曾经被认为是「好用选项」的能力，如今被视为严重的安全缺陷——例如通过 `snippets` 注解注入任意 NGINX 配置指令的能力。昨天的灵活性变成了今天难以逾越的技术债。

尽管 Ingress NGINX 在用户中如此流行，它一直都面临维护者不足或勉强够用的问题。多年来，项目里只有一两个人做开发，而且是利用自己的业余时间、下班之后和周末。去年，Ingress NGINX 的维护者[宣布](https://kccncna2024.sched.com/event/1hoxW/securing-the-future-of-ingress-nginx-james-strong-isovalent-marco-ebert-giant-swarm)了他们逐步收尾 Ingress NGINX、并与 Gateway API 社区一起开发替代 controller 的计划。遗憾的是，即便那次公告也没能为「帮助维护 Ingress NGINX」或「开发 InGate 来替代它」带来额外的兴趣。（InGate 的开发从未推进到能成为成熟替代品的程度；它也将一并退休。）

## 现状与后续步骤

目前 Ingress NGINX 处于「尽力而为」的维护状态。SIG Network 与 Security Response Committee 已经穷尽了寻找额外支持、让 Ingress NGINX 可持续发展的努力。为了优先保障用户安全，我们必须让这个项目退休。

2026 年 3 月，Ingress NGINX 的维护将停止，项目将被[归档退休](https://github.com/kubernetes-retired/)。此后不会再有新版本、不再有 bugfix，也不会再有更新去修复可能被发现的安全漏洞。GitHub 仓库会转为只读，并保留供参考。

已有的 Ingress NGINX 部署不会被弄坏。Helm chart 与容器镜像等既有项目构件将继续可用。

在大多数情况下，你可以用集群管理员权限执行下面这条命令，检查自己是否在使用 Ingress NGINX：

```
kubectl get pods --all-namespaces --selector app.kubernetes.io/name=ingress-nginx
```

我们要感谢 Ingress NGINX 的维护者创建并维护这个项目所付出的努力——他们的投入令人敬佩。这个 Ingress controller 已经在世界各地的数据中心和家庭实验室里承载了数十亿次请求。从很多方面来说，没有 Ingress NGINX 就没有今天的 Kubernetes，我们感谢这么多年来的非凡付出。

**SIG Network 与 Security Response Committee 建议所有 Ingress NGINX 用户立即开始向 Gateway API 或其他 Ingress controller 迁移。** Kubernetes 文档中列出了许多选择：[Gateway API](https://gateway-api.sigs.k8s.io/guides/)、[Ingress](https://kubernetes.io/docs/concepts/services-networking/ingress-controllers/)。与你合作的 vendor 可能还提供其他选项。

> 💡 **译注**：为什么「不坏」反而比「直接停掉」更危险？Ingress NGINX 是集群的**南北向入口**，跑在数据面最前面，一旦出现可通过恶意请求触发的漏洞，攻击者拿到的是「无需认证的集群入口」。退休后代码冻结、CVE 不再修，意味着未来每一个新披露的 NGINX 或相关组件漏洞都会长期悬在你身上，而你的监控对此毫无感知——不会有新版本通知你。所以风险不是「哪天突然宕机」，而是「某天被利用而你还以为一切正常」，这也是官方把迁移称为「立即开始」而不是「明年再说」的原因。反过来说，这也解释了为什么要选择 Gateway API 而不是再换一个 Ingress controller：前者把 L4/L7 路由拆成可组合的、由不同 vendor 实现的角色对象，避免再次把整个入口押在单一项目的维护者身上。

---

## 总结

- **时间线**：2026 年 3 月停止维护 → 仓库转只读归档；在 2026 年 3 月前只有「尽力而为」的维护，不承诺任何修复。
- **风险性质**：已有部署不会坏，但安全漏洞不再修，属于「静默滑向不可修补」的风险，不是可用性事件。
- **迁移优先级**：首选 Gateway API；若短期无法迁移，至少选择一个有 vendor 支持的替代 Ingress controller，并对现网 Ingress 做清单盘点。
- **自查方法**：`app.kubernetes.io/name=ingress-nginx` 这个 label 选择器能捞到绝大多数官方 chart 部署的实例，但自建 manifest 可能改了 label，需要配合镜像名与 namespace 再核一遍。
- **教训**：一个功能「太灵活」会挤压维护者的可持续性；snippets 式任意配置注入就是典型案例——能力边界越模糊，长期维护成本越高。
- 一句话：这不是一次功能下线，而是一次**供应链层面的安全交接**，越早迁移，越不被动。
