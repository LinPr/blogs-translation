# 用 Java 开发 Kubernetes 控制器

> 原文标题：Develop a Kubernetes controller in Java
> 原文链接：https://kubernetes.io/blog/2019/11/26/develop-a-kubernetes-controller-in-java/
> 发布日期：2019-11-26
> 原文作者：Min Kim (Ant Financial), Tony Ado (Ant Financial)

---

## 核心要点

- 官方 Kubernetes Java SDK 在 6.0.1 版本中补齐了 informer、work queue、leader election 等 Golang SDK 里久经验证的核心构件，并额外提供了一个 controller-builder SDK，把散件装配成开箱可跑的控制器。
- 接入成本只有一个 Maven 依赖 `io.kubernetes:client-java-extended:6.0.1`，之后用 `ControllerBuilder` 链式声明 watch 的 GVK、reconciler、worker 线程数与就绪判定即可。
- 设计上直接对标 controller-runtime，并借助 Java 泛型把封装做得更精简；多个控制器可以再组合成 controller-manager，或加上 leader election 部署成 HA 形态。
- 做这件事的两条理由：把无法轻易重写的遗留 Java 企业系统接进 Kubernetes，以及复用 Java 在 SQL 支持和开源库积累上的优势（例如在 SQL 存储之上实现 aggregated apiserver）。

## 导读

Non-Golang 开发者想写自己的 controller/operator，长期卡在没有趁手的库上：Golang 侧有 controller-runtime、operator SDK，Java 侧近乎空白。这篇文章介绍 Ant Financial 团队在官方 Kubernetes Java SDK 里补上的那一块——把 informer、work queue、leader election 从 Golang SDK 移植过来，再用一个 builder 把它们连成 runnable 的控制器。读完之后你会知道它解决了什么问题、代码长什么样、以及它与 controller-runtime 的取舍差异。

---

官方 [Kubernetes Java SDK](https://github.com/kubernetes-client/java) 项目最近发布了他们的最新成果：为 Java 的 Kubernetes 开发者提供一个顺手的 controller-builder SDK，让开发高级工作负载或系统变得更容易。

## 总体情况

Java 毫无疑问是世界上最流行的编程语言之一，但在一段时间里，非 Golang 开发者要构建自定义的 controller/operator 相当困难，原因是社区里缺少可用的库。在 Golang 的世界里已经有一些优秀的 controller 框架，比如 [controller runtime](https://github.com/kubernetes-sigs/controller-runtime)、[operator SDK](https://github.com/operator-framework/operator-sdk)。这些现存的 Golang 框架依赖 [Kubernetes Golang SDK](https://github.com/kubernetes/client-go) 提供的各种工具，而这些工具已经过多年验证，被证明是稳定的。

在与 Kubernetes 平台做更深集成这一新兴需求的推动下，我们不仅把 Golang SDK 里许多关键工具移植到了 Kubernetes Java SDK 中——包括 informers、work-queues、leader-elections 等——还开发了一个 controller-builder SDK，把所有这些组件顺顺当当地接成一个可运行的控制器。

下图是一个控制器最核心的回路：informer 负责把 API server 的状态同步到本地缓存，work queue 负责去重与限速，reconciler 只处理队列里的 key，然后按需要把期望状态写回 API server。

{{< figure src="/images/posts/kubernetes/303-develop-a-kubernetes-controller-in-java/01-reconcile-loop.svg"
    caption="控制器回路的四段：kube-apiserver 的 list/watch 喂给 informer 的本地缓存，事件变成 key 进入限速队列，reconciler 消费 key 并把结果写回 API server——这也是 Java controller-builder 里 watch / workQueue / reconciler / workerCount 四个概念的位置。" >}}

> 💡 **译注**：为什么一定要 informer + work queue，而不是直接在 watch 回调里写业务？因为 watch 是流式的、会断的、会重放的，直接在回调里做重活既容易漏事件，也会把 API server 打爆。informer 把 watch 结果落进本地缓存并提供 lister（读缓存不发请求），work queue 则把「要处理什么」压缩成去重后的 key，还顺带做了失败退避重试——控制器的幂等性正是建立在这两层之上。

## 背景

为什么要用 Java 来实现 Kubernetes 工具？你可能会因为下面这些理由选择 Java：

- **集成遗留的企业级 Java 系统**：很多公司出于稳定性考虑，把遗留系统或框架留在 Java 上。我们没办法轻易把所有东西都搬到 Golang。
- **更丰富的开源社区资源**：Java 很成熟，几十年下来积累了大量的开源库，尽管 Golang 对开发者来说正变得越来越花哨、越来越流行。此外，如今的开发者已经可以在 SQL 存储之上开发自己的 aggregated-apiserver，而 Java 对 SQL 的支持要好得多。

## 怎么用？

以 Maven 项目为例，把下面的依赖加进你的 dependencies：

```
<dependency>
    <groupId>io.kubernetes</groupId>
    <artifactId>client-java-extended</artifactId>
    <version>6.0.1</version>
</dependency>
```

然后就可以用上 SDK 提供的 builder 来写你自己的控制器了。比如下面这个简单的控制器，在收到 watch 通知时打印节点信息，完整示例见[这里](https://github.com/kubernetes-client/java/blob/master/examples/examples-release-13/src/main/java/io/kubernetes/client/examples/ControllerExample.java)：

```
...
    Reconciler reconciler = new Reconciler() {
      @Override
      public Result reconcile(Request request) {
        V1Node node = nodeLister.get(request.getName());
        System.out.println("triggered reconciling " + node.getMetadata().getName());
        return new Result(false);
      }
    };
    Controller controller =
        ControllerBuilder.defaultBuilder(informerFactory)
            .watch(
                (workQueue) -> ControllerBuilder.controllerWatchBuilder(V1Node.class, workQueue).build())
            .withReconciler(nodeReconciler) // required, set the actual reconciler
            .withName("node-printing-controller") // optional, set name for controller for logging, thread-tracing
            .withWorkerCount(4) // optional, set worker thread count
            .withReadyFunc( nodeInformer::hasSynced) // optional, only starts controller when the cache has synced up
            .build();
```

如果你留意的话，这个新的 Java 控制器框架从 [controller-runtime](https://github.com/kubernetes-sigs/controller-runtime) 的设计中学到了很多——后者成功地把控制器内部那些复杂的部件封装成了若干干净的接口。借助 Java 的泛型，我们甚至往前走了一小步，把封装做得更简洁。

至于更高级的用法，我们可以把多个控制器包成一个 controller-manager，或者包成一个带 leader election 的控制器，以便以 HA 方式部署。一句话总结：Golang SDK 里能找到的等价实现，这里基本都能找到，更高级的特性我们正在积极开发中。

## 后续计划

官方 Kubernetes Java SDK 项目背后的社区会继续聚焦于为那些希望用 Java 编写云原生应用、扩展 Kubernetes 的开发者提供更多有用的工具。如果你想了解更详细的细节，请看我们的仓库 [kubernetes-client/java](https://github.com/kubernetes-client/java)。也欢迎通过 Issues 或 [Slack](http://kubernetes.slack.com/messages/kubernetes-client/) 把反馈告诉我们。

---

## 总结

- **Java 侧补齐的是基础件，而不是换个语言的 operator 框架**：informer、work queue、leader election 这些从 client-go 移植过来的组件才是重点，builder 只是把它们串起来。
- **`withReconciler` 是必填项，其余都是可选项**：`withName` 只影响日志与线程追踪，`withWorkerCount` 控制并发度，`withReadyFunc` 用 `informer::hasSynced` 保证缓存就绪后才启动——漏掉最后一项，控制器可能在空缓存上做错误判断。
- **reconciler 必须是幂等的**：`Result(false)` 表示不再重新入队；返回 `true` 会立即重排，处理不当会形成热循环。
- **适用边界**：如果你的团队和存量系统都在 Java 上，且大量逻辑依赖 SQL，用这套 SDK 比自己维护一个 Go 二进制更划算；反之若团队已是 Go 栈，controller-runtime 的生态成熟度仍然领先。
- **它验证的是「Kubernetes 扩展点足够语言无关」这件事**：controller 本质上只是一组对 API server 的读写循环与本地缓存，换语言不改变语义。
