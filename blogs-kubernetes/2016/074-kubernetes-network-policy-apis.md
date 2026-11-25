# SIG-Networking：Kubernetes 网络策略 API 将在 1.3 登场

> 原文标题：SIG-Networking: Kubernetes Network Policy APIs Coming in 1.3
> 原文链接：https://kubernetes.io/blog/2016/04/kubernetes-network-policy-apis/
> 发布日期：2016-04-18
> 原文作者：Chris Marino（Pani Networks）

---

## 核心要点

- Kubernetes 默认是**全开放**网络策略，任何 Pod 都能被任意来源访问；这对需要精细控制的多层应用与微服务是不合适的。
- 网络策略的最小模型只有两层：先在 namespace 上开启隔离，再用 Pod selector 选中一批 Pod、声明允许哪些流量进入。
- 隔离是**全局开关**：一旦在 namespace 上启用，该 namespace 内所有 Pod 的所有入向流量都会被阻断，必须再显式应用策略才能放通。
- 在 1.3 之前，实验性做法是通过 `ThirdPartyResource` 在 API Server 上注册 `network-policy.net.alpha.kubernetes.io` 端点，第三方控制器 watch 该端点来落地策略。
- 隔离开关写在 namespace 的 `net.alpha.kubernetes.io/network-isolation` annotation 上，取值为 `on` 或 `off`，默认 off。
- 当时已支持的有 Romana、OpenShift、OpenContrail、Calico；Cisco 和 VMware 在实现中。执行点都在宿主机上（host agent），未来也可能放到 hypervisor 甚至网络设备本身。

## 导读

这篇来自 SIG-Networking，讲的是 Network Policy 在成为正式 API 之前的过渡形态：先在 1.2 上用 ThirdPartyResource 把接口形状定下来，让各家 CNI 实现先跑起来，1.3 再收编为 Beta API。它回答的是「为什么我的 Pod 能被随便谁访问，以及我该怎么管住它」。读完你能理解 isolation 与 policy 这两层语义的先后关系、为什么隔离必须先于放通，以及外部控制器如何通过 watch API 把声明式策略翻译成节点上的封包过滤规则。文中那份 `allowIncoming` 的示例 JSON 是理解后续 `NetworkPolicy` 资源演进的基线。

---

***编者注：**本周我们集中介绍 [Kubernetes Special Interest Groups](https://github.com/kubernetes/kubernetes/wiki/Special-Interest-Groups-(SIGs))；今天这篇来自 Network-SIG 团队，介绍 1.3 中将登场的网络策略 API——用于安全、隔离与多租户的策略。*

[Kubernetes 网络 SIG](https://kubernetes.slack.com/messages/sig-network/) 从去年年底开始定期开会，推动把网络策略引入 Kubernetes，现在我们开始看到这项工作的成果。

许多用户面临的一个问题是：Kubernetes 的开放访问网络策略，不适合那些需要对访问 Pod 或 Service 的流量做更精确控制的应用。今天，这可能是一个多层应用，只允许来自某一层相邻层的流量。但随着新的云原生应用通过组合微服务来构建，控制这些服务之间流动的流量变得更为关键。

在大多数 IaaS 环境（公有与私有皆然）中，这类控制是通过让虚拟机加入「安全组」来实现的：到组成员的流量由网络策略或访问控制列表（ACL）定义，并由网络封包过滤器强制执行。

> 💡 **译注**：这里说的「安全组」思路正是 Network Policy 的设计原型。区别在于 IaaS 里安全组的成员是 VM、身份相对稳定；而 Kubernetes 里 Pod 会被反复重建、IP 不断变化，所以策略必须以 **label selector** 而不是 IP 来表达成员身份，这也是为什么下文的策略对象里出现的是 `segment: backend` 这样的标签条件。

Network SIG 的工作从识别[具体的用例场景](https://docs.google.com/document/d/1blfqiH4L_fpn33ZrnQ11v7LcYP0lmpiJ_RaapAPBbNU/edit?pref=2&pli=1)开始，这些场景需要基础网络隔离来增强安全性。为这些简单且常见的用例把 API 设计对很重要，因为它们同时也是 Kubernetes 内多租户所需的更复杂网络策略的基础。

从这些场景出发，考虑了几种可能的方案，并定义了一份最小化的[策略规范](https://docs.google.com/document/d/1qAm-_oSap-f1d6a-xRTj6xaH1sYQBfK36VyjB5XOZug/edit)。基本思路是：如果在每个 namespace 上启用隔离，那么就选中特定的 Pod，并声明允许哪些类型的流量进入这些 Pod。

快速支持这个实验性 API 最简单的方式，是以 ThirdPartyResource 扩展的形式挂到 API Server 上——这在 Kubernetes 1.2 中已经可行。

如果你不熟悉它的工作方式：Kubernetes API 可以通过定义 ThirdPartyResource 来扩展，从而在指定 URL 上创建一个新的 API 端点。

#### third-party-res-def.yaml

```yaml
kind: ThirdPartyResource
apiVersion: extensions/v1beta1
metadata:
  name: network-policy.net.alpha.kubernetes.io
description: "Network policy specification"
versions:
- name: v1alpha1
```

```bash
$ kubectl create -f third-party-res-def.yaml
```

这会创建一个 API 端点（每个 namespace 一个）：

```
/net.alpha.kubernetes.io/v1alpha1/namespace/default/networkpolicys/
```

第三方网络控制器现在可以监听这些端点，并在资源被创建、修改或删除时做出相应反应。*注意：随着 Kubernetes 1.3 发布——Network Policy API 以 Beta 形式发布时——就不再需要像上面那样创建 ThirdPartyResource API 端点了。*

网络隔离默认关闭，因此所有 Pod 可以像平常一样通信。但重要的是要知道：一旦开启网络隔离，所有 namespace 中所有 Pod 的所有流量都会被阻断，这意味着开启隔离会改变你的 Pod 的行为

网络隔离通过在 namespace 上定义 *network-isolation* annotation 来开启，如下所示：

```
net.alpha.kubernetes.io/network-isolation: [on | off]
```

一旦开启网络隔离，就**必须应用**显式的网络策略才能让 Pod 之间通信。

策略规范可以应用到 namespace 上，用来定义策略细节，如下所示：

```json
POST /apis/net.alpha.kubernetes.io/v1alpha1/namespaces/tenant-a/networkpolicys/

{
  "kind": "NetworkPolicy",
  "metadata": {
    "name": "pol1"
  },
  "spec": {
    "allowIncoming": {
      "from": [
        { "pods": { "segment": "frontend" } }
      ],
      "toPorts": [
        { "port": 80, "protocol": "TCP" }
      ]
    },
    "podSelector": { "segment": "backend" }
  }
}
```

在这个例子中，名为 **tenant-a** 的 namespace 会按上述内容应用策略 **pol1**。具体来说，带有 **segment** 标签 **backend** 的 Pod 将允许接收来自带有 **segment** 标签 **frontend** 的 Pod 的 TCP 80 端口流量。

今天，Romana、OpenShift、OpenContrail 和 Calico 已支持应用到 namespace 与 Pod 的网络策略。Cisco 和 VMware 也在实现中。Romana 和 Calico 最近在 KubeCon 上演示了这些能力配合 Kubernetes 1.2 的效果。可以在这里观看他们的演讲：[Romana](https://www.youtube.com/watch?v=f-dLKtK6qCs)（[幻灯片](http://www.slideshare.net/RomanaProject/kubecon-london-2016-ronana-cloud-native-sdn)）、[Calico](https://www.youtube.com/watch?v=p1zfh4N4SX0)（[幻灯片](http://www.slideshare.net/kubecon/kubecon-eu-2016-secure-cloudnative-networking-with-project-calico)）。

**它是怎么工作的？**

每种方案都有各自的具体实现细节。目前它们依赖某种运行在宿主机上的执行机制，但未来的实现也可能把策略应用在 hypervisor 上，甚至直接由网络自身来执行。

外部策略控制软件（具体细节因实现而异）会监听新的 API 端点，关注 Pod 被创建和/或新策略被应用的事件。当出现需要配置策略的事件时，监听者会识别到变化，控制器则通过配置接口并应用策略来响应。下图展示了一个 API 监听器与策略控制器，通过 host agent 在本地应用网络策略来响应更新。Pod 上的网络接口由宿主机上的 CNI 插件配置（图中未画出）。

{{< figure src="/images/posts/kubernetes/074-kubernetes-network-policy-apis/01-enforcement.svg" caption="策略的执行是一条两段式链路：控制面把声明式的 NetworkPolicy 对象暴露为 API，节点侧的监听器与控制器负责把它翻译成具体的封包过滤规则并写入 host agent；Kubernetes 本身只提供表达意图的接口，实际拦截发生在节点上。" >}}

如果你之前因为网络隔离和/或安全顾虑而对用 Kubernetes 开发应用持观望态度，这些新的网络策略在提供你所需的控制力方面前进了一大步。不必等到 Kubernetes 1.3——网络策略现在就可以用，它以实验性 API 的形式作为 ThirdPartyResource 启用。

如果你对 Kubernetes 和网络感兴趣，有几种参与方式——来加入我们：

- 我们的 [Networking Slack 频道](https://kubernetes.slack.com/messages/sig-network/)
- 我们的 [Kubernetes Networking Special Interest Group](https://groups.google.com/forum/#!forum/kubernetes-sig-network) 邮件列表

Networking「Special Interest Group」每两周一次、太平洋时间下午 3 点（15h00）在 [SIG-Networking hangout](https://zoom.us/j/5806599998) 开会。

## 总结

- 记住两层语义的顺序：**先隔离、后放通**。隔离是 namespace 级的全阻断开关，策略是在阻断之上开洞；只写策略不开隔离，策略不会生效。
- 默认全开放是 2016 年 Kubernetes 的既有行为，开启隔离属于会改变现网行为的操作，迁移前必须盘点所有入向依赖，否则会直接切断流量。
- `allowIncoming`、`podSelector` 这套字段是 alpha 名称，1.3 收编为 Beta 时字段结构发生了变化（例如 `ingress`/`egress` 与 `from`/`ports` 的引入），照抄本文 JSON 到新集群上是行不通的。
- ThirdPartyResource 本身在后续版本中被 CustomResourceDefinition 取代，因此这篇文章描述的注册方式只剩历史意义，但「控制器 watch API → 翻译成节点规则」这套架构至今没变。
- 执行点值得留意：原文明确说策略由 host agent 在宿主机上落地，也有实现把执行放到 hypervisor 甚至网络设备上——这决定了策略是「Pod 内可见」还是「出 Pod 就被拦」，排查丢包时的抓包位置完全不同。
