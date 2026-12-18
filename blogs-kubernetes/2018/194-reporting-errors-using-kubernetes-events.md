# 用 Kubernetes Event 把控制面的错误上报给应用

> 原文标题：Reporting Errors from Control Plane to Applications Using Kubernetes Events
> 原文链接：https://kubernetes.io/blog/2018/01/reporting-errors-using-kubernetes-events/
> 发布日期：2018-01-25

---

## 核心要点

- Box 用 Kubernetes Event 解决了一个具体的可观测性断点：错误发生在 control plane，根因却在应用的 CRD 配置里，而应用 owner 没有 control plane 的日志访问权限。
- 做法是让 control plane 服务把校验错误写进**相关 Pod 的 event stream**，这样错误会直接出现在用户已经会用的 `kubectl describe pod` 输出里。
- 对比方案是自建 status 网页，被否决：对用户来说那是一套要学的新界面、要记的新地址、排障时多一次上下文切换。
- 实现只有两步：用 `record.NewBroadcaster()` + `EventSinkImpl` 建一个 `EventRecorder`，然后用 `reference.GetReference` 拿到 Pod 引用后调 `recorder.Event()`。
- 事件以 `Warning` 类型、自定义 reason（如 `pki ServiceName error`）写入，`kubectl describe` 里能看到发生次数（Count）与首末时间。
- 示例代码已开源在 `box/error-reporting-with-kubernetes-events`，同时 upstream 的 `sample-controller` 也采用了同样的模式。

## 导读

平台团队最容易被忽视的成本，不是跑不跑得动，而是「帮用户读日志」——用户配错了东西，报错落在用户看不到的地方，于是每次都要平台的人去翻 control plane 日志再转述。Box 的这篇实践给出了一个成本极低的破局方式：既然用户已经会用 `kubectl describe`，那就把诊断信息推进他们本来就会看的地方。文章结构很实用：先讲 PKI 这个具体场景与安全边界的约束，再讲为什么 status 页面方案不行，最后贴出十几行就能用的 client-go 代码。

---

在 [Box](https://www.box.com/)，我们管理着若干大规模 Kubernetes 集群，它们作为一个内部平台即服务（PaaS）为数百个已部署的微服务提供服务。这些微服务中的大多数是支撑 box.com 为超过 8 万名客户提供服务的应用。PaaS 团队还部署了一些与平台基础设施相关联的服务，作为*控制面*。

Box 控制面的一个用例是[公钥基础设施](https://en.wikipedia.org/wiki/Public_key_infrastructure)（*PKI*）处理。在我们的基础设施里，需要新 SSL 证书的应用同时需要在控制面触发一些处理。由于安全原因，我们的大多数应用不被允许自行生成新的 SSL 证书。控制面有另外的安全边界与网络访问权限，因此被允许生成证书。

如果一个应用需要新证书，应用 owner 显式地把一个 [Custom Resource Definition](https://kubernetes.io/docs/tasks/access-kubernetes-api/extend-api-custom-resource-definitions/)（CRD）加进应用的 Kubernetes 配置 [1]。这个 CRD 指定 SSL 证书的参数：*name、common name* 以及其他。控制面里的一个微服务 watch 这些 CRD，并触发 SSL 证书生成的相应处理 [2]。证书准备好之后，同一个控制面服务把它以 Kubernetes [Secret](https://kubernetes.io/docs/concepts/configuration/secret/) 的形式发给 API server [3]。之后，应用容器通过 Kubernetes [Secret 的 VolumeMount](https://kubernetes.io/docs/concepts/storage/volumes/#secret) 访问它们的证书 [4]。你可以在我们的[示例应用](https://github.com/box/error-reporting-with-kubernetes-events)里看到一个可运行的 demo。

下图示意这条 PKI 流程里四个步骤的走向：

![PKI 流程：应用声明 CRD（1），控制面 watch 到后生成证书（2），把证书写回 Secret（3），应用容器通过 Secret volumeMount 读取（4）。错误发生在第 2 步，但根因往往在第 1 步的 CRD 内容里。](/images/posts/kubernetes/194-reporting-errors-using-kubernetes-events/01-pki-flow.svg)

本文余下部分讨论这个控制面「被触发」处理中的错误场景。我们尤其关心用户输入错误。因为 SSL 证书参数来自应用配置文件里的 CRD 格式内容，如果那份 CRD 描述里有错会怎样？哪怕一个拼写错误都会导致 SSL 证书创建失败。错误信息存在于控制面，尽管根因最可能在应用的配置文件里。而应用 owner 没有访问控制面状态或日志的权限。

以规模化的方式把正确的诊断交给应用 owner 让她自己修好错误，成了一个严重的生产效率问题。Box 快速向微服务迁移，导致每周都有若干新部署。大量首次使用的用户并不了解基础设施的每个细节，却需要顺利完成服务部署并轻松排查问题。作为基础设施的 owner，我们不想成为瓶颈——去读控制面日志里的错误再转告应用 owner。如果 owner 的配置在某处引起了错误，owner 需要的是能完全自主定位的诊断。这些错误数据必须自动流动，不涉及任何人工。

经过大量思考与试验，我们发现 [Kubernetes Event](https://v1-7.docs.kubernetes.io/docs/api-reference/v1.7/#event-v1-core) 非常适合自动传达这类错误。如果错误信息被放进某个 Pod 的 event stream，它就会出现在 `kubectl describe` 的输出里。即便是初学者，也能执行 `kubectl describe pod` 并拿到错误诊断。

我们试验过用控制面服务的状态网页作为 Kubernetes Event 的替代方案。我们确定状态页可以在每次处理完一个 SSL 证书后更新，应用 owner 可以探测状态页并从那里取得诊断。但在初步试验状态页之后，我们发现它的效果不如 Kubernetes Event 方案。状态页会变成应用 owner 需要学习的新界面、需要记住的新网址，排障时还要多一次切换到另一个工具的上下文切换。而 Kubernetes Event 会干净地出现在 `kubectl describe` 输出中，开发者很容易认出来。

下面是一个简化示例，展示我们如何用 Kubernetes Event 跨不同服务上报错误。我们开源了一个[示例 Golang 应用](https://github.com/box/error-reporting-with-kubernetes-events)，它代表了前面提到的控制面服务。它 watch CRD 上的变更并做输入参数检查。如果发现错误，就生成一个 Kubernetes Event，并更新相关 Pod 的 event stream。

示例应用执行这段[代码](https://github.com/box/error-reporting-with-kubernetes-events/blob/master/cmd/controlplane/main.go#L201)来搭建 Kubernetes Event 的生成：

```go
// eventRecorder returns an EventRecorder type that can be
// used to post Events to different object's lifecycles.
func eventRecorder(
   kubeClient *kubernetes.Clientset) (record.EventRecorder, error) {
   eventBroadcaster := record.NewBroadcaster()
   eventBroadcaster.StartLogging(glog.Infof)
   eventBroadcaster.StartRecordingToSink(
      &typedcorev1.EventSinkImpl{
         Interface: kubeClient.CoreV1().Events("")})
   recorder := eventBroadcaster.NewRecorder(
      scheme.Scheme,
      v1.EventSource{Component: "controlplane"})
   return recorder, nil
}
```

一次性设置完成后，下面这段[代码](https://github.com/box/error-reporting-with-kubernetes-events/blob/master/cmd/controlplane/main.go#L163)会生成挂到 Pod 上的事件：

```go
ref, err := reference.GetReference(scheme.Scheme, &pod)
if err != nil {
   glog.Fatalf("Could not get reference for pod %v: %v\n",
      pod.Name, err)
}
recorder.Event(ref, v1.EventTypeWarning, "pki ServiceName error",
   fmt.Sprintf("ServiceName: %s in pki: %s is not found in"+
      " allowedNames: %s", pki.Spec.ServiceName, pki.Name,
      allowedNames))
```

更多实现细节可以通过运行示例应用来理解。

如前所述，下面是应用 owner 看到的相关 `kubectl describe` 输出。

```
Events:
  FirstSeen   LastSeen   Count   From         SubObjectPath   Type      Reason         Message
  ---------   --------   -----   ----         -------------   --------   ------
  ....
  1d      1m      24   controlplane            Warning      pki ServiceName error   ServiceName: appp1 in pki: app1-pki is not found in allowedNames: [app1 app2]
  ....
```

我们演示了一个 Kubernetes Event 的实际用例。在配置错误的情况下向程序员提供自动反馈，显著改进了我们的排障工作。将来，我们计划在类似用例下的各种其他应用中使用 Kubernetes Event。最近创建的 [sample-controller](https://github.com/kubernetes/sample-controller) 示例在类似场景中也用了 Kubernetes Event。很高兴看到有更多示例应用可以引导社区。我们很期待继续探索 Event 以及 Kubernetes API 其余部分的其他用例，让工程师的开发更轻松。

*如果你有想分享的 Kubernetes 经验，请[提交你的故事](https://docs.google.com/a/google.com/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)。如果你在组织中使用 Kubernetes 并希望更直接地表达你的体验，可以考虑加入 [CNCF 最终用户社区](https://www.cncf.io/people/end-user-community/)——Box 和几十家志同道合的公司都在其中。*

特别感谢 Greg Lyons 与 Mohit Soni 的贡献。

> 💡 **译注**：这个方案之所以有效，关键在于 Event 的归属对象选择。Kubernetes Event 是 namespaced 资源，且必须通过 `involvedObject` 关联到某个对象；把它挂到**用户自己的 Pod** 上而不是控制面自己的 Service 上，等于借用了 Pod 的 RBAC 可见范围——用户本来就有权限 `describe` 自己的 Pod，于是错误信息自动落进了他的权限边界内。反过来，如果把事件挂在控制面的对象上，用户既看不到，也不会想到去查。另外要注意 Event 有 TTL（默认 1 小时，由 kube-apiserver 的 `--event-ttl` 控制），它适合「即时诊断」，不适合当作长期错误归档——这是这条链路与真正的告警/日志系统之间的分工。

---

## 总结

1. **先想清楚「诊断信息该出现在谁的地盘」**。这不是 Event 的 API 技巧，而是一个权限与心智模型的匹配问题：用户的 CRD 配错了，就该在用户能看到的地方报错。Event + Pod `involvedObject` 恰好满足这个约束。
2. **status 页面的教训值得复用**。自建界面看起来更「可控」，但它增加了用户的学习成本与上下文切换；如果目标用户 90% 的时间都在 `kubectl` 里，那么答案就应该在 `kubectl` 里。
3. **`Count` 字段是被低估的排障信号**。示例输出里 `Count=24` 说明这个错误已经重复触发了 24 次，用户据此能判断「是持续性问题还是一次性手误」，这是静态错误消息给不了的信息。
4. **代价是 Event 的时效性**。默认 1 小时的 TTL 意味着用户如果第二天才来看，事件已经消失；所以 Box 的方案针对的是「部署当场就发现问题」的场景，长期审计仍需日志或独立的错误上报。
5. **代码量极小，但前提是对象关系清楚**。整套实现就是一个 `EventRecorder` 加一次 `reference.GetReference`，真正的设计工作量在于决定「谁触发、挂到哪个对象、用什么 reason 字符串」，后者直接决定了用户在 `kubectl describe` 里读到的是什么。
