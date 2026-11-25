# 用 KPNG 编写专用的 kube-proxy

> 原文标题：Use KPNG to Write Specialized kube-proxiers
> 原文链接：https://kubernetes.io/blog/2021/10/18/use-kpng-to-write-specialized-kube-proxiers/
> 发布日期：2021-10-18
> 原文作者：Lars Ekman (Ericsson)

---

## 核心要点

- `service.kubernetes.io/service-proxy-name` 这个既有标签是整套机制的**开关**：给 Service 打上它，内置 `kube-proxy` 就会直接忽略该 Service。
- kpng（Kubernetes Proxy NG）把 Service 实现拆成两部分：**controller 负责 watch API、聚合状态，backend 负责真正的负载均衡**，两者之间用 gRPC 通信。
- 一个 controller 可以同时接**多个 backend**，开发调试时可以让 `kpng-json` 与真实 backend 并行运行、互相印证。
- backend 写作门槛极低：一个完整的 `kpng-json` backend 只有约 10 行 Go 代码，因为它只需要消费 `client.ServiceEndpoints`。
- 「所有流量转发到本地端点」这类需求只需**一条 iptables 规则**，例如 `ip6tables -t nat -A PREROUTING -d 1000::55/128 -j DNAT --to-destination 1100::202`。
- 文章发表时 kpng 仍处于**早期开发阶段**，定位是展示「未来如何自建专用 proxier」，而非生产可用方案。

## 导读

有些场景需要 kube-proxy 做不到的转发行为——例如把某个 external IP 上的全部流量统统导到本地某个 Pod，不管端口和上层协议是什么。给内置 kube-proxy 加功能要经过漫长的上游流程，还很可能被拒。这篇文章介绍了另一条路：用 kpng 当库，自己写一个专用 proxier，同时用 `service-proxy-name` 标签把这类 Service 从内置 kube-proxy 手里「摘」出来，两者互不干扰。文中给出了 Service 清单、controller 的启动命令、极简 backend 的完整代码，以及一个把它接到 iptables 上的可运行示例。

---

本文将向你展示如何用 Kubernetes Proxy NG（[kpng](https://github.com/kubernetes-sigs/kpng)）创建一个专用（specialized）的、kube-proxy 风格的服务网络 proxier，同时不干扰现有的 kube-proxy。kpng 项目旨在革新 Kubernetes 默认的 Service 实现——即 "kube-proxy"。kpng 的一个重要特性是它可以作为库（library）使用，从而在 K8s 之外创建 proxier。这对「替换 kube-proxy」的 CNI 插件很有用，同时也让任何人都能为特定目的创建自己的 proxier 成为可能。

## 定义一个使用专用 proxier 的 Service

```
apiVersion: v1
kind: Service
metadata:
  name: kpng-example
  labels:
    service.kubernetes.io/service-proxy-name: kpng-example
spec:
  clusterIP: None
  ipFamilyPolicy: RequireDualStack
  externalIPs:
  - 10.0.0.55
  - 1000::55
  selector:
    app: kpng-alpine
  ports:
  - port: 6000
```

如果定义了 `service.kubernetes.io/service-proxy-name` 标签，`kube-proxy` 就会忽略这个 Service。自定义控制器可以 watch 带有「自己名字」标签的 Service——本例中是 `kpng-example`——并为其搭建专门的负载均衡。

`service.kubernetes.io/service-proxy-name` 标签[并不是新东西](https://kubernetes.io/docs/reference/labels-annotations-taints/#servicekubernetesioservice-proxy-name)，但到目前为止，写一个专用 proxier 还是相当困难。

专用 proxier 的常见用途被假定为处理某些 K8s 原生不支持的场景下的外部流量。这种情况下不需要 `ClusterIP`，所以本例使用「headless」Service。

> 💡 **译注**：为什么要靠一个标签而不是新字段来分流？因为 Service 是核心 API，任何字段变更都要走 API 变更流程，兼容成本高；而标签是「附加在已有对象上的元数据」，加一个标签就足以让另一套实现声明对某个 Service 的所有权，同时内置 kube-proxy 的过滤逻辑也只需读标签、无需改 API。这种「用注解/标签做插件协议」的做法在 Kubernetes 生态里非常常见（Ingress class、CNI、CSI 都是类似思路）。

## 使用 kpng 的专用 proxier

一个基于 [kpng](https://github.com/kubernetes-sigs/kpng) 的 proxier 由两部分组成：`kpng` controller 处理所有与 K8s API 相关的工作，一个「backend」实现负载均衡。backend 可以与 `kpng` controller 的二进制链接在一起，也可以是独立程序，通过 gRPC 与 controller 通信。

```
kpng kube --service-proxy-name=kpng-example to-api
```

这会启动 `kpng` controller，并告诉它只 watch service proxy name 为 "kpng-example" 的 Service。`to-api` 参数会打开一个供 backend 连接的 gRPC 服务端。

你可以在集群之外自己试一下，见下面的例子。

现在启动一个只把 controller 发来的更新打印出来的 backend。

```
$ kubectl apply -f kpng-example.yaml
$ kpng-json | jq     # (this is the backend)
{
  "Service": {
    "Namespace": "default",
    "Name": "kpng-example",
    "Type": "ClusterIP",
    "IPs": {
      "ClusterIPs": {},
      "ExternalIPs": {
        "V4": [
          "10.0.0.55"
        ],
        "V6": [
          "1000::55"
        ]
      },
      "Headless": true
    },
    "Ports": [
      {
        "Protocol": 1,
        "Port": 6000,
        "TargetPort": 6000
      }
    ]
  },
  "Endpoints": [
    {
      "IPs": {
        "V6": [
          "1100::202"
        ]
      },
      "Local": true
    },
    {
      "IPs": {
        "V4": [
          "11.0.2.2"
        ]
      },
      "Local": true
    },
    {
      "IPs": {
        "V4": [
          "11.0.1.2"
        ]
      }
    },
    {
      "IPs": {
        "V6": [
          "1100::102"
        ]
      }
    }
  ]
}
```

真正的 backend 会用某种机制把来自 external IP 的流量负载均衡到这些 endpoints 上。

下图是这个拆分结构的整体形状：

{{< figure src="/images/posts/kubernetes/404-use-kpng-to-write-specialized-kube-proxiers/01-kpng-architecture.svg"
    caption="kpng 的分工：controller 通过 --service-proxy-name 过滤 Service，把聚合后的 ServiceEndpoints 经 gRPC 推给 backend，由 backend 落地数据面规则。" >}}

## 编写 backend

`kpng-json` backend 长这样：

```
package main
import (
        "os"
        "encoding/json"
        "sigs.k8s.io/kpng/client"
)
func main() {
        client.Run(jsonPrint)
}
func jsonPrint(items []*client.ServiceEndpoints) {
        enc := json.NewEncoder(os.Stdout)
        for _, item := range items {
                _ = enc.Encode(item)
        }
}
```

（没错，这就是整个程序）

真正的 backend 当然会复杂得多，但这说明了 `kpng` 如何让你专注于负载均衡本身。

你可以让多个 backend 同时连接到一个 `kpng` controller，所以在开发或调试期间，让 `kpng-json` 这样的 backend 与真实 backend 并行运行会很有用。

## 示例

完整示例在[这里](https://github.com/kubernetes-sigs/kpng/tree/master/examples/pipe-exec)。

作为示例，我们实现一个 "all-ip" backend：它把发往 external IP 的所有流量都导向某个本地 endpoint，不管端口和上层协议。这个功能有一个 [KEP](https://github.com/kubernetes/enhancements/pull/2611)，本文的示例是它的极简版本。

要把某个 external 地址上所有流量导向本地某个 Pod，[只需要一条 iptables 规则](https://github.com/kubernetes/enhancements/pull/2611#issuecomment-895061013)，例如：

```
ip6tables -t nat -A PREROUTING -d 1000::55/128 -j DNAT --to-destination 1100::202
```

可以看到，地址就在 backend 的调用参数里，backend 要做的事情只有：

- 提取出 `Local: true` 的那些地址
- 为 `ExternalIPs` 配置 iptables 规则

做这件事的脚本可能长这样：

```
xip=$(cat /tmp/out | jq -r .Service.IPs.ExternalIPs.V6[0])
podip=$(cat /tmp/out | jq -r '.Endpoints[]|select(.Local == true)|select(.IPs.V6 != null)|.IPs.V6[0]')
ip6tables -t nat -A PREROUTING -d $xip/128 -j DNAT --to-destination $podip
```

这里假设上面的 JSON 输出被保存到 `/tmp/out`（[jq](https://jqlang.github.io/jq/) 是个*非常棒*的程序！）。

既然是示例，我们就把事情弄得非常简单：用上面 `kpng-json` backend 的一个小变体。它不只是打印，而是调用一个程序，并把 JSON 输出作为 `stdin` 传给它。这个 backend 可以独立测试：

```
CALLOUT=jq kpng-callout
```

其中 `jq` 可以换成你自己的程序或脚本。脚本可以照着上面的例子写。更多信息与完整示例请见 [kpng pipe-exec 示例](https://github.com/kubernetes-sigs/kpng/tree/master/examples/pipe-exec)。

## 小结

虽然 [kpng](https://github.com/kubernetes-sigs/kpng) 还处于早期开发阶段，这篇文章想展示的是：未来你可以怎样构建自己的专用 K8s proxier。你的应用唯一需要做的，就是在 Service 清单里加上 `service.kubernetes.io/service-proxy-name` 标签。

把新特性加进 `kube-proxy` 是一个冗长的过程，而且被拒绝的可能性并不小，所以「写一个专用 proxier」可能成为唯一的选择。

---

## 总结

- **分流靠标签，不靠改 API**：`service-proxy-name` 让内置 kube-proxy 主动放手，专用实现声明所有权，两套实现可以在同一个集群里共存。
- **controller 与 backend 解耦**：controller 承担所有 API watch 与状态聚合，backend 只关心「给我 endpoints，我来实现转发」，可以用 gRPC 独立进程部署，也可以链接进同一个二进制。
- **一个 controller 多 backend**：`kpng-json` 这类极简 backend 非常适合在开发期与真实 backend 并行跑，做对照与调试。
- **headless Service 是常态**：专用 proxier 通常处理 external IP 上的入向流量，不需要 ClusterIP，因此在示例里 `clusterIP: None`。
- **边界要说清楚**：文章写作时 kpng 仍在早期，示例是「可行性演示」，上生产前需要评估 kpng 当时的成熟度，以及 backend 自身对双栈、会话保持、健康检查的处理。
