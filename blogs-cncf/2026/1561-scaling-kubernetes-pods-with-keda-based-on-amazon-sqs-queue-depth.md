# 用 KEDA 基于 Amazon SQS 队列深度扩缩 Kubernetes Pod

> 原文标题：Scaling Kubernetes pods with KEDA based on Amazon SQS queue depth
> 原文链接：https://www.cncf.io/blog/2026/07/31/scaling-kubernetes-pods-with-keda-based-on-amazon-sqs-queue-depth/
> 发布日期：2026-07-31
> 原文作者：Albena Galabova（Itgix）

---

## 核心要点

- 异步队列型负载的真正扩缩信号是**积压（backlog）**，不是 CPU / 内存利用率：worker 可能 CPU 闲着，而 SQS 里已堆了上千条消息。
- 副本数公式很直接：`desired = ceil(outstanding messages / queueLength)`，`outstanding` 包含可见消息与 `ApproximateNumberOfMessagesNotVisible` 两种。
- 用 `TriggerAuthentication` 的 `podIdentity: aws` 走 EKS Pod Identity，配合 `queueURLFromEnv` 避免把队列 URL 写死。
- 示例配置里 `queueLength: 10`、`activationQueueLength: 1`、`cooldownPeriod: 120`、`minReplicaCount: 0`，即队列空时缩到零。
- `cooldownPeriod` 与 HPA `stabilizationWindowSeconds` 控制的是两条不同的缩容路径，必须分开调。
- 三个高频故障：队列 URL / IAM 权限错导致不扩容、in-flight 消息被计数导致副本过多、延迟或未确认消息导致永不缩零。

## 导读

这篇是一份可直接照做的操作指南：如何让 KEDA 盯着 Amazon SQS 的队列深度，在 EKS 上把 worker Deployment 从 0 扩到 30 再缩回 0。它先解释为什么 CPU 利用率在事件驱动架构里是个坏指标，然后给出完整的实现步骤——Helm 装 KEDA、配 IAM 策略、写 `TriggerAuthentication` 与 `ScaledObject`、验证扩缩行为——最后落到调参建议和排障清单。读完你会知道那个 `queueLength` 到底该怎么取值，以及为什么「扩不出去」和「缩不回来」通常不是同一个原因。

---

在事件驱动的 Kubernetes 架构里，CPU 与内存利用率往往无法反映真实的系统压力。一个 worker Pod 从 CPU 角度看可能一直闲着，而 Amazon SQS 队列里已经堆了上千条消息。另一种情况是，流量高峰早已过去，Pod 却还在继续运行。

对异步的、基于队列的负载而言，积压才是真正的扩缩信号——而不是基础设施利用率。

本文你将学到：

- Amazon SQS 队列深度如何作为事件驱动 worker 的自动扩缩指标
- 如何在 Amazon EKS 上使用 [KEDA](https://keda.sh/) 配合 AWS pod identity 扩缩工作负载
- KEDA 如何从队列深度计算出期望副本数
- 如何调优 `queueLength`、`activationQueueLength`、冷却时间与 HPA 行为
- 如何验证扩缩行为并排查常见问题

**为什么这很重要：** 在队列驱动的系统中，消息处理延迟会直接影响用户与下游系统。基于 SQS 深度扩缩能让自动扩缩与实际需求对齐，从而更快应对突发流量，并在队列为空时降低闲置成本。

### 1. 前置条件

在实现基于 Amazon SQS 的 KEDA 自动扩缩之前，请确保你具备：

- 一个运行受支持 Kubernetes 版本的 Amazon EKS 集群
- 集群中已安装 KEDA（例如通过 kedacore Helm chart）
- 已选定一种 AWS 认证方式（IRSA 或 EKS Pod Identity）
- 一个已存在的 Amazon SQS 队列
- 一个设计为从该队列消费消息的 worker Deployment

### 2. 架构与请求流

这套架构依赖 KEDA 观测 Amazon SQS 队列指标，并基于积压管理 Kubernetes Horizontal Pod Autoscaler（HPA）。

**请求流：**

1. 生产者把消息发送到 Amazon SQS 队列
2. KEDA 轮询队列属性以确定积压量
3. KEDA 更新 HPA 中的目标指标
4. HPA 扩缩 worker Deployment
5. Kubernetes 调度额外的 Pod 来处理消息
6. 随着队列排空，副本数回落

这一模型让扩缩决策直接与尚未完成的工作量绑定。

{{< figure src="/images/posts/cncf/1561-scaling-kubernetes-pods-with-keda-based-on-amazon-sqs-queue-depth/01-scaling-chain.svg"
    caption="SQS 队列深度驱动的扩缩链路：KEDA 只负责把「还有多少活」翻译成 HPA 的外部指标，真正调整副本数的仍是 HPA。" >}}

### 3. 实现步骤

#### 通过 Helm 安装 KEDA

推荐的 KEDA 安装方式是通过 Helm：

```
# 添加 KEDA Helm 仓库
helm repo add kedacore https://kedacore.github.io/charts
helm repo update

# 将 KEDA 安装到独立 namespace
helm install keda kedacore/keda \
  --namespace keda \
  --create-namespace
```

**这一步做了什么：** 部署 KEDA operator 与 metrics API server，以及 `ScaledObject`、`TriggerAuthentication` 等 CRD。

#### 部署挂载了 AWS 身份的 worker

一个 SQS 消费者通常需要以下权限：

- `GetQueueAttributes`
- `GetQueueUrl`
- `ReceiveMessage`
- `DeleteMessage`
- `ChangeMessageVisibility`

**IAM 策略示例：**

```
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ConsumeFromQueue",
      "Effect": "Allow",
      "Action": [
        "sqs:GetQueueAttributes",
        "sqs:GetQueueUrl",
        "sqs:ReceiveMessage",
        "sqs:DeleteMessage",
        "sqs:ChangeMessageVisibility"
      ],
      "Resource": "arn:aws:sqs:us-east-1:123456789012:orders-queue"
    }
  ]
}
```

**这一步做了什么：** 只授予所需 SQS 队列的权限，落实最小权限。

#### 配置 KEDA 认证与 ScaledObject

KEDA 通过 `TriggerAuthentication` 与 `ScaledObject` 把 Deployment 和 SQS 队列连接起来。使用 `queueURLFromEnv` 可以避免把队列 URL 硬编码。

```
apiVersion: keda.sh/v1alpha1
kind: TriggerAuthentication
metadata:
  name: sqs-processor-auth
  namespace: workers
spec:
  podIdentity:
    provider: aws
---
apiVersion: keda.sh/v1alpha1
kind: ScaledObject
metadata:
  name: sqs-processor
  namespace: workers
spec:
  scaleTargetRef:
    name: sqs-processor
  pollingInterval: 10
  cooldownPeriod: 120
  minReplicaCount: 0
  maxReplicaCount: 30
  advanced:
    horizontalPodAutoscalerConfig:
      behavior:
        scaleDown:
          stabilizationWindowSeconds: 60
  triggers:
    - type: aws-sqs-queue
      authenticationRef:
        name: sqs-processor-auth
      metadata:
        queueURLFromEnv: QUEUE_URL
        awsRegion: us-east-1
        queueLength: "10"
        activationQueueLength: "1"
```

**这一步做了什么：** 定义 KEDA 如何向 AWS 认证、以及副本如何计算。每个 Pod 对应 10 条消息，队列为空时启用缩到零。

> 💡 **译注**：`queueLength` 与 `activationQueueLength` 容易混。`queueLength` 是**扩缩计算的分母**——每多少条积压配一个 Pod，它决定扩容的斜率；`activationQueueLength` 是**激活阈值**——积压低于它时 KEDA 直接把副本数按 0 处理，把 Deployment 从零拉起（`minReplicaCount: 0` 时从 0 到 1 这一步不是 HPA 做的，是 KEDA 的 activation 逻辑做的）。所以 `activationQueueLength` 必须小于等于 `queueLength`，否则会出现「指标不够、永远不激活」的死角。同理，`cooldownPeriod`（KEDA 侧，从最后一次活跃到缩零的等待）与 HPA 的 `stabilizationWindowSeconds`（HPA 侧，缩容前回看的时间窗）作用在不同阶段，只调其中一个通常没用。

### 4. 副本计算逻辑

KEDA 这样计算尚未完成的工作量：

```
ApproximateNumberOfMessages
+ ApproximateNumberOfMessagesNotVisible
(+ 延迟消息，若启用)
```

副本计算：

```
desired replicas = ceil(outstanding messages / queueLength)
```

**示例（`queueLength: "10"`）：**

- 0 条消息 → 0 个 Pod
- 8 条消息 → 1 个 Pod
- 25 条消息 → 3 个 Pod
- 95 条消息 → 10 个 Pod

最终副本数受 `minReplicaCount` 与 `maxReplicaCount` 约束。

### 5. 验证

应用 manifest 之后：

1. 向 SQS 队列发送 50 条消息

2. 检查 ScaledObject：

```
kubectl get scaledobject sqs-processor -n workers
```

3. 观察 Pod 扩缩：

```
kubectl get pods -n workers -w
```

4. 确认处理完成后 Pod 缩回零

### 6. 排查常见问题

**没有扩容**

- 原因：队列 URL 或 IAM 权限不正确
- 检查：`kubectl describe scaledobject`、KEDA operator 日志

**Pod 太多**

- 原因：in-flight（正在处理中）消息被计入
- 检查：`scaleOnInFlight`、SQS visibility timeout

**永远不缩到零**

- 原因：存在延迟消息或未确认消息
- 检查：队列属性与应用行为

**HPA 存在但不扩缩**

- 原因：认证失败或指标拉取错误
- 检查：KEDA 日志与 fallback 状态

### 7. 生产环境调优建议

- **依据吞吐量选择 `queueLength`**，而不是凭感觉
- **分别调优 cooldown 与 HPA 行为**——它们控制不同的缩容路径
- **启用 fallback 副本数**，在指标不可用时保持韧性
- **根据 visibility timeout 的行为决定是否计入 in-flight 消息**

## 结论

基于队列的负载，最适合让自动扩缩由「等待处理的工作量」驱动，而不是传统基础设施指标。能感知积压的扩缩让应用更快响应需求变化，同时在低峰期减少不必要的资源消耗。

尽管本文以 Amazon SQS、Amazon EKS 与 KEDA 演示了这一方案，同样的设计模式适用于许多事件驱动架构与消息平台。关键在于选出一个能准确代表工作负载需求的扩缩信号，并让自动扩缩行为贴合应用的特征。

随着组织越来越多地采用异步、事件驱动的系统，能感知工作负载的自动扩缩将成为构建有韧性、高效、且成本合理的 Kubernetes 部署的重要组成部分。

---

## 总结

- **指标选错，调参无解**：CPU 利用率衡量的是「忙不忙」，队列深度衡量的是「还剩多少活」。前者在长轮询、IO 等待、批量拉取的 worker 上几乎总是失真。
- **公式简单，边界条件才是难点**：`ceil(outstanding / queueLength)` 一眼就懂，但 `outstanding` 是否包含 in-flight 消息、是否包含延迟消息、`activationQueueLength` 设得比 `queueLength` 还大会不会卡住首次激活，这些才决定线上表现。
- **两条缩容路径要一起看**：KEDA 的 `cooldownPeriod` 管「多久没活了才缩到零」，HPA 的 `stabilizationWindowSeconds` 管「缩容前看多长时间窗」。只调前者或只调后者，缩容抖动都治不好。
- **排障先分「不扩」还是「不缩」**：不扩多半是队列 URL、IAM 权限或认证方式；不缩多半是 in-flight / 延迟消息让 `outstanding` 永远不为零。两个方向的日志入口也不同（`kubectl describe scaledobject` 与 KEDA operator 日志 vs. 队列属性）。
- **好消息是这个模式可迁移**：SQS + EKS + KEDA 只是其中一种组合，凡是能暴露「待处理排队长度」的消息系统，都可以套同一套信号选择与调参思路。
