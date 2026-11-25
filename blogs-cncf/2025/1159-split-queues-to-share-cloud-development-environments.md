# 用队列拆分共享云开发环境

> 原文标题：Split Queues To Share Cloud Development Environments
> 原文链接：https://www.cncf.io/blog/2025/03/19/split-queues-to-share-cloud-development-environments/
> 发布日期：2025-03-19

---

## 核心要点

- mirrord 的核心能力是让「代码在本地跑、资源在集群里用」，因此整个团队可以共享一套云开发环境，不必给每位开发者复制一份架构。
- 新增的**队列拆分（queue splitting）**把「一条队列的消息」按过滤器分给多人：每个人的本地进程只收到自己该收的那部分。
- 首个支持的服务是 **Amazon SQS**，Apache Kafka 与 RabbitMQ 随后跟进。
- 机制是 mirrord operator 顶替部署版应用去消费原始队列，再按 filter 把消息转发到各自的临时队列——应用代码完全不用改，只靠环境变量指向不同队列。
- 会话结束时临时队列销毁；当最后一个拆分该队列的会话结束，为部署版应用创建的临时队列同样销毁。
- 这解决了一个真实痛点：以前多人同时调试同一个 consumer，谁先抢到消息全凭运气，还会互相干扰共享环境。

## 导读

把开发环境搬到云端之后，团队普遍会遇到一个更细的麻烦：环境共享了，但「消息」这类可消费的数据没法共享——一条队列里的消息只能被一个消费者取走，于是两个开发者同时调同一个 consumer，就变成了抢消息。mirrord for Teams 的队列拆分用一个很轻的办法绕开了这个问题：不改代码，只在 operator 侧把原始队列的消息按属性过滤后转发到每人一条临时队列。这篇文章交代了配置长什么样、两个开发者同时工作时的实际行为，以及临时队列的生命周期。

---

[mirrord](https://mirrord.dev/docs/overview/teams) 之所以对许多组织来说是颠覆性的，原因之一就是它让整个团队可以共用一套云环境：不需要给每位开发者跑整套环境，不需要把整个架构搬到自己笔记本上，也不需要为了测试或调试新代码而重新部署到 Kubernetes。开发者在 IDE 里按下「run」，代码就以 [remocally](https://mirrord.dev/) 的方式执行——代码在本地跑，但能访问 Kubernetes 集群内外的任意所需资源。有了 mirrord for Teams，开发者甚至可以同时改同一个服务，并自行决定如何在彼此之间切分可消费的数据，比如进来的 HTTP 请求，现在还有队列消息。

远程的队列消息可以通过一项叫队列拆分（queue splitting）的新功能，在本地进程之间划分。使用队列拆分，开发者可以为自己的 mirrord 会话配置队列消息过滤器，应用在从队列取消息时只会收到匹配过滤器的那些消息。这样一来，开发者可以自己生成测试消息，并确信收到这些消息的正是 IDE 里跑的那个应用。此外，应用只会读发给它的消息，其余消息留给远程服务（或其他开发者）去读，从而避免干扰共享环境。首个支持的队列服务是 Amazon Simple Queue Service，对 Apache Kafka 与 RabbitMQ 的支持即将到来。

> 💡 **译注**：为什么用「过滤器 + 临时队列」而不是让每个开发者自己建一条队列？因为建独立队列意味着改代码或改部署配置：生产端要往哪条队列写、消费端读哪条，都得跟着变，而这些恰恰是共享环境里最不该为调试而改的东西。拆分的思路是保持代码与队列名不变，只改「应用看到的环境变量」——operator 在会话启动时把本地应用和部署版应用各自可见的队列名替换成不同的临时队列，业务代码对此一无所知。代价是把消息路由的职责从应用转移到了 operator，所以前提是 operator 有权限消费原始队列。

**队列拆分的运作原理（简述）**

要启用队列拆分，需要先做一些初始化配置（[文档里有说明](https://mirrord.dev/docs/using-mirrord/queue-splitting/)），这必须由拥有相应 Kubernetes 集群与 AWS 账号权限的人完成。配置好之后，开发者就可以在 [mirrord 配置文件里设置过滤器](https://mirrord.dev/docs/reference/configuration/#feature-split_queues)，并以启用队列拆分的方式启动 mirrord 会话。目前，从队列读消息的应用必须在环境变量里声明它读取的队列名，这个环境变量直接定义在 Kubernetes 的 deployment 定义里，或者定义在 [Argo rollout](https://argoproj.github.io/rollouts/) 里。会话启动时，mirrord operator 会创建新的临时队列，并修改本地应用与部署版应用各自可见的环境变量，使它们指向不同的队列。

随后，mirrord operator 代替部署版应用去消费原始队列的消息，并根据定义的过滤器把消息转发到对应的临时队列。一次 mirrord 会话结束时，为它创建的临时队列被删除。当所有拆分某条队列的 mirrord 会话都结束后，为部署版应用创建的临时队列同样被删除。

下图示意这套拆分关系：

{{< figure src="/images/posts/cncf/1159-split-queues-to-share-cloud-development-environments/01-queue-splitting.svg"
    caption="队列拆分：operator 顶替部署版应用消费原始 SQS 队列，按消息属性过滤后分别转发到 Amy、Bruno 与部署版的临时队列，三方互不抢消息。" >}}

**两个用户的故事**

为了让这个功能的用例更具体一点，我们设想一个团队正在开发[这个示例项目](https://github.com/metalbear-co/playground)，其中多个微服务部署在 Kubernetes 上。项目里有一个叫 `ip-visit-counter` 的服务，每次收到请求就往一条 SQS 队列写一条消息；服务 `ip-visit-sqs-consumer` 从那条队列读消息。

如果 Amy 想测试她正在改的新版本——在这个版本里 `ip-visit-counter` 发送的消息格式变了——她可以用 mirrord 把这个服务跑在本地，让它给所有自己产生的消息设置属性 `"x-pg-tenant": "Amy"`，然后运行她改过的 `ip-visit-sqs-consumer`，并对队列使用过滤器 `"x-pg-tenant": "^Amy$"`。为了做到这一点，她在自己的 mirrord 配置文件里加上这段设置：

```json
{
  "feature": {
    "split_queues": {
      "ip-count": {
        "queue_type": "SQS",
        "message_filter": {
          "x-pg-tenant": "^Amy$"
        }
      }
    }
  }
}
```

这样一来，跑在她 IDE 本地的应用会收到她为它生成的全部消息，而且只收到这些消息。部署版应用不会收到其中任何一条。她可以打断点，调试自己的应用如何处理这些队列消息。

部署版应用仍然会收到并非由 Amy 改动后的 producer 生成的消息，所以 Amy 并没有破坏共享环境。

现在假设 Amy 的队友 Bruno 想修 consumer 服务里的某个 bug。他也希望自己本地跑的应用能从队列读消息。Bruno 只需要在自己的 mirrord 配置文件里设置他自己的过滤器（例如 `"x-pg-tenant": "^Bruno$"`），确保他为了调试而生成的消息匹配这个过滤器，就能在同一时间和 Amy 处理同一个服务、从同一条队列消费消息。在背后，Amy 与 Bruno 同时拆分这条队列时，配置长这样：

{{< figure src="/images/posts/cncf/1159-split-queues-to-share-cloud-development-environments/02-two-users.svg"
    caption="两人同时拆分同一条队列：消息属性决定归属，operator 是唯一的消费方，本地与集群的应用各自只看到自己的临时队列。" >}}

**试一试，保持联系**

如果你想试用 SQS 拆分但还没有 mirrord for Teams，[注册免费试用](https://app.metalbear.co/)即可。它不需要绑支付方式，也不会在你没有订阅的情况下自动续期。如果想和我们聊聊，欢迎写信到 hi@metalbear.co，或加入[我们的 Discord 服务器](https://discord.gg/metalbear)。

---

## 总结

- **问题不在环境不足，而在「可消费的数据」无法共享**：算力和配置可以用命名空间切分，但一条队列的消息天然是排他的，这才是多人同时调试同一个 consumer 时冲突的根源。
- **方案的关键是「谁在消费」**：让 operator 成为原始队列的唯一消费者，应用层的竞争就消失了；过滤与转发都在 operator 侧完成，业务代码零改动。
- **前提条件不能忽略**：需要集群与 AWS 账号权限做一次性初始化，且队列名必须由 deployment 或 Argo rollout 里的环境变量声明——这是 operator 定位队列的依据。
- **生命周期是这套设计的安全垫**：会话结束即销毁临时队列，全部拆分会话结束后连部署版应用的临时队列也一并销毁，不会留下无人消费的残留队列和持续计费。
- 适用边界：这是**测试与调试**用的隔离手段，不是流量切分或灰度发布机制；消息过滤依赖你能控制生产端的消息属性，若队列里已有大量无属性历史消息，过滤规则需要相应放宽。
