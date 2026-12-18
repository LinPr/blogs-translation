# Kubernetes v1.26：Kubelet 凭据提供者正式 GA

> 原文标题：Kubernetes v1.26: GA Support for Kubelet Credential Providers
> 原文链接：https://kubernetes.io/blog/2022/12/22/kubelet-credential-providers/
> 发布日期：2022-12-22
> 原文作者：Andrew Sy Kim (Google), Dixita Narang (Google)

---

## 核心要点

- Kubelet 凭据提供者（kubelet credential provider）插件框架随 Kubernetes v1.26 正式 GA，从一个只能改 kubelet 源码的硬编码能力，变成任何厂商都能发布的扩展点。
- v1.20 之前，动态拉取镜像凭据的能力被编译进 kubelet，且只覆盖 ECR、ACR、GCR 三家；v1.20 引入 alpha 插件机制，v1.26 转 GA。
- 通信方式极简：kubelet 通过 stdin 把 `CredentialProviderRequest` 交给插件二进制，插件从 stdout 返回 `CredentialProviderResponse`，全程 JSON 序列化的 api-versioned 类型。
- 缓存由插件主导：`cacheDuration` 决定凭据能缓存多久，`cacheKeyType`（`Image` / `Registry` / `Global`）决定缓存能被多大范围的后续拉取复用。
- 接入只需要两个 kubelet 参数：`--image-credential-provider-config` 指定配置文件，`--image-credential-provider-bin-dir` 指定插件二进制目录，且 provider 名必须与二进制文件名一致。

## 导读

把镜像凭据交给 kubelet 动态去取，这件事 Kubernetes 早就做了，但 v1.20 之前它被硬编码在 kubelet 里、只认识 ECR、ACR、GCR 三家——想接入自建仓库或别家托管服务，唯一的路是改 kubelet 源码。凭据提供者插件把这个能力外置成 exec 插件：一个读 stdin、写 stdout 的二进制，Kubernetes 不需要为任何新仓库改一行代码。这篇文章讲清三件事：插件的调用协议长什么样、`cacheKeyType` 的三个取值各自意味着缓存能复用多大范围、以及节点上怎么把它配起来。读完你能判断要不要给自己的镜像仓库写一个插件，以及缓存策略配错会带来什么后果。

---

Kubernetes v1.26 引入了对 [*kubelet 凭据提供者插件*](https://kubernetes.io/docs/tasks/kubelet-credential-provider/kubelet-credential-provider/) 的正式可用（GA）支持，提供了一个可扩展的插件框架，用于为任意容器镜像仓库动态获取凭据。

## 背景

Kubernetes 支持为容器镜像仓库服务动态获取凭据。在 Kubernetes v1.20 之前，这项能力被编译进 kubelet，并且只对 Amazon Elastic Container Registry、Azure Container Registry 和 Google Cloud Container Registry 可用。

Kubernetes v1.20 引入了对 kubelet 凭据提供者插件的 alpha 支持，它提供了一种机制，让 kubelet 能够为任意容器镜像仓库动态认证并拉取镜像——无论这些仓库是公共仓库、托管服务，还是自建仓库。在 Kubernetes v1.26 中，这项特性正式 GA。

## 为什么重要？

在 Kubernetes v1.20 之前，如果你想为 ACR（Azure Container Registry）、ECR（Elastic Container Registry）或 GCR（Google Container Registry）之外的镜像仓库动态获取凭据，就必须修改 kubelet 代码。新的插件机制可以用在任何集群上，让你无需对 Kubernetes 本身做任何改动就能认证新的镜像仓库。任何云厂商或供应商都可以发布插件，让人们用它们认证自己的镜像仓库。

## 它是如何工作的？

kubelet 与 exec 插件二进制之间通过 stdio（stdin、stdout 和 stderr）通信，收发的是 JSON 序列化的、带 api 版本的类型。如果启用了 exec 插件，并且 kubelet 需要为某个匹配到插件的镜像获取认证信息，kubelet 就会执行该插件二进制，并通过 stdin 传入 `CredentialProviderRequest` API。随后 exec 插件与容器镜像仓库通信，动态获取凭据，再把凭据以 `CredentialProviderResponse` API 的编码响应形式，通过 stdout 返回给 kubelet。

![凭据提供者插件的调用链路：kubelet 按 matchImages 选中插件二进制，经 stdin 传入 CredentialProviderRequest，插件自行访问镜像仓库换取凭据，再把 CredentialProviderResponse 从 stdout 交回；返回的 cacheDuration 与 cacheKeyType 决定后续拉取能否复用这份凭据。](/images/posts/kubernetes/480-kubelet-credential-providers/01-plugin-flow.svg)

从 kubelet 收到凭据后，插件还可以指明这些凭据能缓存多久，以避免 kubelet 为后续对同一仓库的镜像拉取请求重复执行插件。在插件未指定缓存时长的情况下，可以由 kubelet 指定一个默认缓存时长（详见下文）。

```
{
  "apiVersion": "kubelet.k8s.io/v1",
  "kind": "CredentialProviderResponse",
  "auth": {
    "cacheDuration": "6h",
    "private-registry.io/my-app": {
      "username": "exampleuser",
      "password": "token12345"
    }
  }
}
```

此外，插件还可以指定缓存凭据的生效范围。这是通过 `CredentialProviderResponse` 中的 `cacheKeyType` 字段指定的。当取值为 `Image` 时，kubelet 只会在后续镜像拉取与首次请求的镜像完全一致时使用缓存凭据。当取值为 `Registry` 时，kubelet 会把缓存凭据用于发往同一仓库主机但使用不同路径的任何后续镜像拉取（例如 `gcr.io/foo/bar` 和 `gcr.io/bar/foo` 指的是同一仓库下的不同镜像）。最后，当取值为 `Global` 时，kubelet 会把返回的凭据用于所有匹配到该插件的镜像，包括可能映射到不同仓库主机的镜像（例如 gcr.io 与 registry.k8s.io，后者此前是 k8s.gcr.io）。`cacheKeyType` 字段是插件实现所必需的。

```
{
  "apiVersion": "kubelet.k8s.io/v1",
  "kind": "CredentialProviderResponse",
  "auth": {
    "cacheKeyType": "Registry",
    "private-registry.io/my-app": {
      "username": "exampleuser",
      "password": "token12345"
    }
  }
}
```

> 💡 **译注**：`cacheKeyType` 三个取值不是细枝末节，而是一个安全与效率的权衡旋钮。取 `Image` 最保守：凭据只对完全相同的镜像字符串复用，镜像名一变就得重新执行插件，代价是拉取频繁时插件被反复 exec。取 `Global` 最宽松：一份凭据覆盖所有匹配该插件的镜像，包括 `gcr.io` 与 `registry.k8s.io` 这种不同主机——如果插件返回的是某个仓库专属的令牌，跨主机复用就可能认证失败或者把凭据泄露到不该去的地方。折中的 `Registry` 是绝大多数云厂商插件的选择：同一 host 不同 path 共用缓存，正好对应「一个仓库一份凭据」的现实模型。这一点也解释了为什么该字段被定为必填——把选择权交给插件实现者，而不是让 kubelet 猜。

## 使用 kubelet 凭据提供者

要配置凭据提供者，你需要把 exec 插件安装到每个节点上 kubelet 可访问的本地目录中，然后为 kubelet 设置两个命令行参数：

- `--image-credential-provider-config`：凭据提供者插件配置文件的路径。
- `--image-credential-provider-bin-dir`：凭据提供者插件二进制所在目录的路径。

`--image-credential-provider-config` 传入的配置文件由 kubelet 读取，用来决定某个 Pod 使用的容器镜像应当调用哪些 exec 插件。注意，每个 *provider* 的名字必须与 `--image-credential-provider-bin-dir` 所指定本地目录中的二进制文件名一致，否则 kubelet 无法定位要调用的插件路径。

```
kind: CredentialProviderConfig
apiVersion: kubelet.config.k8s.io/v1
providers:
- name: auth-provider-gcp
  apiVersion: credentialprovider.kubelet.k8s.io/v1
  matchImages:
  - "container.cloud.google.com"
  - "gcr.io"
  - "*.gcr.io"
  - "*.pkg.dev"
  args:
  - get-credentials
  - --v=3
  defaultCacheDuration: 1m
```

更多配置细节，见 [Kubelet Credential Providers](https://kubernetes.io/docs/tasks/kubelet-credential-provider/kubelet-credential-provider/)。

## 参与其中

如果你想为 Kubelet Credential Provider 报告 bug 或提出特性需求，欢迎加入 SIG Node。可以通过以下方式联系我们：

- Slack：[#sig-node](https://kubernetes.slack.com/messages/sig-node)
- [邮件列表](https://groups.google.com/forum/#!forum/kubernetes-sig-node)
- [Open Community Issues/PRs](https://github.com/kubernetes/community/labels/sig%2Fnode)
- [双周例会](https://github.com/kubernetes/community/tree/master/sig-node#meetings)

---

## 总结

- 插件化解决的是覆盖面问题：凭据逻辑不再编译进 kubelet，任何仓库（公共、托管、自建）都能靠一个遵循 stdio 协议的二进制接入。
- 协议只有两种 API 类型：请求是 `CredentialProviderRequest`，响应是 `CredentialProviderResponse`，都由 JSON 序列化并带 apiVersion。
- 缓存行为完全由插件在响应里声明：`cacheDuration` 控制时长，`cacheKeyType` 控制复用范围，二者共同决定插件被调用的频率。
- 部署有两个前提容易踩空：插件二进制必须放在 `--image-credential-provider-bin-dir` 目录下，且配置里的 `name` 必须与二进制文件名精确一致，否则 kubelet 找不到插件。
- 匹配靠 `matchImages` 通配，写得越宽（如 `*.gcr.io`）覆盖越广，但也越需要确认缓存范围与凭据实际的适用主机一致。
