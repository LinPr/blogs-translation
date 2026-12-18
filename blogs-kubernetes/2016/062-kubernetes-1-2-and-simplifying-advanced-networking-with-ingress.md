# Kubernetes 1.2 与用 Ingress 简化高级网络

> 原文标题：Kubernetes 1.2 and simplifying advanced networking with Ingress
> 原文链接：https://kubernetes.io/blog/2016/03/kubernetes-1-2-and-simplifying-advanced-networking-with-ingress/
> 发布日期：2016-03-31
> 原文作者：Prashanth Balasubramanian（independent）

---

## 核心要点

- 默认情况下 Service 和 Pod 的 IP 只在集群网络内可路由，落到边缘路由器上的外部流量要么被丢弃、要么被转发走；Ingress 就是为了解决「入站连接怎么进集群」。
- Ingress 是 API 资源，真正干活的是 **Ingress Controller**——一个以 Pod 形式部署的守护进程，watch ApiServer 的 `/ingresses` 端点，负责满足入口请求。
- 一个集群必须有且只有一个支持 TLS 的 Ingress controller，官方示例才能跑通；云上先在 `kube-system` 里找 Ingress controller 的 RC，没有就部署 nginx controller，或者用不到 100 行代码自己写一个。
- Ingress 跨 Service 生效，天然适合做负载均衡与集中式安全配置；类比 Go 语言就是「整个集群的 `net/http` Server」——只要创建对象，负载均衡就会自动配置好。
- 实际效果是：控制器把后端标记为健康后，访问 `:80` 的请求会被 301 重定向到 `:443`，并用给定的 TLS 证书终止连接。
- 1.2 阶段 Ingress 仍是 beta，后续范围还包括 DNS、更多 TLS 模式、SNI、L4 负载均衡、内容缓存与更丰富的健康检查。

## 导读

这篇文章回答的是「外部流量怎么优雅地进 Kubernetes 集群」。在 1.2 之前，你能做的是 NodePort 或 LoadBalancer，前者暴露高位端口、后者每个服务一个云负载均衡器，配置分散且昂贵。Ingress 把「路由规则」抽成一个 API 对象，把「怎么实现」留给控制器，于是 TLS 终止、基于域名的虚拟主机、路径分流都能集中声明。文章给出了一套可以直接照抄的验证流程：建 echoheaders 服务、造 TLS secret、建 Ingress、看着 IP 出现、用 curl 验证 301 跳转。读完你能理解 Ingress 与 Service 的职责切分，也知道为什么必须装 controller 才能生效。

---

***编者按：**这是[深入解读 Kubernetes 1.2 新特性系列](https://kubernetes.io/blog/2016/03/five-days-of-kubernetes-12)的第六篇。*
*Ingress 目前处于 beta 阶段，正在活跃开发中。*

在 Kubernetes 中，Service 和 Pod 的 IP 默认只能由集群网络路由。所有最终抵达边缘路由器的流量，要么被丢弃，要么被转发到别处。在 Kubernetes 1.2 里，我们改进了 Ingress 对象，以简化「让入站连接抵达集群服务」这件事。它可以被配置为给服务提供外部可达的 URL、对流量的负载均衡、终止 SSL、提供基于域名的虚拟主机等等。

### Ingress controller

如今用容器或虚拟机时，配置一个 Web 服务器或负载均衡器比它本该有的难度要难。大多数 Web 服务器配置文件彼此非常相似。有一些应用带着奇怪的小癖好，往往会把事情搞砸，但大多数情况下你可以对它们套用同样的逻辑并得到想要的结果。在 Kubernetes 1.2 中，Ingress 资源体现了这个想法：Ingress controller 的职责就是处理某一「类」Ingress 的所有怪癖（这一类可能只是负载均衡器的一个实例，也可能是更复杂的前端组合，提供 GSLB、CDN、DDoS 防护等）。Ingress Controller 是一个守护进程，以 Kubernetes Pod 形式部署，它 watch ApiServer 的 `/ingresses` 端点，以获知 [Ingress 资源](https://kubernetes.io/docs/user-guide/ingress/)的更新。它的工作就是满足入口（ingress）请求。

你的 Kubernetes 集群必须有且只有一个支持 TLS 的 Ingress controller，下面的示例才能工作。如果你在云厂商上，先到 `kube-system` namespace 里找一个 Ingress controller 的 RC。如果没有，你可以部署 [nginx controller](https://github.com/kubernetes/contrib/tree/master/ingress/controllers/nginx)，或者[自己写一个](https://github.com/kubernetes/contrib/tree/master/ingress/controllers#writing-an-ingress-controller)，代码不到 100 行。

请花一分钟看看现有控制器（gce、nginx）的已知限制。

下图示意流量与控制面的分工：

![Ingress controller 监听 ApiServer 的 /ingresses 端点，把 Ingress 规则翻译成自己的入口配置（如 nginx.conf）；外部 HTTPS 流量先到控制器，再由它按规则转发到后端 Service，最后到达 Pod。控制器是唯一真正干活的组件，Ingress 对象本身只是一份声明。](/images/posts/kubernetes/062-kubernetes-1-2-and-simplifying-advanced-networking-with-ingress/01-flow.svg)

### TLS 终止与 HTTP 负载均衡

由于 Ingress 跨 Service 生效，它特别适合做负载均衡和集中式的安全配置。如果你熟悉 Go 语言，Ingress 就相当于[`net/http` 的 `Server`](https://golang.org/pkg/net/http/#Server)——只不过作用于你整个集群。下面的例子展示如何配置 TLS 终止。处理入口流量时负载均衡不是可选项，所以只要创建这个对象，就会配置一个负载均衡器。

先创建一个测试 Service。这个例子里我们跑一个简单的 echo 服务器，这样你能确切看到发生了什么。源码在[这里](https://github.com/kubernetes/contrib/tree/master/ingress/echoheaders)。

```
$ kubectl run echoheaders   
--image=gcr.io/google\_containers/echoserver:1.3 --port=8080  
$ kubectl expose deployment echoheaders --target-port=8080   
--type=NodePort
```

如果你在云厂商上，请确认你能从集群外部通过节点端口访问到这个 Service。

```
$ NODE_IP=$(kubectl get node `kubectl get po -l run=echoheaders 
--template '{{range .items}}{{.spec.nodeName}}{{end}}'` --template
'{{range $i, $n := .status.addresses}}{{if eq $n.type 
"ExternalIP"}}{{$n.address}}{{end}}{{end}}')
$ NODE_PORT=$(kubectl get svc echoheaders --template '{{range $i, $e 
:= .spec.ports}}{{$e.nodePort}}{{end}}')
$ curl $NODE_IP:$NODE_PORT
```

这是一次健全性检查，确认一切按预期工作。如果最后一步卡住了，你可能需要一条[防火墙规则](https://github.com/kubernetes/contrib/blob/master/ingress/controllers/gce/BETA_LIMITATIONS.md#creating-the-firewall-rule-for-glbc-health-checks)。

现在创建 TLS secret：

```
$ openssl req -x509 -nodes -days 365 -newkey rsa:2048 -keyout   

/tmp/tls.key -out /tmp/tls.crt -subj "/CN=echoheaders/O=echoheaders"

$ echo " 
apiVersion: v1 
kind: Secret 
metadata:
  name: tls  
data: 
  tls.crt: `base64 -w 0 /tmp/tls.crt`  
  tls.key: `base64 -w 0 /tmp/tls.key`  
" | kubectl create -f
```

然后是 Ingress：

```
$ echo "

apiVersion: extensions/v1beta1

kind: Ingress

metadata:

  name: test

spec:

  tls:

  - secretName: tls
  backend:  
    serviceName: echoheaders  
    servicePort: 8080  
" | kubectl create -f -
```

你很快应该就能拿到一个负载均衡后的 IP：

```
$ kubectl get ing   
NAME      RULE      BACKEND            ADDRESS         AGE  
test      -         echoheaders:8080   130.X.X.X     4m
```

如果你等到 Ingress controller 把你的后端标记为健康，就应该能看到发往该 IP `:80` 的请求被重定向到 `:443`，并用给定的 TLS 证书终止连接。

```
$ curl 130.X.X.X  
\<html\>  
\<head\>\<title\>301 Moved Permanently\</title\>\</head\>\<body bgcolor="white"\>\<center\>\<h1\>301 Moved Permanently\</h1\>\</center\>
```

```
$ curl https://130.X.X.X -kCLIENT VALUES:client\_address=10.48.0.1command=GETreal path=/  

$ curl 130.X.X.X -Lk

CLIENT VALUES:client\_address=10.48.0.1command=GETreal path=/
```

### 后续工作

你可以通过文中的链接进一步了解 [Ingress API](https://kubernetes.io/docs/user-guide/ingress/) 或各类 controller。Ingress 仍处于 beta，我们很希望听到你的意见来把它养大。你可以通过编写 controller 或演进 API 来贡献。所有与「[ingress](https://www.google.com/webhp?sourceid=chrome-instant&ion=1&espv=2&ie=UTF-8#q=ingress%20meaning)」这个词含义相关的都在范围内，包括 DNS、不同的 TLS 模式、SNI、四层负载均衡、内容缓存、更多算法、更好的健康检查，这个清单还会继续。

参与的方式有很多。如果你对 Kubernetes 和网络特别感兴趣，可以关注：

- 我们的 [Networking slack 频道](https://kubernetes.slack.com/messages/sig-network/)
- 我们的 [Kubernetes Networking Special Interest Group](https://groups.google.com/forum/#!forum/kubernetes-sig-network) 邮件列表
- Big Data「Special Interest Group」，每两周在太平洋时间下午 3 点（15h00）于 [SIG-Networking hangout](https://zoom.us/j/5806599998) 开会

当然，想了解这个项目的更多总体信息，请访问 [www.kubernetes.io](http://kubernetes.io/)

> 💡 **译注**：这里容易踩的坑是误以为「建了 Ingress 就有入口」。Ingress 只是一份声明式的路由规则，真正把它变成 nginx.conf、GCE 负载均衡器或 Envoy 配置的是 controller。也因为如此，同一个 Ingress 对象在不同 controller 上行为可能不同（支持的注解、路径匹配语义都不一样），文中「一个集群必须有且只有一个支持 TLS 的 controller」就是这个意思——多个 controller 抢同一批 Ingress 会互相打架。

## 总结

- Ingress 把「入口路由规则」从实现里剥离出来：对象声明意图，controller 负责落地，这是 1.2 对网络模型最重要的一次抽象。
- 没有 controller 的 Ingress 对象什么都不会发生；而多个 controller 争抢同一批 Ingress 会互相打架，所以「集群里只有一个」是硬约束而非建议。
- Ingress 跨 Service 生效，因此 TLS 终止、基于域名的虚拟主机、路径分流可以集中配置，不必每个服务各买一个负载均衡器。
- 文中 `extensions/v1beta1` 与 `kubectl run`/`expose` 的写法在后续版本中都已移除，照着跑需要替换成 `networking.k8s.io/v1` 和 Deployment+Service 清单。
- 调试入口问题要分段验证：先确认 NodePort 可达（集群内网络与防火墙），再确认 Ingress 拿到 ADDRESS，最后确认 301 跳转与证书——跳过任何一段都会误判。
