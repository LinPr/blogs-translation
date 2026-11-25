# Kubernetes Ingress gRPC 实战：用《沙丘》语录服务打通南北向流量

> 原文标题：Kubernetes Ingress gRPC example with a Dune quote service
> 原文链接：https://www.cncf.io/blog/2021/09/24/kubernetes-ingress-grpc-example-with-a-dune-quote-service/
> 发布日期：2021-09-24
> 原文作者：Viktor Gamov（Kong Principal Developer Advocate）

---

## 核心要点

- 把 gRPC 服务暴露到集群外，需要三处配置对不上就通不了：Service 上的 `konghq.com/protocol: grpcs`、Ingress 上的 `konghq.com/protocols: grpc,grpcs`，以及 9001 端口在 Service / Ingress / 容器三处保持一致。
- gRPC 基于 HTTP/2 传输、用 Protobuf 做接口定义，具备双向流与高效二进制编码，这是传统 REST 难以覆盖的；Kong 因为支持 TCP/TLS 层代理，才得以把 gRPC 与 REST 统一管理。
- 示例服务返回用 `stream QuoteMessage` 声明服务端流式接口，同一份 proto 在 `GetQuote`（一元）与 `GetQuoteStream`（流）两个方法上对比，可验证网关是否真的支持 streaming。
- 服务端开启了 TLS，因此 Service 与 Ingress 必须标注 `grpcs` 而不是 `grpc`；本示例用自签名证书，生产环境必须换成受信任 CA 签发的证书。
- 证书自动化靠 cert-manager + `kubernetes.io/tls-acme: "true"` + `cert-manager.io/cluster-issuer: letsencrypt-prod`，由 Let's Encrypt 签发后应用才能在 443 端口对外提供 TLS。
- 用 Insomnia 载入 proto 文件即可直接调试，`GetQuote` 返回单条语录、`GetQuoteStream` 一次返回 10 条，服务端 interceptor 会把所有调用记入日志。

## 导读

这篇教程回答一个很具体的问题：一个开启了 TLS 的 gRPC 服务，怎样通过 Kong Ingress Controller 暴露到 Kubernetes 集群之外，并且真的能被 gRPC 客户端调通。作者用一个「《沙丘》语录服务」做例子，从 proto 定义讲到 Deployment、Service、Ingress 三段 YAML，再讲到 cert-manager 自动签发证书，最后用 Insomnia 验证一元调用和流式调用。读完你能拿到一份可直接照抄的配置清单，也会明白为什么协议注解写错一个字母，流量就在网关那一层被降级或拒掉。

---

API 形态各异。这篇教程演示一个 Kubernetes Ingress 的 gRPC 例子：如何把 gRPC 服务部署到 Kubernetes，并用 Kong 的 Kubernetes Ingress Controller 为该服务提供外部访问。

顺便为即将上映的真人电影《沙丘》预热一下——我基于 Frank Herbert 的原著做了一个投递《沙丘》语录的 Kubernetes 服务。这本书大概算得上史上最出色的科幻小说之一……你怎么看？欢迎在 Twitter 上告诉我 [@GAMUSSA](https://twitter.com/gAmUssA)。

在进入代码之前，先回顾几个基础概念。

## gRPC 如何与 Kong 配合

gRPC 是 Google 在 2015 年最早提出的过程调用框架。它以 HTTP/2 作为传输协议、以 Protocol Buffer（Protobuf）作为接口定义语言，近年采用率持续上升。gRPC 具备一些传统 REST API 难以做到的能力，例如双向流和高效的二进制编码。

[Kong](https://konghq.com/) 支持 TCP 流，可以代理任何构建在 TCP 或 TLS 之上的协议。我们认为，原生支持 gRPC 能让不断增长的用户群用 Kong 统一管理 REST 与 gRPC 服务。

基础讲完，来看看我这个 [Dune Quote 服务](https://github.com/gAmUssA/quotes-service)的 Protobuf 定义。

## Protobuf 定义

这份 Protobuf 定义里包含一个 quote 服务，它有两个方法。第一个方法对任意 gRPC 请求返回一条简单的语录。该方法不需要任何入参，因此用 Protobuf 的 empty 类型；返回的则是一条 quote 消息，其中包含一个 message 字段。

另一个方法是 `GetQuoteStream`，同样不需要传参，这里也用了 empty 类型。但在这个方法里，我返回的是这些结果的流。

```
syntax = "proto3";
 
package io.kong.developer.quoteservice;
 
import "google/protobuf/empty.proto";
 
option java_multiple_files = true;
option java_package = "io.kong.developer.quoteservice";
 
service QuoteService {
 
  rpc GetQuote(google.protobuf.Empty) returns (QuoteMessage) ;
  
  rpc GetQuoteStream(google.protobuf.Empty) returns (stream QuoteMessage) ;
 
}
 
message QuoteMessage{
  string message = 1;
}
```

我用 Java 生成服务端实现。不过你也可以拿这份 proto 文件，用自己惯用的任何语言实现这个服务。

Protobuf 为不同语言提供了多种工具，其中包含支持你所选语言的代码生成器。

接下来看看 Dune Quote 服务的 Deployment。

## Kubernetes Deployment 审视

Deployment 里用的是同一个镜像，但线上服务使用的是 version 3。

```
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: dune-quote-service
spec:
  replicas: 1
  selector:
    matchLabels:
      app: dune-quote-service
  template:
    metadata:
      labels:
        app: dune-quote-service
    spec:
      containers:
        - image: gamussa/reactive-quote-service:0.0.3
          imagePullPolicy: Always
          name: dune-quote-service
          ports:
            - containerPort: 9001
          env:
            - name: GRPC_SERVER_PORT
              value: "9001"
            - name: GRPC_SERVER_SECURITY_ENABLED
              value: "true"
            - name: GRPC_SERVER_SECURITY_CERTIFICATECHAIN
              value: "file:/mnt/grpc-cert-chain/server.crt"
            - name: GRPC_SERVER_SECURITY_PRIVATEKEY
              value: "file:/mnt/grpc-pk/server.key"
          volumeMounts:
            - mountPath: /mnt/grpc-cert-chain
              name: grpc-cert-chain
            - mountPath: /mnt/grpc-pk
              name: grpc-pk
      volumes:
        - name: grpc-cert-chain
          secret:
            secretName: grpc-cert-chain
        - name: grpc-pk
          secret:
            secretName: grpc-pk
```

应用会在 9001 端口上跑 `GRPC_SERVER`，该端口随后由 Service 在集群内部暴露出去。

服务启用了安全传输，因此我在 gRPC server 的私钥部分提供了一些证书。

```
          name: dune-quote-service
          ports:
            - containerPort: 9001
          env:
            - name: GRPC_SERVER_PORT
              value: "9001"
            - name: GRPC_SERVER_SECURITY_ENABLED
              value: "true"
            - name: GRPC_SERVER_SECURITY_CERTIFICATECHAIN
              value: "file:/mnt/grpc-cert-chain/server.crt"
            - name: GRPC_SERVER_SECURITY_PRIVATEKEY
              value: "file:/mnt/grpc-pk/server.key"
```

这个例子里我用的是自签名 TLS 证书。生产环境中你需要使用由自己信任的 CA 签发的证书。

我创建了 Secret，然后把 Secret 以文件的形式挂载进 Deployment。

```
        volumeMounts:
            - mountPath: /mnt/grpc-cert-chain
              name: grpc-cert-chain
            - mountPath: /mnt/grpc-pk
              name: grpc-pk
```

## Service 审视

Service 用 9001 作为目标端口。注意第 6 行的限制项 `konghq.com/protocol`。因为我这个服务启用了安全传输，它要以 gRPC 协议响应，所以我需要告知 Kong Gateway：该服务理解 gRPCS 协议。

```
---
apiVersion: v1
kind: Service
metadata:
  annotations:
    konghq.com/protocol: grpcs
  name: dune-quote-service
  labels:
    app: dune-quote-service
spec:
  ports:
    - name: grpc
      port: 9001
      targetPort: 9001
  selector:
    app: dune-quote-service
```

最后但并非最不重要的一点：我需要创建 Ingress。

## Ingress 配置

你会看到一些熟悉的东西，比如 `ingress.class`，它对应我使用的开源 Kong Ingress Controller。此外这里还有一个注解 `konghq.com/protocols`。

```
---
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: dune-quote-service
  annotations:
    konghq.com/protocols: grpc,grpcs
    kubernetes.io/ingress.class: kong
    kubernetes.io/tls-acme: "true"
    cert-manager.io/cluster-issuer: letsencrypt-prod
spec:
  tls:
    - secretName: kong.gamov.dev
      hosts:
        - kong.gamov.dev
  rules:
    - host: kong.gamov.dev
      http:
        paths:
          - path: /
            pathType: ImplementationSpecific
            backend:
              service:
                name: dune-quote-service
                port:
                  number: 9001
```

这份 Ingress 配置让 Kong Gateway 知道我们预期什么样的客户端接入。这里我们是为 gRPCS 创建 Ingress，因为预期是 gRPC 客户端连接该服务，我们使用的协议是 gRPC 或 gRPCS。

在部署 Kubernetes 服务之前，需要先装好 Kong Ingress Controller 和 Kubernetes cert-manager。

## Ingress Controller 与 Cert Manager 配置

我已经装好了 Kong Ingress Controller。如果还没装，可以跟着我之前的[入门教程](https://konghq.com/blog/kubernetes-ingress-api-gateway)操作。

我把集群配置为使用 cert-manager，证书由 Let's Encrypt 签发。Kong 的文档里有一份[面向 cert-manager 的入门指南](https://docs.konghq.com/kubernetes-ingress-controller/1.3.x/guides/cert-manager/)，可以帮你把 Kong Ingress Controller 与 API Gateway 配置成使用自动签发的 TLS 证书。

接着需要按 [Kubernetes cert-manager 文档](https://cert-manager.io/docs/installation/kubernetes/)操作。

之后就能从 CA 申请 TLS 证书，应用也就可以用 443 端口的 TLS 与外部客户端通信了。

这就是我加 `kubernetes.io/tls-acme` 注解的原因：为集群启用自动证书管理扩展。我用的是 Let's Encrypt 生产版服务器来获取证书。

```
kubernetes.io/tls-acme: "true"
cert-manager.io/cluster-issuer: letsencrypt-prod
```

接下来是配置 Ingress：我需要声明 Ingress 使用 TLS，并为这个域名签发证书。该域名对应 Google Cloud Platform 分配的外部 IP 地址。

```
spec:
  tls:
    - secretName: kong.gamov.dev
      hosts:
        - kong.gamov.dev
```

针对特定路径的规则是同样的配置。默认情况下，这条路径就对应我的 Dune Quote 服务。

```
- path: /
            pathType: ImplementationSpecific
            backend:
              service:
                name: dune-quote-service
                port:
                  number: 9001
```

入站流量会以 gRPC 或 gRPCS 协议监听。我的 Kong Gateway 与 Dune Quote 服务之间也会使用 gRPCS 协议，因为服务本身就是以 gRPCS 部署的。

```
   konghq.com/protocols: grpc,grpcs
   kubernetes.io/ingress.class: kong
   kubernetes.io/tls-acme: "true"
   cert-manager.io/cluster-issuer: letsencrypt-prod
```

下图把这条链路上每一跳的协议串起来看：

{{< figure src="/images/posts/cncf/152-kubernetes-ingress-grpc-example-with-a-dune-quote-service/01-flow.svg" caption="外部 gRPC 客户端的请求先以 gRPCS 抵达 Kong Gateway（443），由 Ingress 规则路由到 dune-quote-service，Service 用 grpcs 协议转发到 9001 端口的 Pod；容器内的 gRPC server 再以 TLS 证书校验身份。" >}}

## 部署 Kubernetes 服务

部署之前，需要先提供两个 Secret。

可以用下面的脚本提供 Secret。它会生成一份自签名证书，然后把该证书与私钥分别应用为 Secret。

```
#!/usr/bin/env bash
 
openssl req -x509 -nodes -subj "/CN=gamov.dev" -newkey rsa:4096 -sha256 -keyout server.key -out server.crt -days 3650
 
kubectl create secret generic grpc-cert-chain --from-file=server.crt=server.crt
kubectl create secret generic grpc-pk --from-file=server.key=server.key
```

接着重启 Deployment，把服务拉起来。

## 测试服务

服务起来之后，可以用 [Insomnia](https://support.insomnia.rest/article/188-grpc) 请求它。

在 Insomnia 里上传我们的 proto 文件。上传完成后就能看到两个方法：`GetQuote` 和 `GetQuoteStream`。

调用 `GetQuote`，会拿到几条《沙丘》的语录。成功。

再看看流式是否可用——切到 `GetQuoteStream`。点击 **Start**，响应里包含来自 gRPCS 服务端的 10 条回复。很好。

我的实现里还有一个 interceptor，会把这个服务的所有调用都记录到日志。

## 收尾

这篇文章演示了如何把 gRPC 服务部署到 Kubernetes，并通过 Kong Ingress Controller 在集群之外暴露它。

**完成这个 Kubernetes Ingress gRPC 示例后，以下这些 Kubernetes 教程可能对你有帮助：**

- [Configuring a Kubernetes Application on Kong Konnect](https://konghq.com/blog/kubernetes-kong-konnect/)
- [Managing Docker Apps With Kubernetes Ingress Controller](https://konghq.com/blog/docker-kubernetes-ingress-controller/)
- [Implementing Traffic Policies in Kubernetes](https://konghq.com/blog/traffic-policies-kubernetes/)

## 总结

- **三处协议注解必须自洽**：Service 写 `konghq.com/protocol: grpcs`（单数，描述「我如何响应」），Ingress 写 `konghq.com/protocols: grpc,grpcs`（复数，描述「我接受哪些入站协议」）。这两者语义不同，不是笔误，混用会导致网关按错误协议解码 HTTP/2 帧。
- **端口 9001 要在三处对齐**：`containerPort`、Service 的 `port`/`targetPort`、Ingress backend 的 `number`。任何一处不一致，表现都是 gRPC 层面的 `Unavailable`，而不是直观的连接拒绝。
- **证书链路是真正的门槛**：本示例用 `openssl req -x509` 自签 `CN=gamov.dev` 证书并塞进 Secret；生产环境这条路径会失效——客户端不信任自签 CA。要么换成公有 CA，要么把自签 CA 分发到所有客户端。
- **cert-manager 注解只是在「申请」，不是「已签发」**：`kubernetes.io/tls-acme: "true"` 与 `cert-manager.io/cluster-issuer: letsencrypt-prod` 生效的前提是 cert-manager 已安装、ClusterIssuer 已就绪、域名已解析到 Ingress 的外部 IP。这三者缺一，证书会一直停在 `CertificateRequest` 阶段。
- **判断网关是否真的支持 streaming，要看流式方法而不是一元方法**：`GetQuote` 走通只能证明连通性；`GetQuoteStream` 一次收到 10 条回复，才证明 Kong 没有把服务端流缓冲成单次响应。

> 💡 **译注**：为什么 Ingress 上的注解要同时写 `grpc` 和 `grpcs` 两个值？因为 Kong 的 `konghq.com/protocols` 描述的是「这个 Ingress 背后的上游允许用哪些协议与之通信」，它决定 Kong 生成 upstream 时的协议集合。只写 `grpc` 而服务端其实开了 TLS，Kong 会用明文 HTTP/2 去连 9001 端口，握手直接失败；只写 `grpcs` 又会拒掉那些没走 TLS 的测试客户端。写成集合，是为了让规约同时覆盖迁移期与稳定期两种客户端，而不是让读者「两个都试试」。
