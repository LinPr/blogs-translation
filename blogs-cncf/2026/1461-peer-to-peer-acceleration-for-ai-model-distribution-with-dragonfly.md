# 用 Dragonfly 为 AI 模型分发做 P2P 加速

> 原文标题：Peer-to-Peer acceleration for AI model distribution with Dragonfly
> 原文链接：https://www.cncf.io/blog/2026/04/06/peer-to-peer-acceleration-for-ai-model-distribution-with-dragonfly/
> 发布日期：2026-04-06
> 原文作者：Pavan Madduri

---

## 核心要点

- Dragonfly 新增 `hf://` 与 `modelscope://` 两种原生协议，dfget 可直接下载 Hugging Face 与 ModelScope 上的模型，不再需要把 hub URL 手工解析成裸 HTTPS 链接。
- 200 个 GPU 节点分发一个 130 GB 模型时，源站流量从 26 TB 降到约 130 GB，降幅 99.5%；50 节点分发 70B 模型则从 6.5 TB 降到约 130 GB。
- 关键在于「按 piece 的流式下载」：Seed Peer 不需要下完整个模型才共享，任何一片落盘即可立即对 peer 提供，分发与首次拉取并行进行。
- 递归下载会把 `hf://` / `modelscope://` 形式的 URL 送回下载管线而不是裸 HTTPS，从而保留认证上下文与 revision 语义；token 在 stat / get / exists 全链路透传。
- 实现上新增两个 Rust backend，注册进 BackendFactory 后与 HTTP、对象存储、HDFS 并列，因此 dfget 与 Dragonfly daemon 所到之处无需额外配置即可使用。

## 导读

大模型分发在规模化时会撞上一个很朴素的问题：同一个 130 GB 的文件，200 个节点各下一遍，源站就要扛 26 TB 流量，还要顶住限流和出网费用。Dragonfly 的做法是把每个下载节点变成 peer，源站只被拉一次。这篇来自 CNCF Kubestronaut 的文章讲的是它在 2026 年新增的 `hf://` 与 `modelscope://` 协议：为什么之前的裸 HTTPS 方案会丢掉认证和 revision 语义、两个 backend 在 Rust 客户端里怎么落地、以及递归下载为什么必须重新发出 scheme 原生 URL。读完你能判断自己的 GPU 集群、CI 流水线和气隙环境是否值得引入这一层。

---

### 问题：规模化之后，AI 模型分发是坏的

大规模 AI 模型分发在性能、效率和成本三个维度上都会出问题。

考虑一个典型场景：一个 ML 平台团队管理着 200 节点的 GPU Kubernetes 集群。某个 70B 参数模型发布了新版本——比如约 130 GB 的 DeepSeek-V3。每个节点都需要一份本地副本，于是要从单一模型 hub 传输 26 TB 数据，而且往往还要经过共享的源站基础设施、网络带宽和限流。

现代模型 hub 的规模让这些挑战更加突出：

- Hugging Face Hub 提供超过 100 万个模型，单个文件经常超过 10 GB（safetensors、GGUF 量化格式）。
- ModelScope Hub 托管超过 1 万个模型——包括 Qwen、Yi 以及 inclusionAI 的 Ling 系列等大模型——支撑着快速增长的全球用户群。

这些平台极大地改善了开放模型的获取，但把大体积产物分发到大量节点会引入系统级的约束：

- 支撑这些平台大文件存储的 Git LFS，是为版本管理与访问优化的，而不是为大规模扇出分发优化的。
- 在突发流量下，限流会同时影响未认证与已认证的请求。
- 同一份数据在不同环境间反复传输，网络成本随之上升。

现有做法——如 NFS 挂载、预构建容器镜像、对象存储镜像——能缓解这些问题，但会带来运维复杂度、模型过期的风险，或者额外的存储开销。

这就引出一个重要问题：基础设施怎样才能让模型分发高效地扩展，使得下载到第 200 个节点和第 1 个节点一样快，且不依赖具体是哪个模型 hub？

这正是 Dragonfly 新增的 **`hf://` 与 `modelscope://` 协议支持**所交付的能力。

### Dragonfly 是什么？

[Dragonfly](https://d7y.io/) 是一个 CNCF 毕业项目，提供基于 P2P 的文件分发系统。它最初为阿里巴巴规模的容器镜像分发而构建（每天处理数十亿次请求），把每个正在下载的节点都变成其 peer 的种子。

**核心架构：**

下图是端到端的链路：

{{< figure src="/images/posts/cncf/1461-peer-to-peer-acceleration-for-ai-model-distribution-with-dragonfly/01-p2p-flow.svg"
    caption="图 1：Dragonfly 中 P2P 模型分发的端到端流程——Seed Peer 从源 hub 拉取模型一次（步骤 1），Dragonfly Scheduler 计算 P2P 拓扑（步骤 3），GPU 节点通过微任务分发共享 piece（步骤 5），在 200 节点集群上把源站流量从 26 TB 降到约 130 GB。" >}}

其中的魔法在于：Dragonfly 把文件切成小片（piece）并在 P2P 网格中分发。源站（Hugging Face Hub 或 ModelScope Hub）只会被 Seed Peer 命中一次。至关重要的是，Seed Peer 不需要把整个模型下载完才能共享——只要任意一个 piece 下载完成，它就可以立刻被共享出去。这种**基于 piece 的流式下载**意味着分发与首次拉取并行开始，从而大幅缩短总传输时间。对于一个 130 GB 模型、200 个节点，源站流量从 26 TB 降到约 130 GB——**降低了 99.5%**。

在此之前，Dragonfly 支持 HTTP/HTTPS、S3、GCS、Azure Blob Storage、阿里云 OSS、华为 OBS、腾讯 COS 以及 HDFS 等后端。但 AI 模型产物的两个最大来源——**Hugging Face** 与 **ModelScope**——要求用户先把 hub URL 预解析成裸 HTTPS 链接，这就丢掉了认证上下文、revision 固定能力以及对仓库结构的感知。

**现在不用了。**

### 在 Dragonfly 中引入原生模型 hub 协议

随着两个新 backend 合入 Dragonfly 客户端，dfget（Dragonfly 的下载工具）现在原生理解 Hugging Face 与 ModelScope 的 URL。不需要代理，不需要改写 URL，不需要包装脚本。

### `hf://` 协议 —— Hugging Face hub

该 backend 通过 [PR #1665](https://github.com/dragonflyoss/client/pull/1665) 合入，为从全球最大的开源模型仓库下载提供了一等公民支持。

**URL 格式：**

```
hf://[<repository_type>/]<owner>/<repository>[/<path>]
```

**组成部分：**

| 组成部分 | 是否必需 | 说明 | 默认值 |
| --- | --- | --- | --- |
| repository_type | 否 | models、datasets 或 spaces | models |
| owner/repository | 是 | 仓库标识（例如 deepseek-ai/DeepSeek-R1） | — |
| path | 否 | 仓库内的文件路径 | 整个仓库 |

**用法示例：**

```
# Download a single model file with P2P acceleration
dfget hf://deepseek-ai/DeepSeek-R1/model.safetensors \
  -O /models/DeepSeek-R1/model.safetensors

# Download an entire repository recursively
dfget hf://deepseek-ai/DeepSeek-R1 \
  -O /models/DeepSeek-R1/ -r

# Download a specific dataset
dfget hf://datasets/huggingface/squad/train.json \
  -O /data/squad/train.json

# Access private repositories with authentication
dfget hf://owner/private-model/weights.bin \
  -O /models/private/weights.bin \
  --hf-token=hf_xxxxxxxxxxxxx

# Pin to a specific model version
dfget hf://deepseek-ai/DeepSeek-R1/model.safetensors --hf-revision v2.0 \
  -O /models/DeepSeek-R1/model.safetensors
```

### `modelscope://` 协议 —— ModelScope hub

该 backend 通过 [PR #1673](https://github.com/dragonflyoss/client/pull/1673) 合入，把同样的 P2P 加速体验带给 [ModelScope Hub](https://modelscope.cn/)——阿里巴巴的开放模型平台，托管着数千个模型，在中文来源的 LLM 与多模态模型上覆盖尤为突出。

**URL 格式：**

```
modelscope://[<repo_type>/]<owner>/<repo>[/<path>]
```

**组成部分：**

| 组成部分 | 是否必需 | 说明 | 默认值 |
| --- | --- | --- | --- |
| repo_type | 否 | models 或 datasets | models |
| owner/repo | 是 | 仓库标识（例如 deepseek-ai/DeepSeek-R1） | — |
| path | 否 | 仓库内的文件路径 | 整个仓库 |

**用法示例**

```
# Download a model repository with P2P acceleration
dfget modelscope://deepseek-ai/DeepSeek-R1 \
  -O /models/DeepSeek-R1/ -r

# Download a single file
dfget modelscope://deepseek-ai/DeepSeek-R1/config.json \
  -O /models/DeepSeek-R1/config.json

# Download with authentication for private repos
dfget modelscope://deepseek-ai/DeepSeek-R1/config.json \
  -O /tmp/config.json --ms-token=<token>

# Download a dataset
dfget modelscope://datasets/damo/squad-zh/train.json \
  -O /data/squad-zh/train.json

# Download from a specific revision
dfget modelscope://deepseek-ai/DeepSeek-R1/config.json --ms-revision v2.0 \
  -O /models/DeepSeek-R1/config.json
```

### 底层：技术深入

两个实现都位于 Dragonfly 的 Rust 客户端中，作为新的 backend 模块存在。下面从系统层面说明它们如何工作。

#### 1. 可插拔的 Backend 架构

Dragonfly 使用一套**可插拔的 backend 系统**。每个 URL scheme（http、s3、gs、hf、modelscope 等）映射到一个实现了 Backend trait 的 backend：

```
#[tonic::async_trait]
pub trait Backend {
    fn scheme(&self) -> String;
    async fn stat(&self, request: StatRequest) -> Result<StatResponse>;
    async fn get(&self, request: GetRequest) -> Result<GetResponse<Body>>;
    async fn put(&self, request: PutRequest) -> Result<PutResponse>;
    async fn exists(&self, request: ExistsRequest) -> Result<bool>;
}
```

hf 与 modelscope 两个 backend 都作为**内置 backend** 注册进 BackendFactory，与 HTTP、对象存储、HDFS 并列：

```
// Hugging Face backend
self.backends.insert(
    "hf".to_string(),
    Box::new(hugging_face::HuggingFace::new(self.config.clone())?),
);

// ModelScope backend
self.backends.insert(
    "modelscope".to_string(),
    Box::new(modelscope::ModelScope::new()?),
);
```

下图是这套分层：

{{< figure src="/images/posts/cncf/1461-peer-to-peer-acceleration-for-ai-model-distribution-with-dragonfly/02-backend-layers.svg"
    caption="可插拔 backend 的分层：每个 URL scheme 对应一个 Backend trait 实现，hf 与 modelscope 作为内置项注册进 BackendFactory，向下对接各平台不同的 API 形态。" >}}

这意味着两个 scheme 在 dfget 或 Dragonfly daemon 运行的任何地方都可用——无需额外配置。

#### 2. URL 解析：同一套语法，不同的平台约定

两个 backend 共享同一套 URL 语法——`scheme://[type/]owner/repo[/path]`——但各自尊重所在平台的约定：

| 方面 | Hugging Face (`hf://`) | ModelScope (`modelscope://`) |
| --- | --- | --- |
| 仓库类型 | models、datasets、**spaces** | models、datasets |
| 下载 API | `huggingface.co/<repo>/resolve/<rev>/<path>` | `modelscope.cn/models/<repo>/resolve/<rev>/<path>` |
| 文件列表 API | `huggingface.co/api/models/<repo>?revision=<rev>` | `modelscope.cn/api/v1/models/<repo>/repo/files?Revision=<rev>&Recursive=true` |
| API 响应格式 | 带 siblings 数组的扁平 JSON | 带 Code、Data、Message 信封的结构化 JSON |
| 大文件处理 | Git LFS，配合 HTTP 重定向 | 直接通过 API 下载 |

#### 3. 两种下载模式（两个 backend 均支持）

**单文件模式**（例如 `hf://owner/repo/file.bin` 或 `modelscope://owner/repo/file.bin`）：

1. 解析 URL → 提取文件路径
2. 构建平台特定的下载 URL
3. `stat()` 发起 HEAD 请求，获取内容长度并校验文件是否存在
4. `get()` 通过 Dragonfly 基于 piece 的 P2P 网络流式传输文件内容
5. 对 HF 而言：Git LFS 的跳转由 HTTP 客户端透明处理

**仓库模式**（例如 `hf://owner/repo -r` 或 `modelscope://owner/repo -r`）：

1. 解析 URL → 不存在文件路径
2. 调用平台特定的 API 列出仓库文件
3. 把仓库元数据反序列化为文件列表
4. 对每个文件构造 **scheme 原生 URL**（而不是裸 HTTPS），保留 backend 语义
5. Dragonfly 的递归下载引擎让每个文件都经由 P2P 网格处理

这是一个关键的设计决策：**递归下载把 `hf://` 或 `modelscope://` URL 重新送入下载管线**，而不是裸 HTTPS URL。这保住了认证上下文，也确保递归下载中的每个文件都走正确的 backend——维持 token 转发与 URL 语义。

> 💡 **译注**：这一条看起来只是实现细节，实际上决定了递归下载能不能用。如果递归下载把子文件展开成 `https://huggingface.co/...` 这种裸链接，那么在下载管线的下一个环节它就变成「一个普通的 HTTPS 资源」——`--hf-token` 无处安放，`--hf-revision` 也无从表达，私有仓库和 gated 模型会直接 401。让递归出来的 URL 仍然是 `hf://` 形式，等于把「这是哪个平台的资源、用哪个凭据、钉在哪个版本」这层语义一路带到了真正发起请求的 backend 手里。

#### 4. 平台特定的 API 集成

**Hugging Face** 使用基于 resolve 的下载模式：服务器可能直接返回文件，也可能对大模型文件重定向到 Git LFS 存储。reqwest HTTP 客户端会自动跟随这些重定向，使得 LFS 处理完全透明。

**ModelScope** 使用结构化的 REST API，文件列表有明确端点（`/repo/files`）。该 API 返回带 Code、Data、Message 字段的 JSON 信封。文件列表端点通过 `Recursive=true` 参数原生支持递归遍历，返回带 name、path、type、size 元数据的结构化 RepoFile 对象。

#### 5. 认证

两个 backend 都通过 CLI 参数与 bearer token 头支持基于 token 的认证：

```
# Hugging Face authentication
dfget hf://owner/private-model/weights.bin \
  --hf-token=hf_xxxxxxxxxxxxx

# ModelScope authentication
dfget modelscope://owner/private-model/config.json \
  --ms-token=<token>
```

Token 在所有操作（stat、get、exists）中透传，从而能访问两个平台上的私有仓库与受限模型。

### 真实场景：这在哪里有意义

#### 1. 多节点 GPU 集群的模型部署

在大型企业环境中——也就是我日常架构和运维的那类环境——把 Llama-2-70b 这样 130 GB 的模型分发到 50 个 GPU 节点，会造成严重的网络瓶颈。我亲眼见过这种模式把部署速度拖垮。

**之前：** 50 个 GPU 节点各自独立下载模型。

- 总带宽：从模型 hub 拉取 **6.5 TB**
- 时间：受源站服务器吞吐与限流约束
- 成本：互联网出网流量 × 50

**之后：** Seed Peer 拉取一次，P2P 在集群内分发。

- 源站带宽：**约 130 GB**（一次）
- 时间：初始种子完成后，接近本地 peer 的线速
- 成本：出网流量极小，大量集群内流量（免费）

当你在企业规模上管理自愈的多云 Kubernetes 集群时，这种源站流量的削减不是优化项——而是运维理智的前提条件。

#### 2. 多 hub 的模型来源

团队越来越多地从多个 hub 获取模型。一个团队可能用 Hugging Face 上的 Llama，同时用 ModelScope 上的 Qwen。两个 backend 都内置之后，Dragonfly 就成了**统一的分布层**，无论模型来自哪里：

```
# From Hugging Face
dfget hf://meta-llama/Llama-2-7b -O /models/llama2/ -r

# From ModelScope
dfget modelscope://qwen/Qwen-7B -O /models/qwen/ -r
```

同一张 P2P 网格，同一层缓存，同一套运维模型，只是来源不同。

#### 3. ML 流水线的 CI/CD

那些为验证特定模型版本而启动临时 runner 的模型评测流水线，能从 revision 固定中获益：

```
# Deterministic model versions in CI — from either hub
dfget hf://org/model --hf-revision abc123def -O /workspace/model/ -r
dfget modelscope://org/model --ms-revision v1.0 -O /workspace/model/ -r
```

结合 Dragonfly 的缓存层，不同 runner 上重复的 CI 运行会从本地 P2P 缓存拉取，而不是访问远端 hub。在我构建过的企业 CI/CD 系统里，这消除了流水线非确定性失败的最后几个来源之一：模型下载不稳定。

#### 4. 跨平台的模型来源

对于使用全球基础设施的组织，Hugging Face 充当主要 hub。Dragonfly 的双 hub 支持让单一分发平台能够路由到最优来源：

```
# Global clusters pull from Hugging Face
dfget hf://deepseek-ai/DeepSeek-R1 -O /models/DeepSeek-R1/ -r
```

#### 5. 气隙与边缘部署

对于互联网访问受限或完全不可用的环境——在受监管的企业与金融服务基础设施中很常见——Dragonfly 的 Seed Peer 可以先从联网的暂存区预先加载。一旦完成种子，内部节点就用 P2P 分发模型，全程不需要外部连接。

#### 6. 训练用的数据集分发

大规模训练作业往往需要把同一份数据集复制到各个数据并行 worker：

```
# From Hugging Face
dfget hf://datasets/allenai/c4/en/train-00000-of-01024.json.gz \
  -O /data/c4/train-00000.json.gz

# From ModelScope
dfget modelscope://datasets/damo/squad-zh/train.json \
  -O /data/squad-zh/train.json
```

P2P 分发把 O(N) 次源站拉取变成 O(1) 次源站拉取 + O(log N) 次 P2P 传播。

### 对比：为什么不直接用平台 CLI？

| 能力 | huggingface-cli / modelscope CLI | dfget hf:// / dfget modelscope:// |
| --- | --- | --- |
| 单源下载 | 支持 | 支持 |
| P2P 加速 | 不支持 | **支持** |
| piece 级并行 | 不支持 | **支持** |
| 集群级缓存 | 不支持 | **支持** |
| 带宽削减（N 节点） | 每节点 1x | **总计约 1x** |
| 多 hub 统一接口 | 不支持（各用各的 CLI） | **支持（单一工具）** |
| 私有仓库认证 | 支持 | 支持 |
| revision 固定 | 支持 | 支持 |
| 递归下载 | 支持 | 支持 |
| Kubernetes 原生集成 | 不支持 | **支持（DaemonSet）** |
| 可插拔 backend 系统 | 不支持 | **支持** |

平台专属 CLI 对个人开发者的工作流非常出色。Dragonfly 的原生协议支持面向的是**基础设施规模**的模型分发。

### 上手

#### 前置条件

- 已部署 Dragonfly 集群（scheduler + seed peer + 节点上的 peer）
- 目标机器上有 dfget CLI

#### 快速开始

**1. 安装 Dragonfly**（Kubernetes 上通过 Helm）：

```
helm repo add dragonfly https://dragonflyoss.github.io/helm-charts/
helm install dragonfly dragonfly/dragonfly \
  --namespace dragonfly-system --create-namespace
```

**2. 从任一 hub 以 P2P 下载模型：**

```
# From Hugging Face
dfget hf://deepseek-ai/DeepSeek-R1/model.safetensors -O ./model.safetensors

# From ModelScope
dfget modelscope://deepseek-ai/DeepSeek-R1/config.json -O ./config.json

# Recursive repository download (works with both)
dfget hf://deepseek-ai/DeepSeek-R1 -O ./DeepSeek-R1/ -r --hf-token=$HF_TOKEN
dfget modelscope://deepseek-ai/DeepSeek-R1 -O ./DeepSeek-R1/ -r --ms-token=$MS_TOKEN
```

**3. 验证 P2P 是否生效：**

```
# Check Dragonfly daemon logs for peer transfer activity
journalctl -u dfdaemon | grep "peer task"
```

### 下一步

这两个 backend 只是开始。这套架构是为可扩展性设计的——增加对更多模型 hub 的支持遵循同样的模式：实现 Backend trait、注册 scheme，整个 P2P 网格立刻就能服务新的来源。未来可能的增强包括：

- **智能预热**：根据使用模式自动在集群间为热门模型做种。
- **跨 revision 去重**：在模型的不同版本之间共享公共 piece（例如共享的 tokenizer 文件）。
- **跨 hub 去重**：当同一个模型同时存在于 Hugging Face 和 ModelScope 时，在下载来源之间共享 piece。
- **与 Kubernetes 模型服务框架集成**：在 KServe、Triton Inference Server 与 vLLM 中为 P2P 模型加载提供原生支持。
- **带宽感知调度**：根据 GPU 节点拓扑与网络邻近度对 P2P 传输排优先级。

### 参与贡献

把这些功能带到现实的 PR：

- [**dragonflyoss/client#1665**](https://github.com/dragonflyoss/client/pull/1665) —— `hf://` backend（Hugging Face）的 Rust 实现
- [**dragonflyoss/client#1673**](https://github.com/dragonflyoss/client/pull/1673) —— `modelscope://` backend（ModelScope）的 Rust 实现
- [**dragonflyoss/d7y.io#386**](https://github.com/dragonflyoss/d7y.io/pull/386) —— dfget 中 `hf://` 协议的文档
- [**dragonflyoss/d7y.io#396**](https://github.com/dragonflyoss/d7y.io/pull/396) —— dfget 中 `modelscope://` 协议的文档

Dragonfly 是 CNCF 毕业项目，欢迎贡献。如果你在做 AI 基础设施，并且对改进模型分发有想法，看看 [Dragonfly GitHub 仓库](https://github.com/dragonflyoss/dragonfly)并加入社区。

### 结论

AI 行业的模型分发问题不需要又一个包装脚本，也不需要再来一个 S3 bucket。它需要的是基础设施级的 P2P 分发，并且对「模型在哪里」有原生的理解——无论是 Hugging Face、ModelScope，还是下一个出现的模型 hub。

Dragonfly 现在原生会说 `hf://` 和 `modelscope://`：从全球最大的两个模型 hub 到集群中每个节点，路径是带认证的、感知 revision 的、P2P 加速的。每个 hub 一次源站拉取，peer 之间传播，没有额外运维开销。

模型在变大，集群在变大，hub 在变多。分发层必须跟上。

**现在它能跟上了。**

*Pavan Madduri 是 W.W. Grainger 的高级云平台工程师、CNCF Golden Kubestronaut。他专注于架构大规模、自愈的多云基础设施，并在企业 Kubernetes 环境中开拓「Agentic Ops」实践。他是云原生生态的活跃贡献者，关注可观测性与高性能容器分发。可在 [GitHub](https://github.com/pmady) 上关注他的工作。*

---

## 总结

- **省的是源站流量，不是总流量**：200 节点仍要落地 26 TB 数据，但只有约 130 GB 来自源站，其余在集群内网完成。出网费用、限流风险、源站吞吐瓶颈都按 N 缩减。
- **「边下边共享」是提速的关键**：如果必须等 Seed Peer 完整下完 130 GB 才开始分发给其他节点，总时间并没有缩短多少。按 piece 共享让分发与首次拉取重叠，这才是 99.5% 这个数字能成立的前提。
- **原生协议的真正价值是语义而非语法**：`hf://` 相比裸 HTTPS 多出来的东西——认证上下文、revision 固定、仓库结构——恰好是递归下载和 CI 可复现性依赖的部分。
- **适用边界**：节点数越多、模型越大、越需要跨环境重复拉取，收益越明显；单机开发或只有两三个节点时，引入 Scheduler + Seed Peer 的运维成本可能超过收益。气隙环境则属于「本来没别的办法」那一类。
- **与平台 CLI 的分工**：`huggingface-cli` / `modelscope` CLI 面向个人工作流，dfget 面向集群级分发；两者不是替代关系，但在 Kubernetes 里跑训练或推理时，DaemonSet + P2P 是更自然的一层。
