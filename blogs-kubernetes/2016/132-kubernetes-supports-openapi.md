# Kubernetes 支持 OpenAPI

> 原文标题：Kubernetes supports OpenAPI
> 原文链接：https://kubernetes.io/blog/2016/12/kubernetes-supports-openapi/
> 发布日期：2016-12-23
> 原文作者：Mehdy Bohlool（Google）

---

## 核心要点

- Kubernetes 早在 1.4 就以 alpha 形式支持 OpenAPI spec（旧的 swagger 2.0），但 spec 是由现有模型升级而来，1.5 起改为**直接从源码自动生成**，从此 spec 与文档永远跟 API 定义同步。
- 在此之前支持的 swagger 1.2 spec 既不完整也不合法，导致基于它生成工具和客户端非常困难——这是这次重做的直接动因。
- spec 按 GroupVersion 分模块（modular），为「不同 GroupVersion 由不同 API server 提供」这一未来方向留了余地。
- 两种获取方式：`kube-apiserver` 的 `/swagger.json`（只含该 server 启用的 GroupVersion，最新）和 GitHub 仓库里的 `api/openapi-spec/swagger.json`（含全部核心 GroupVersion）。
- 有了合法 spec，swagger-codegen 之类的工具可以直接生成文档和客户端；官方还推出了受支持的 [python client](https://github.com/kubernetes-incubator/client-python) 作为模板。

## 导读

这篇文章解释 Kubernetes 为什么要把 API spec 从「手写/升级出来的 swagger」换成「从源码自动生成的 OpenAPI」。问题的起点很具体：旧的 swagger 1.2 spec 不完整也不合法，生成器无法可靠地据此产出客户端。1.4 先把模型和操作升级到 OpenAPI（原 swagger 2.0）并标为 alpha，1.5 则补上了「自动生成」这一环，让 spec、代码、文档三者同源。文章给了读单个 Pod 的 spec 片段、py 客户端调用示例、以及 codegen 产出的文档样式，最后说明从哪拿 spec、用哪些工具、去哪里反馈。读完你能明白「spec 有效」对一个 API 生态意味着什么，也能判断自动生成的客户端还缺什么。

---

***编者按：**本文是关于 Kubernetes 1.5 新特性的[系列深度文章](/blog/2016/12/five-days-of-kubernetes-1-5/)之一。*

[OpenAPI](https://www.openapis.org/) 让 API 提供者可以定义自己的操作与模型，并让开发者能自动化他们的工具、生成自己喜欢的语言的客户端来与该 API server 通信。Kubernetes 支持 swagger 1.2（OpenAPI spec 的旧版本）已经有一段时间了，但那份 spec 既不完整也不合法，导致基于它生成工具/客户端很困难。

在 Kubernetes 1.4 中，我们通过升级现有的模型与操作，引入了对 OpenAPI spec（在被捐赠给 [Open API Initiative](https://www.openapis.org/about) 之前称为 swagger 2.0）的 alpha 支持。从 [Kubernetes 1.5](https://kubernetes.io/blog/2016/12/kubernetes-1-5-supporting-production-workloads/) 开始，对 OpenAPI spec 的支持已经完成——spec 直接从 Kubernetes 源码自动生成，这会让 spec（以及文档）与未来操作/模型的变化完全保持同步。

新的 spec 让我们能提供更好的 API 文档，我们甚至还推出了一个受支持的 [python 客户端](https://github.com/kubernetes-incubator/client-python)。

spec 是模块化的，按 GroupVersion 划分：这是面向未来的做法，因为我们打算允许不同的 GroupVersion 由不同的 API server 提供。

下图示意这份 spec 的来源与去向——它是构建产物，而不是手工维护的文档：

{{< figure src="/images/posts/kubernetes/132-kubernetes-supports-openapi/01-spec-pipeline.svg" caption="1.5 起 swagger.json 由 API 类型定义加 tag 自动生成，再作为输入喂给 codegen，产出客户端与文档；spec 不再是需要单独维护的一份文件。" >}}

spec 的结构在 [OpenAPI spec 定义](https://github.com/OAI/OpenAPI-Specification/blob/master/versions/2.0.md)中有详细说明。我们用[操作的 tags](https://github.com/OAI/OpenAPI-Specification/blob/master/versions/2.0.md#tag-object) 来分隔各个 GroupVersion，并尽可能填满了关于 paths/operations 与模型的信息。对某个具体操作，所有参数、调用方法和响应都有文档。

例如，读取一个 Pod 信息的 OpenAPI spec 是这样的：

```
{

...  
  "paths": {

"/api/v1/namespaces/{namespace}/pods/{name}": {  
    "get": {  
     "description": "read the specified Pod",  
     "consumes": [  
      "*/*"  
     ],  
     "produces": [  
      "application/json",  
      "application/yaml",  
      "application/vnd.kubernetes.protobuf"  
     ],  
     "schemes": [  
      "https"  
     ],  
     "tags": [  
      "core_v1"  
     ],  
     "operationId": "readCoreV1NamespacedPod",  
     "parameters": [  
      {  
       "uniqueItems": true,  
       "type": "boolean",  
       "description": "Should the export be exact.  Exact export maintains cluster-specific fields like 'Namespace'.",  
       "name": "exact",  
       "in": "query"  
      },  
      {  
       "uniqueItems": true,  
       "type": "boolean",  
       "description": "Should this value be exported.  Export strips fields that a user can not specify.",  
       "name": "export",  
       "in": "query"  
      }  
     ],  
     "responses": {  
      "200": {  
       "description": "OK",  
       "schema": {  
        "$ref": "#/definitions/v1.Pod"  
       }  
      },  
      "401": {  
       "description": "Unauthorized"  
      }  
     }  
    },

…

}

…
```

使用这些信息加上 `kube-apiserver` 的 URL，就应该能带着 `name`、`exact`、`export` 等参数向给定 url（`/api/v1/namespaces/{namespace}/pods/{name}`）发起调用，取得 Pod 的信息。客户端库生成器也会用这些信息生成一个用于读取 Pod 信息的 API 函数调用。例如 [python 客户端](https://github.com/kubernetes-incubator/client-python)让这个调用写起来很轻松：

```
from kubernetes import client

ret = client.CoreV1Api().read_namespaced_pod(name="pods_name", namespace="default")
```

生成的 `read_namespaced_pod` 的一个简化版本可以在[这里](https://gist.github.com/mbohlool/d5ec1dace27ef90cf742555c05480146)看到。

swagger-codegen 文档生成器也能用同样的信息生成文档：

```
GET /api/v1/namespaces/{namespace}/pods/{name}

(readCoreV1NamespacedPod)

read the specified Pod

Path parameters

name (required)

Path Parameter — name of the Pod

namespace (required)

Path Parameter — object name and auth scope, such as for teams and projects

Consumes

This API call consumes the following media types via the Content-Type request header:

-
*/*

Query parameters

pretty (optional)

Query Parameter — If 'true', then the output is pretty printed.

exact (optional)

Query Parameter — Should the export be exact. Exact export maintains cluster-specific fields like 'Namespace'.

export (optional)

Query Parameter — Should this value be exported. Export strips fields that a user can not specify.

Return type

v1.Pod

Produces

This API call produces the following media types according to the Accept request header; the media type will be conveyed by the Content-Type response header.

-
application/json

-
application/yaml

-
application/vnd.kubernetes.protobuf

Responses

200

OK v1.Pod

401

Unauthorized
```

有两种方式访问 OpenAPI spec：

- 从 `kube-apiserver` 的 `/swagger.json`。这个文件包含该 `kube-apiserver` 上所有启用的 GroupVersion 的路由与模型，是最能反映这个特定 `kube-apiserver` 现状的文件。
- 从 Kubernetes GitHub 仓库，其中启用了所有核心 GroupVersion。可以在 [master](https://github.com/kubernetes/kubernetes/blob/master/api/openapi-spec/swagger.json) 上访问，也可以看某个具体发布版本（例如 [1.5 release](https://github.com/kubernetes/kubernetes/blob/release-1.5/api/openapi-spec/swagger.json)）。

有大量[工具](http://swagger.io/tools/)可以配合这份 spec 工作。例如你可以用 [swagger editor](http://swagger.io/swagger-editor/) 打开 spec 文件并渲染文档、生成客户端；或者直接用 [swagger codegen](http://swagger.io/swagger-codegen/) 生成文档和客户端。它生成的客户端大多开箱即用——但你需要自己补上授权支持以及一些 Kubernetes 专有的工具函数。可以拿 [python client](https://github.com/kubernetes-incubator/client-python) 作为模板来创建你自己的客户端。

如果你想参与 OpenAPI 支持、客户端库的开发，或者报告 bug，可以在 [SIG-API-Machinery](https://github.com/kubernetes/community/tree/master/sig-api-machinery) 联系开发者。

> 💡 **译注**：为什么「spec 从源码生成」值得单独写一篇博客？因为手写或人工对齐的 API 文档一定会腐化：字段加了、默认值变了，spec 却停在上一版，生成出来的客户端就会在运行时才暴露类型不匹配。把生成动作挂在构建流程上，等于用编译器强制 spec 与 Go 类型定义同源；这也是后来 Kubernetes 能同时维护 client-go、python、Java 等多个官方客户端的结构性前提。注意 tag 字段在这里承担了「分组」职责——它不是给人看的标签，而是把一份大 spec 切成多个 GroupVersion 的机制。

**开始使用**

- [下载](http://get.k8s.io/) Kubernetes
- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- 在 Twitter 关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态

---

## 总结

- 核心变化不是「支持了一个新标准」，而是「spec 变成构建产物」：源码是唯一事实来源，spec 与文档自动跟随。
- GroupVersion 分模块不是风格选择，而是为「多个 API server 各管一组 GroupVersion」铺路——这直接对应后来的 aggregation layer。
- 判断 spec 是否可用，关键看它是否**合法且完整**；旧 swagger 1.2 的问题就在这两点上，而不仅仅是版本旧。
- 自动生成的客户端能覆盖签名与序列化，但授权、重试、watch 等 Kubernetes 特有语义仍需额外封装，官方 python client 就是这层封装。
- 取 spec 时要注意来源差异：`/swagger.json` 反映该 apiserver 实际启用的 GroupVersion，仓库里的文件则是「核心 GroupVersion 全开」的静态快照。
- 一句话：spec 的可信度决定了整个客户端生态的上限。
