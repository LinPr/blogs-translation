# 用 Kubernetes 和 Docker 做简单的 leader election

> 原文标题：Simple leader election with Kubernetes and Docker
> 原文链接：https://kubernetes.io/blog/2016/01/simple-leader-election-with-kubernetes/
> 发布日期：2016-01-11

---

## 核心要点

- 不用引入 ZooKeeper、etcd、Consul 这类额外的一致性组件，直接用 Kubernetes 已有的 API 对象做 leader election。
- 关键靠两个原语：每个 API 对象的唯一 `ResourceVersion` 用来实现 compare-and-swap，`annotations` 用来存「谁是 leader」这个任意键值。
- 候选集合复用 Service 背后的 *Endpoints* 对象，而不是 *ReplicationController*，这样滚动更新期间仍然只有一个逻辑 leader。
- `leader-elector` 镜像以 sidecar 形式挂在 Pod 里，同 Pod 容器共享网络命名空间，业务代码访问 `http://localhost:4040` 即可拿到当前 leader 名字，不需要任何服务发现。
- 删掉 leader Pod 后，RC 会补一个新 Pod，选主在 30–40 秒内完成切换；这段时间主要消耗在 Pod 的 grace period 上。

## 导读

分布式应用为了可靠性和伸缩性通常会把同一个服务复制多份，但很多场景下必须指定其中一份做 leader，由它负责协调其余副本。本文回答的是「怎么在不引入 ZooKeeper/etcd/Consul 的前提下实现这件事」——答案是复用 Kubernetes API 对象本身：用 Endpoints 表示候选集合，用 `ResourceVersion` 做 CAS，用 annotation 记录胜者。文章给出了完整的 3 副本实操步骤、验证切换的方法，以及把选主逻辑做成 sidecar 供任意语言应用调用的方式。读完你能得到一个几十行代码就能自证的选主方案，并且知道它的延迟来自哪里。

---

#### 概述

Kubernetes 简化了集群上服务的部署和运维管理。但它同样简化了这些服务本身的开发。本文要展示的是，如何用 Kubernetes 在你的分布式应用里轻松完成 leader election。分布式应用为了可靠性和可伸缩性，通常会把某个服务的任务复制多份，但很多时候需要指定其中一个副本作为 leader，由它负责所有副本之间的协调。

Leader election 的典型流程是：先确定一组有资格成为 leader 的候选者，这些候选者一起竞争、各自宣称自己是 leader，其中一个胜出并成为 leader。选举赢下之后，leader 会持续「心跳」来续期自己的 leader 身份，其他候选者则周期性发起新的尝试。这样一来，当前 leader 因故失效时，新的 leader 能很快被识别出来。

实现 leader election，通常要么部署 ZooKeeper、etcd、Consul 之类的软件来做共识，要么自己实现一套共识算法。下面会看到，Kubernetes 让在应用里使用 leader election 这件事变得显著更简单。

#### 在 Kubernetes 中实现 leader election

Leader election 的第一个需求是「指定候选者集合」。Kubernetes 已经在用 *Endpoints* 来表示构成一个 Service 的、被复制的一组 Pod，所以我们就复用这个对象。（顺便说一句：你可能会以为我们会用 *ReplicationController*，但它绑定的是某个具体的二进制版本，而通常即使你正在做滚动更新，你也希望只有一个 leader。）

要完成 leader election，我们用了所有 Kubernetes API 对象都具备的两个属性：

- ResourceVersion——每个 API 对象都有唯一的 ResourceVersion，你可以用这些版本号对 Kubernetes 对象做 compare-and-swap
- Annotations——每个 API 对象都可以被标注任意键值对，供客户端使用

有了这些原语，使用 master election 的代码就相当直接了，可以[在这里](https://github.com/kubernetes/contrib/pull/353)找到。我们自己跑一遍：

```
$ kubectl run leader-elector --image=gcr.io/google_containers/leader-elector:0.4 --replicas=3 -- --election=example
```

这会创建一个带 3 个副本的 leader election 集合：

```
$ kubectl get pods
NAME                   READY     STATUS    RESTARTS   AGE
leader-elector-inmr1   1/1       Running   0          13s
leader-elector-qkq00   1/1       Running   0          13s
leader-elector-sgwcq   1/1       Running   0          13s
```

要查看哪个 Pod 被选为 leader，你可以看其中一个 Pod 的日志，把下面命令里的 Pod 名替换成你自己环境里的名字

```
${pod_name}, (e.g. leader-elector-inmr1 from the above)

$ kubectl logs -f ${name}
leader is (leader-pod-name)
```

……另一种方式，你也可以直接检查 endpoints 对象：

*上面 `kubectl run …` 命令里，'example' 就是候选集合的名字*

```
$ kubectl get endpoints example -o yaml
```

现在验证 leader election 是否真的生效：另开一个终端，运行：

```
$ kubectl delete pods (leader-pod-name)
```

这会删掉当前的 leader。由于这组 Pod 是由一个 replication controller 管理的，会有一个新 Pod 顶替被删掉的那个，从而保证复制集合的大小仍是三个。通过 leader election，这三个 Pod 中会有一个被选为新 leader，你应该会看到 leader 切换到了另一个 Pod 上。由于 Kubernetes 里的 Pod 在终止前有一个 *grace period*，这可能要花 30–40 秒。

leader election 容器还提供了一个简单的 webserver，可以监听任意地址（例如 http://localhost:4040）。你可以这样试：删掉现有的 leader election 组，新建一个，这次额外给 leader-elector 镜像传入 `--http=(host):(port)`。这会让集合里每个成员都通过 webhook 对外提供关于 leader 的信息。

```
# delete the old leader elector group
$ kubectl delete rc leader-elector

# create the new group, note the --http=localhost:4040 flag
$ kubectl run leader-elector --image=gcr.io/google_containers/leader-elector:0.4 --replicas=3 -- --election=example --http=0.0.0.0:4040

# create a proxy to your Kubernetes api server
$ kubectl proxy
```

然后你就可以访问：

http://localhost:8001/api/v1/proxy/namespaces/default/pods/(leader-pod-name):4040/

会看到：

```
{"name":"(name-of-leader-here)"}
```

#### 用 sidecar 做 leader election

好，这样确实可以在 HTTP 上做 leader election、并且查到 leader 是谁，但你怎么在自己的应用里用它？这就是 sidecar 概念的用武之地。在 Kubernetes 里，Pod 由一个或多个容器组成。很多情况下，这意味着你要给主应用加上若干 sidecar 容器，共同组成一个 Pod。（关于这个主题更详细的讨论见我早前的博客文章。）

leader election 容器可以作为一个 sidecar，供你自己的应用使用。Pod 中任何关心当前 master 是谁的容器，只要访问 http://localhost:4040，就会拿回一个简单 JSON 对象，里面包含当前 master 的名字。由于 Pod 内所有容器共享同一个网络命名空间，这里完全不需要服务发现！

举个例子，下面是一个简单的 Node.js 应用，它连接 leader election sidecar 并打印自己当前是否为 master。leader election sidecar 默认把自己标识设为 `hostname`。

```
var http = require('http');
// This will hold info about the current master
var master = {};

  // The web handler for our nodejs application
  var handleRequest = function(request, response) {
    response.writeHead(200);
    response.end("Master is " + master.name);
  };

  // A callback that is used for our outgoing client requests to the sidecar
  var cb = function(response) {
    var data = '';
    response.on('data', function(piece) { data = data + piece; });
    response.on('end', function() { master = JSON.parse(data); });
  };

  // Make an async request to the sidecar at http://localhost:4040
  var updateMaster = function() {
    var req = http.get({host: 'localhost', path: '/', port: 4040}, cb);
    req.on('error', function(e) { console.log('problem with request: ' + e.message); });
    req.end();
  };

  / / Set up regular updates
  updateMaster();
  setInterval(updateMaster, 5000);

  // set up the web server
  var www = http.createServer(handleRequest);
  www.listen(8080);
```

当然，只要一门语言支持 HTTP 和 JSON，你就能从任何语言里使用这个 sidecar。

{{< figure src="/images/posts/kubernetes/047-simple-leader-election-with-kubernetes/01-leader-election-loop.svg" caption="选主是一个闭环：候选者用 ResourceVersion 做 compare-and-swap 抢占 Endpoints 上的 annotation，赢家持续心跳续期，心跳中断后别的候选者改写 annotation 完成接管。" >}}

> 💡 **译注**：为什么偏偏要用 `ResourceVersion`？Kubernetes 的 API 没有给你锁，只给你「乐观并发」：`GET` 到对象时拿到一个版本号，`PUT` 时带上它，如果期间别人改过，apiserver 就返回 409 Conflict，这次写入失败。于是「读到当前 leader 不是我 / 版本号仍是我上次写的 / 那我就把自己写成 leader」这三步合起来，就构成了一次原子的抢占；失败的一方不用回滚，重新读一遍再试即可。这也是为什么候选者集合必须是集群里已经存在的对象——Kubernetes 只对已有对象做版本控制。

#### 结论

希望上面的内容已经说明，用 Kubernetes 为你的分布式应用构建 leader election 有多容易。后续篇章里我们还会展示 Kubernetes 如何让构建分布式系统变得更简单。在此期间，你可以去 [Google Container Engine](https://cloud.google.com/container-engine/) 或者 [kubernetes.io](http://kubernetes.io/) 上手 Kubernetes。

## 总结

- 选主的三个组成部分都能在集群里现成拿到：候选集合用 Service 的 Endpoints，互斥用 `ResourceVersion` 的 CAS，状态用 annotation 存放；不需要额外的共识系统。
- 选 Endpoints 而不是 ReplicationController 是有意为之：RC 绑定具体二进制版本，滚动更新期间会同时存在两个 RC，而 leader 必须全局唯一。
- 把选主逻辑放进 sidecar，业务容器只读 `http://localhost:4040` 即可；共享网络命名空间让「服务发现」这一步直接消失。
- 代价是切换有 30–40 秒的延迟，主要来自 Pod 终止前的 grace period 加上下一轮抢占的间隔；对延迟敏感的场景需要把这个数字估进故障预算里。
- 这个方案提供的是「尽力而为的单一 leader」，不是强一致租约：网络分区时可能出现两个自认为 leader 的 Pod，需要业务侧做幂等或双保险。
