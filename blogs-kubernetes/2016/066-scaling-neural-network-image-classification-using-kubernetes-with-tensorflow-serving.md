# 用 Kubernetes 与 TensorFlow Serving 扩展神经网络图像分类

> 原文标题：Scaling neural network image classification using Kubernetes with TensorFlow Serving
> 原文链接：https://kubernetes.io/blog/2016/03/scaling-neural-network-image-classification-using-kubernetes-with-tensorflow-serving/
> 发布日期：2016-03-23
> 原文作者：Fangwei Li（Google）

---

## 核心要点

- 推理是重活：Inception-v3 有 **2700 万+ 参数**，每次推理要跑 **57 亿次浮点运算**，单实例很难扛住并发。
- 解法是把「模型 + TensorFlow Serving gRPC 服务端」打成同一个 Docker 镜像，每个 Pod 跑一份，靠副本数线性扩展推理能力。
- Kubernetes 在这里承担两件事：用 External Load Balancer 把请求分发到各 Pod，用 Replication Controller 按需调整副本数。
- 模型不是代码而是**一组文件**（图结构、权重、assets），因此更新模型等同于换镜像/换文件，与扩缩容互不干扰。
- 整条链路是「训练 → 导出 → 镜像化 → 多副本部署 → 负载均衡」，官方提供了逐步教程可以照做。

## 导读

这篇文章解决的是一个非常具体的工程问题：训练好的模型怎么接住真实流量。作者没有停在「用 Kubernetes 跑容器」这种泛泛之谈，而是先把推理的成本量化（2700 万参数、57 亿次浮点运算），再说明为什么必须水平扩展，最后给出「镜像自包含 + 副本伸缩 + 外部负载均衡」这套当时的标准做法。读完你能理解为什么 serving 系统会把模型当作数据而非代码打包，也能看懂在没有 GPU 调度、没有 KServe 的年代，人们是怎么用最朴素的 Deployment 语义把推理服务撑起来的。

---

2011 年，Google 开发了一套内部深度学习基础设施 [DistBelief](http://research.google.com/pubs/pub40565.html)，它让 Googler 们可以构建越来越大的[神经网络](https://en.wikipedia.org/wiki/Artificial_neural_network)，并把训练扩展到数千个核上。去年年底，Google [推出了 TensorFlow](http://googleresearch.blogspot.com/2015/11/tensorflow-googles-latest-machine_9.html)，这是它的第二代机器学习系统。TensorFlow 通用、灵活、可移植、易用，而且最重要的是，它是在开源社区中开发的。

![](https://4.bp.blogspot.com/-PDRpnk823Ps/VvHJH3vIyKI/AAAAAAAAA4g/adIWZPfa2W4ObtIaWNbhpl8UyIwk9R7xg/s1600/tensorflowserving-4.png)

把机器学习引入产品的过程包括：在你的数据集上创建并训练一个模型，然后把模型推到生产环境去服务请求。这篇博文会展示如何把 [Kubernetes](http://kubernetes.io/) 与 [TensorFlow Serving](http://googleresearch.blogspot.com/2016/02/running-your-models-in-production-with.html)（一个高性能、开源的机器学习模型服务系统）结合使用，以满足应用的扩展需求。

我们以图像分类为[例](https://tensorflow.github.io/serving/serving_inception)。假设你的应用需要能在一组类别中正确识别一张图片。例如给定下面这张可爱的小狗图片，你的系统应当把它归类为寻回犬（retriever）。

| ![](https://3.bp.blogspot.com/-rUuOetJfoLc/VvHJHgDYusI/AAAAAAAAA4c/qO9xhVk4iH8EhrSqt3eZbqNGVQXH5fmCg/s1600/tensorflowserving-2.png) |
| 图片来自 [Wikipedia](https://commons.wikimedia.org/wiki/File:Golde33443.jpg) |

你可以用基于 [ImageNet 数据集](http://www.image-net.org/)训练的 [Inception-v3 模型](http://googleresearch.blogspot.com/2016/03/train-your-own-image-classifier-with.html)在 TensorFlow 中实现图像分类。该数据集包含图像及其标签，使 TensorFlow 学习器能够训练出一个可被你生产环境中的应用使用的模型。

![](https://4.bp.blogspot.com/-oaJYNPqiqIc/VvHJH2Z19cI/AAAAAAAAA4k/xq8m0kqRIOUewTZLDvzjPh6YLHG4MxdSQ/s1600/tensorflowserving-1.png)

一旦模型训练完成并[导出](https://github.com/tensorflow/serving/blob/master/tensorflow_serving/session_bundle/exporter.py)，[TensorFlow Serving](https://tensorflow.github.io/serving/) 就用它来执行推理——即基于客户端提交的新数据做预测。在我们的例子里，客户端通过 [gRPC](http://www.grpc.io/)（Google 的高性能开源 RPC 框架）提交图像分类请求。

> 💡 **译注**：为什么 serving 要用 gRPC 而不是 REST？推理请求和响应里都塞着大块的张量数据（一张图预处理后就是几十万个 float），JSON 序列化/反序列化的开销和体积会直接压到延迟上；gRPC 走 HTTP/2 + protobuf，二进制定长、支持多路复用，更适合这种高吞吐低延迟的数值传输场景。

![](https://4.bp.blogspot.com/-g2S3V47h7BY/VvHJIkBlTiI/AAAAAAAAA4o/wISpFzB6kvIZxJHlnmM7-XYzZYl1YFfDA/s1600/tensorflowserving-5.png)

推理可能非常消耗资源。我们的服务端为处理收到的每一个分类请求，都会执行下面这张 TensorFlow 图。Inception-v3 模型有超过 2700 万个参数，每次推理要执行 57 亿次浮点运算。

| ![](https://2.bp.blogspot.com/-Gcb6gxzqDkE/VvHJHE7yD3I/AAAAAAAAA4Y/4EZD83OV_8goqodV2pcaQKYeinokf9UuA/s1600/tensorflowserving-3.png) |
| Inception-v3 的结构示意图 |

幸运的是，这正是 Kubernetes 能帮上忙的地方。Kubernetes 通过它的 [External Load Balancer](https://kubernetes.io/docs/user-guide/load-balancer/) 把推理请求的处理分发到整个集群。集群里的每个 [pod](https://kubernetes.io/docs/user-guide/pods/) 都包含一个 [TensorFlow Serving Docker 镜像](https://tensorflow.github.io/serving/docker)，里面有基于 TensorFlow Serving 的 gRPC 服务端和一个训练好的 Inception-v3 模型。模型被表示为一[组文件](https://github.com/tensorflow/serving/blob/master/tensorflow_serving/session_bundle/README.md)，描述 TensorFlow 图的结构、模型权重、assets 等。由于所有东西都被整齐地打包在一起，我们可以用 [Kubernetes Replication Controller](https://kubernetes.io/docs/user-guide/replication-controller/operations/) 动态调整副本 Pod 的数量，以跟上服务需求。

下图示意一次分类请求的完整路径：

![客户端只认识一个稳定的入口；Kubernetes 用 External Load Balancer 把 gRPC 请求分到各个副本 Pod，每个 Pod 内是同一个自包含镜像（TensorFlow Serving gRPC 服务端加 Inception-v3 模型文件），扩缩容只改副本数、不动镜像。](/images/posts/kubernetes/066-scaling-neural-network-image-classification-using-kubernetes-with-tensorflow-serving/01-flow.svg)

为了让你自己动手试试，我们写了一份[分步教程](https://tensorflow.github.io/serving/serving_inception)，其中展示了如何创建用于提供 Inception-v3 图像分类模型的 TensorFlow Serving Docker 容器、配置一个 Kubernetes 集群，并对其发起分类请求。我们希望这能让你更容易地把机器学习集成到自己的应用中，并用 Kubernetes 扩展它！想进一步了解 TensorFlow Serving，请看 [tensorflow.github.io/serving](http://tensorflow.github.io/serving)。

## 总结

- 推理服务的扩展单元是「镜像 + 副本数」：把模型文件和服务端打进同一个镜像，扩缩容就退化成改副本数这一件事。
- 把模型当作一组文件而非代码，意味着模型更新可以走镜像或存储层的替换，不必改服务端逻辑——这是后来所有模型服务系统的共同前提。
- 文中用 External Load Balancer 承接入口，是因为当时的 Service 还没有今天这么丰富的 Ingress 生态；现在同样的结构通常由 Service + Ingress 或 Gateway 表达，但「一个稳定入口 + 后端多副本」的原理没变。
- 57 亿次浮点运算这个量级提醒我们：CPU 推理的成本主要在算力而不在网络，因此副本数要按算力而非连接数来估。
