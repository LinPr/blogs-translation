# 用 Rust 扩展 AI 网关：kgateway 中的自定义转换

> 原文标题：Extending AI gateways with Rust: Custom transformations in kgateway
> 原文链接：https://www.cncf.io/blog/2026/05/15/extending-ai-gateways-with-rust-custom-transformations-in-kgateway/
> 发布日期：2026-05-15
> 原文作者：Michael Uzukwu（kgateway Contributor）

---

## 核心要点

- kgateway 自带支持 Jinja 模板的 rustformation filter；本实验把默认模块换成一个自己编译的 Rust dynamic module，用于内置模板表达不了的转换逻辑。
- 全流程 30–45 分钟、零成本：kind 起本地集群，Rust 代码编译成 `librust_module.so`，再打包进基于 `envoyproxy/envoy:v1.36.4` 的多阶段镜像。
- 版本是最容易踩的坑：实验基于 kgateway **v2.3.0-rc.1**（v2.3 对 Rust dynamic module 系统有破坏性变更），构建要求 Rust **1.88**，且 SDK 版本必须与 Envoy 精确匹配。
- 验证方式非常直接：TrafficPolicy 给响应加上 `X-Custom-Transformed: true` 和动态的 `X-Smart-Header`，`curl -v` 里看到这两个头，就证明自定义模块真的在 Envoy 里执行。
- 生产化只差三步：把 Backend 从 httpbun 换成真实 LLM provider、用 Secret 挂 API key、再补认证、限流与可观测性。

## 导读

网关出厂自带的认证、限流、路由、prompt guard 能覆盖大多数场景，但总有些业务逻辑（按数据库查询结果加 header、改写一个现有 filter 都不支持的请求体）只能靠写扩展解决。这篇文章是一份可复现的实验手册：从零写一个 Envoy dynamic module，编译成共享库，打进 Envoy 镜像，用 GatewayParameters 让 kgateway 加载它，最后用 TrafficPolicy 和 `curl -v` 验证它确实改变了响应。读完你可以照着做完整个链路，也能理解 kgateway v2.3 之后 Rust 模块的加载路径。全程本地运行，不需要云资源、不需要 API key。

---

每个网关出厂都带一组内置策略：认证、限流、请求路由、prompt guard。这些覆盖了大多数用例。但覆盖不到的呢？

如果你需要根据一次数据库查询结果添加一个自定义 header 呢？如果你需要以现有任何 filter 都不支持的方式改写请求体呢？如果你的业务有独特的逻辑，没有任何现成网关能预见到呢？

那就自己写一个扩展。

**kgateway** 已经内置了一个支持 Jinja 模板的 rustformation filter。本实验沿着这个模式再进一步：用自定义模块替换默认模块——当内置模板不足以表达你的具体场景时，这条路就有用。

本文完整走一遍如何用 kgateway、Envoy 和 Rust 做到这一点。在这份教程里，你会学到：

- 用 Rust 构建一个自定义的 Envoy dynamic module
- 把它打包成可用于生产的 Docker 镜像
- 用 kgateway 把它部署到 Kubernetes
- 用一个模拟的 LLM 端点测试整个链路
- 添加一个可见的自定义 header，证明模块在工作

你需要什么：对 Kubernetes、Docker 和命令行工具的基本熟悉。不要求 Rust 经验——关键部分我会边做边解释。

完成时间：约 30–45 分钟。

成本：零。所有东西都在本地跑。

**关于 kgateway v2.3 的说明**：本实验基于 kgateway v2.3.0-rc.1 构建和测试。kgateway v2.3 对 Rust dynamic module 系统引入了破坏性变更。如果你用的是更早的版本，请参考 kgateway 仓库里的迁移指南。自定义 header 逻辑（`X-Custom-Transformed: true`）依然有效，并且已经迁移到新结构。

### 架构总览

在进入代码之前，先理解我们要建什么。

本实验让请求穿过四层：

1. 一个 curl 客户端发出 POST 请求
2. `kgateway-proxy`（Envoy）接收请求
3. 一个自定义 Rust 模块转换该请求
4. `httpbun`（一个模拟 LLM）返回假响应

下图示意请求的完整走向：

{{< figure src="/images/posts/cncf/1484-extending-ai-gateways-with-rust-custom-transformations-in-kgateway/01-request-flow.svg" caption="AI 网关的请求链路：curl 打到 kgateway-proxy（Envoy），filter 链上的 Rust dynamic module 执行自定义转换，请求经 URLRewrite 转发到 httpbun 的模拟 LLM，响应再带着自定义 header 回到客户端。" >}}

所有东西都用 kind（Kubernetes in Docker）跑在你的笔记本上。没有云成本，没有 API key。Rust 模块里的转换逻辑可以换成你真正需要的任何东西——本实验只是演示这套机制。

### 技术栈

每个工具各司其职：

| 工具 | 作用 |
| --- | --- |
| kind | 在你的笔记本上创建本地 Kubernetes 集群 |
| kgateway | 控制平面，管理 Envoy 并处理 Gateway API 资源 |
| Envoy | 位于客户端与后端之间的代理，处理每一个请求 |
| Rust | 你的自定义转换代码，编译成 Envoy 在运行时加载的共享库 |
| httpbun | 返回假响应的模拟 LLM（不需要 API key） |

一切都是开源的，一切都在本地运行。跟着做不需要花一分钱。

### 开始之前

确认这些工具已经装好：

- Docker（最新版）– 运行容器，包括你的 Kubernetes 集群和 Envoy 代理
- kind（v0.20+）– 创建本地 Kubernetes 集群
- kubectl（v1.27+）– 与 Kubernetes 集群通信
- Helm（v3.10+）– 安装 kgateway 软件包
- Rust（1.85+）– 构建 Rust 模块（可选；你也可以在 Docker 里构建）

**重要**：Rust 模块要求 Rust 1.88 或更高版本。如果你在老版本上遇到构建错误，把 Dockerfile 改成 `rust:1.88`。

创建集群：

```bash
kind create cluster --name ai-gateway-lab
```

这条命令会启动一个本地 Kubernetes 集群。所有网关组件都跑在里面，与你的主系统隔离。

### 第 1 部分：安装 kgateway

1. **安装 Gateway API CRD**

```bash
kubectl apply -f https://github.com/kubernetes-sigs/gateway-api/releases/download/v1.4.0/standard-install.yaml
```

2. **安装 kgateway 控制平面**

```bash
helm upgrade -i kgateway-crds oci://cr.kgateway.dev/kgateway-dev/charts/kgateway-crds \
  --create-namespace --namespace kgateway-system \
  --version v2.3.0-rc.1

helm upgrade -i kgateway oci://cr.kgateway.dev/kgateway-dev/charts/kgateway \
  --namespace kgateway-system \
  --version v2.3.0-rc.1
```

**这一步做了什么**：把控制平面 kgateway 装进集群。它运行在 `kgateway-system` 命名空间里，负责管理 Envoy 实例。

### 第 2 部分：部署 httpbun（模拟 LLM）

```bash
kubectl apply -f - <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: httpbun
  namespace: default
spec:
  replicas: 1
  selector:
    matchLabels:
      app: httpbun
  template:
    metadata:
      labels:
        app: httpbun
    spec:
      containers:
      - name: httpbun
        image: sharat87/httpbun
        env:
        - name: HTTPBUN_BIND
          value: "0.0.0.0:3090"
        ports:
        - containerPort: 3090
---
apiVersion: v1
kind: Service
metadata:
  name: httpbun
  namespace: default
spec:
  selector:
    app: httpbun
  ports:
    - protocol: TCP
      port: 3090
      targetPort: 3090
EOF
```

**这一步做了什么**：部署 httpbun——一个兼容 OpenAI 接口的假 LLM。它监听 3090 端口并返回 mock 响应，不需要 API key。

### 第 3 部分：配置 kgateway 资源

1. **创建 backend**

```bash
kubectl apply -f - <<EOF
apiVersion: gateway.kgateway.dev/v1alpha1
kind: Backend
metadata:
  name: httpbun-backend
  namespace: kgateway-system
spec:
  type: Static
  static:
    hosts:
      - host: httpbun.default.svc.cluster.local
        port: 3090
EOF
```

2. **创建 gateway**

```bash
kubectl apply -f - <<EOF
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: ai-gateway
  namespace: kgateway-system
spec:
  gatewayClassName: kgateway
  listeners:
    - name: http
      protocol: HTTP
      port: 8080
      allowedRoutes:
        namespaces:
          from: All
EOF
```

3. **创建带 URL Rewrite 的 HTTPRoute**

```bash
kubectl apply -f - <<EOF
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: httpbun-route
  namespace: kgateway-system
spec:
  parentRefs:
    - name: ai-gateway
      namespace: kgateway-system
  rules:
    - matches:
        - path:
            type: PathPrefix
            value: /v1/chat/completions
      filters:
        - type: URLRewrite
          urlRewrite:
            path:
              type: ReplaceFullPath
              replaceFullPath: /llm/chat/completions
      backendRefs:
        - name: httpbun-backend
          namespace: kgateway-system
          group: gateway.kgateway.dev
          kind: Backend
EOF
```

**为什么要 URLRewrite？** httpbun 期望的路径是 `/llm/chat/completions`，而 OpenAI API 标准用的是 `/v1/chat/completions`。URLRewrite filter 透明地改写路径，客户端因此可以用标准端点。
**为什么要 ExtensionRef？** 它把 HTTPRoute 关联到一个 TrafficPolicy，由后者应用自定义 header 转换。

> 💡 **译注**：这里其实埋着一个值得注意的设计取向——AI 网关的价值不在于「转发得更快」，而在于把 OpenAI 兼容的对外契约与后端五花八门的真实路径/协议解耦。客户端始终按 `/v1/chat/completions` 说话，路径改写、鉴权、限流、header 注入全部在网关侧完成；等到后端从 httpbun 换成 OpenAI、Anthropic 或 Gemini 时，客户端一行代码都不用改。

### 第 4 部分：Rust 模块

Rust 代码拆成两个 crate：

- `rustformations` – 主要的 Envoy filter，包含你的转换逻辑
- `transformations` – 辅助库，提供 Jinja 模板能力和共享的转换 trait

**项目结构**

```
rust/
├── rustformations/
│   ├── Cargo.toml
│   └── src/
│       ├── lib.rs                    # 把 filter 注册给 Envoy
│       └── http_simple_mutations.rs  # 实际的转换逻辑
└── transformations/
    ├── Cargo.toml
    └── src/
        ├── lib.rs                    # 定义转换 trait
        └── jinja.rs                  # 动态转换用的 Jinja 模板
```

**转换逻辑**

下面这处关键改动用来证明模块确实在工作：

```rust
// 在你的自定义 Rust filter 中（注册名为 "my-smart-header"）
// 文件：internal/envoyinit/rustformations/src/http_simple_mutations.rs
fn on_response_headers(
    &mut self,
    envoy_filter: &mut EHF,
    end_of_stream: bool,
) -> abi::envoy_dynamic_module_type_on_http_filter_response_headers_status {
    // ... 现有代码 ...
    envoy_log_trace!("on_response_headers");
    // 加这一行：用一个自定义 header 证明 Rust 模块在工作
    self.set_response_header("X-Custom-Transformed", b"true");
    // ... 函数其余部分
}
```

这一行会给每个响应加上 `X-Custom-Transformed: true`，提供可见的证据，说明你的自定义模块已被加载并在执行。

**构建模块**

```bash
cd rust/rustformations
cargo build --release
```

模块会编译成 `librust_module.so`，Envoy 在运行时加载它。

### 第 5 部分：Docker 镜像

我们需要把 Envoy 和 Rust 模块打包进同一个 Docker 镜像。下面这个 Dockerfile 用多阶段构建来压小最终镜像。

```dockerfile
# 阶段 1：构建 Rust 模块
FROM rust:1.88 AS builder
WORKDIR /build

RUN apt-get update && apt-get install -y clang

COPY rust/ ./rust/
WORKDIR /build/rust/rustformations
RUN cargo build --release

# 阶段 2：最终的 Envoy 镜像
FROM envoyproxy/envoy:v1.36.4

COPY --from=builder /build/rust/rustformations/target/release/librust_module.so /usr/local/lib/
ENV ENVOY_DYNAMIC_MODULES_SEARCH_PATH=/usr/local/lib
COPY envoy.yaml /etc/envoy/envoy.yaml

CMD ["envoy", "-c", "/etc/envoy/envoy.yaml"]
```

**构建镜像**

```bash
docker build -t envoy-wrapper:latest -f Dockerfile .
```

**把镜像加载进 kind**

```bash
kind load docker-image envoy-wrapper:latest --name ai-gateway-lab
```

下图把从源码到 Envoy 加载模块的这条构建/交付链路串起来：

{{< figure src="/images/posts/cncf/1484-extending-ai-gateways-with-rust-custom-transformations-in-kgateway/02-build-pipeline.svg" caption="构建与投放链路：cargo 产出 librust_module.so，多阶段 Dockerfile 把它放进 envoyproxy/envoy:v1.36.4，kind load 把镜像塞进本地集群，GatewayParameters 再让 kgateway 用这个镜像起 proxy。" >}}

### 第 6 部分：部署自定义 Envoy 镜像

要在不让 kgateway 控制器把改动回滚的前提下部署自定义镜像，用 GatewayParameters：

```yaml
apiVersion: gateway.kgateway.dev/v1alpha1
kind: GatewayParameters
metadata:
  name: custom-envoy
  namespace: kgateway-system
spec:
  kube:
    envoyContainer:
      image:
        registry: ""          # 留空 = 使用本地镜像
        repository: envoy-wrapper
        tag: latest
        pullPolicy: IfNotPresent
```

**应用并关联到你的 Gateway：**

```bash
kubectl apply -f gatewayparams.yaml
kubectl patch gateway ai-gateway -n kgateway-system --type='json' -p='[{"op": "add", "path": "/spec/infrastructure", "value": {"parametersRef": {"name": "custom-envoy", "group": "gateway.kgateway.dev", "kind": "GatewayParameters"}}}]'
```

### 第 7 部分：为自定义 Header 创建 TrafficPolicy

创建一个把自定义 header 添加到响应上的 TrafficPolicy：

```bash
kubectl apply -f - <<EOF
apiVersion: gateway.kgateway.dev/v1alpha1
kind: TrafficPolicy
metadata:
  name: my-smart-header-filter
  namespace: kgateway-system
spec:
  targetRefs:
    - group: gateway.networking.k8s.io
      kind: HTTPRoute
      name: httpbun-route
  transformation:
    response:
      set:
        - name: X-Custom-Transformed
          value: "true"
        - name: X-Smart-Header
          value: "method=%REQ(:METHOD)%&path=%REQ(:PATH)%"
EOF
```

这个 TrafficPolicy 会：

- 添加 `X-Custom-Transformed: true`（静态证明）
- 添加 `X-Smart-Header`，携带动态的请求方法与路径

### 第 8 部分：测试完整链路

1. **端口转发网关**

```bash
kubectl port-forward -n kgateway-system svc/ai-gateway 8082:8080
```

**这一步做了什么**：把笔记本上的 8082 端口转发到 Kubernetes 里运行的网关 pod。这样你就能在本地像集群外部一样测试。

2. **发送一个带详细输出的测试请求**

```bash
curl.exe -v -X POST http://localhost:8082/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model":"gpt-4","messages":[{"role":"user","content":"Hello"}]}'
```

3. **预期响应**

```http
< HTTP/1.1 200 OK
< content-type: application/json
< x-custom-transformed: true
< x-smart-header: method=POST&path=/v1/chat/completions
< server: envoy
<
{
  "choices": [
    {
      "finish_reason": "stop",
      "index": 0,
      "message": {
        "content": "This is a mock chat response from httpbun. I received your messages and I'm responding with this placeholder text.",
        "role": "assistant"
      }
    }
  ],
  "created": 1777815746,
  "id": "chatcmpl-b4c10e5dd83335c4b59656d3",
  "model": "gpt-4",
  "object": "chat.completion",
  "usage": {
    "completion_tokens": 29,
    "prompt_tokens": 3,
    "total_tokens": 32
  }
}
```

找 `X-Custom-Transformed: true`——它证明你的 Rust 模块在工作！

`X-Smart-Header` 则展示了从请求中动态提取数据的能力。

### 常见问题排查

| 问题 | 解决方案 |
| --- | --- |
| 自定义镜像出现 ImagePullBackOff | 用 `kind load docker-image` 加载镜像，并在 GatewayParameters 里设置 `pullPolicy: IfNotPresent` 和 `registry: ""` |
| Rust 版本不匹配 | 把 Dockerfile 里的 `rust:1.85` 换成 `rust:1.88` |
| 网关控制器回滚镜像改动 | 用 GatewayParameters，而不是直接改 Deployment |
| 404 page not found | 添加 URLRewrite filter，把 `/v1/chat/completions` → `/llm/chat/completions` |
| BackendRef 端口报错 | 当 `kind: Backend` 时，把 `backendRefs` 里的 `port` 去掉 |
| kgateway.exe 导致 git push 巨大 | 加进 `.gitignore` 并用 `git rm --cached` |

### 下一步：生产环境与真实 LLM

本实验用 httpbun 做模拟。要接真实 LLM：

1. 从 OpenAI、Anthropic 或 Gemini 拿到 API key
2. 用你的 key 创建 Kubernetes Secret
3. 把 Backend 改成真实主机与认证配置

```yaml
apiVersion: gateway.kgateway.dev/v1alpha1
kind: Backend
metadata:
  name: openai
  namespace: kgateway-system
spec:
  type: AI
  ai:
    llm:
      provider:
        openai:
          model: gpt-4
      hostOverride:
        host: api.openai.com
        port: 443
  policies:
    auth:
      secretRef:
        name: openai-secret
```

上生产还要加上：

- 认证（API key、JWT 或 mTLS）
- 限流，用来控制成本
- 可观测性（metrics、logs、tracing）
- 部署到真实的 Kubernetes 集群（EKS、GKE 或 AKS）

agentgateway 通过它的策略 CRD 支持以上全部能力。

### 完整代码

所有代码都在 GitHub 上：[Lab link](https://github.com/Mike-4-prog/kgateway-ai-gateway-lab)

仓库包含：

- 全部 Kubernetes manifest
- 完整的 Rust 源码
- 多阶段 Dockerfile
- 快速开始的 README

克隆下来，整个实验大约 10 分钟就能跑完。

### 最后的思考

做这个实验让我学到三件事：

1. **用 Rust 扩展 kgateway 很有威力** – Rust 模块可以做 Envoy API 允许的任何事。但 SDK 必须与 Envoy 精确匹配，Rust 版本必须能支撑你的依赖。一个版本不匹配，整条链路就崩。
2. **`filter_config` 的格式并不直观**。protobuf 包装层是有文档的，但很容易漏看。我在这个错误上耗了好几个小时，才在文档里找到解法。
3. **从模拟 LLM 起步省时省钱**。httpbun 让我能专注在网关上，而不是 AI provider 上。所有东西都能本地测试，不用担心 API key 和费用。

如果你正在基于 kgateway 构建，而且需要一项还不存在的能力——现在你知道怎么自己造了。

*有问题？到 [GitHub](https://github.com/Mike-4-prog) 找我。*

特别感谢 Art Berger、Andy Fong 以及 [kgateway](https://kgateway.dev/) 社区的指导与鼓励。

---

## 总结

1. **扩展点是共享库，不是自定义资源**：kgateway 通过 GatewayParameters 替换 Envoy 镜像，Envoy 用 `ENVOY_DYNAMIC_MODULES_SEARCH_PATH` 加载 `.so`，所以「加一个转换逻辑」本质上是「换一个 proxy 镜像」，而不是在控制平面里加 CRD。
2. **版本对齐比代码本身更费时间**：kgateway v2.3 改了 Rust 模块 ABI，Envoy SDK、Rust 1.88、`filter_config` 的 protobuf 包装层三者任一错位都会导致启动失败或静默不生效。做实验前先把这三个版本钉死。
3. **可见性优先于功能**：先让模块加一个 `X-Custom-Transformed: true`，把「模块是否被加载、是否被执行」变成一眼可见的结果，再去写复杂的 Jinja 或 header 逻辑，能省掉大量盲调。
4. **本地闭环降低验证成本**：kind + httpbun 让整条链路（路由改写、filter 链、响应头）在笔记本上完成，不消耗真实 token、不需要云资源，适合反复试错。
5. **边界要清楚**：这个模式适合「请求/响应级别的确定性变换」；如果需求是内容审核、语义路由、按 token 计费这类需要理解 LLM 语义的能力，应该走 agentgateway 的策略层，而不是自己写 filter。
