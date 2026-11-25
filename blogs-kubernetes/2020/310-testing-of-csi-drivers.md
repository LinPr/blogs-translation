# CSI driver 的测试

> 原文标题：Testing of CSI drivers
> 原文链接：https://kubernetes.io/blog/2020/01/08/testing-of-csi-drivers/
> 发布日期：2020-01-08

---

## 核心要点

- 开发 CSI driver 时，有两条**成本差异极大**的测试路径：只跑现成测试用 `csi-sanity`，要同时写自定义用例才需要 `e2e.test`。
- `csi-sanity`（csi-test **v3.0.0** 起可直接 `go get` 安装）完全不依赖 Kubernetes，通过 Unix socket 或 TCP 连到 driver，一套完整 Ginkgo 套件共 **72 个 spec**。
- `e2e.test` 通过 Kubernetes API 模拟真实用户操作，测试外部 CSI driver 的能力自 **Kubernetes 1.14.0** 加入，用 YAML 描述 driver 的能力矩阵。
- 两个坑值得记住：**`e2e.test` 与 Kubernetes 版本必须配对**（`[Feature: xyz]` 标签与 API 都会随版本变化），以及 YAML 解析器**不会对未知字段报警**，字段写错测试会静默少跑。
- 一条历史兼容性问题：Kubernetes 曾把 CSI 的 `target_path` 也创建出来（issue #75535），所以想让 driver 同时兼容 Kubernetes，就必须容忍目标目录已存在。
- 并行跑测试要靠 `ginkgo -p`，但 alpha 特性、`[Disruptive]`、`[Serial]` 三类必须单独串行跑。

## 导读

这篇文章是给 CSI driver 作者的一份实操手册，回答的是「我不重写测试，怎样才能把已有的测试用起来」。作者开门见山区分了两种目标：如果需要加自定义 E2E 用例，就走之前那篇 end-to-end 测试文章的路子，代价是要搭和维护一整套测试环境；如果只是想验证「我的 driver 是否符合规范」，那么 `csi-sanity` 就够了。接下来是两段可以照着抄的命令行：sanity 部分讲清 endpoint 参数、目录由谁创建、以及为什么 driver 常常必须以 root 运行；e2e 部分讲清测试 tarball 的隐藏 URL、driver 描述文件的字段含义，以及并行与串行测试怎么分组。文末还邀请你在测试本身有问题时提 issue——这也是这篇文章最实用的部分之一。

---

在开发[容器存储接口（CSI）driver](https://kubernetes-csi.github.io/docs/) 时，尽可能复用已有的工作是很有价值的。这既包括源代码（例如[示例 CSI hostpath driver](https://github.com/kubernetes-csi/csi-driver-host-path/)），也包括已有的测试。除了节省时间，使用别人写的测试还有一个好处：它能指出规范中那些你原本可能会忽略的方面。

之前一篇关于[端到端测试](https://kubernetes.io/blog/2019/03/22/kubernetes-end-to-end-testing-for-everyone/)的博文已经展示了如何用 [Kubernetes 存储测试](https://github.com/kubernetes/kubernetes/tree/master/test/e2e/storage/testsuites)来测试第三方 CSI driver。当你还打算加入自定义 E2E 测试时，那种方式是有意义的，但它需要相当多的精力来搭建和维护测试套件。

如果目标只是运行已有的测试，那么还有更简单的办法。本文介绍这些办法。

## Sanity 测试

[csi-test sanity](https://github.com/kubernetes-csi/csi-test/tree/master/pkg/sanity) 通过以各种方式调用 gRPC 方法并检查结果是否符合要求，来确保某个 CSI driver 符合 CSI 规范。尽管它目前托管在 Kubernetes-CSI 组织下，它其实完全独立于 Kubernetes。测试通过 driver 的 Unix domain socket 连接到正在运行的 CSI driver，因此虽然测试是用 Go 写的，driver 本身可以用任何语言实现。

主要的 [README](https://github.com/kubernetes-csi/csi-test/blob/master/pkg/sanity/README.md) 说明了如何把这些测试引入已有的 Go 测试套件。更简单的替代方案是直接调用 [csi-sanity](https://github.com/kubernetes-csi/csi-test/tree/master/cmd/csi-sanity) 命令。

### 安装

从 csi-test v3.0.0 开始，你可以用 `go get github.com/kubernetes-csi/csi-test/cmd/csi-sanity` 构建 `csi-sanity` 命令，编译出的二进制会出现在 `$GOPATH/bin/csi-sanity`。

`go get` 总是构建 master 分支上的最新修订。要构建某个发布版本，请[获取源码](https://github.com/kubernetes-csi/csi-test/releases)并运行 `make -C cmd/csi-sanity`。这会产出 `cmd/csi-sanity/csi-sanity`。

### 用法

`csi-sanity` 二进制是一个完整的 [Ginkgo 测试套件](http://onsi.github.io/ginkgo/)，因此具备常见的 `-ginkgo` 命令行 flag。特别是可以用 `-ginkgo.focus` 与 `-ginkgo.skip` 来选择运行哪些测试、不运行哪些测试。

测试运行期间，`csi-sanity` 会按 CSI 规范的要求创建 staging 目录与 target 目录，并扮演容器编排系统（container orchestrator，CO）的角色，通过 gRPC 调用 CSI driver。driver 必须在调用 `csi-sanity` 之前启动。尽管测试目前只检查 gRPC 返回码，但这一点未来可能会变，因此 driver 真的应该执行调用所要求的变更，比如挂载文件系统。这可能意味着 driver 得以 root 身份运行。

调用 `csi-sanity` 时至少必须通过 `-csi.endpoint` 参数指定一个 [gRPC endpoint](https://github.com/grpc/grpc/blob/master/doc/naming.md)，既可以是 Unix domain socket 的绝对路径（`unix:/tmp/csi.sock`），也可以是主机名加端口（`dns:///my-machine:9000`）用于 TCP。`csi-sanity` 随后会把该 endpoint 同时用于 node 操作与 controller 操作。控制器操作可以用 `-csi.controllerendpoint` 指定单独的 endpoint。目录默认创建在 `/tmp` 下，可以通过 `-csi.mountdir` 与 `-csi.stagingdir` 修改。

有些 driver 的部署方式无法保证所有东西都跑在同一台主机上。这种情况下就必须用自定义脚本处理目录：登录到 CSI node controller 运行的那台主机，在那里创建或删除目录。

例如，在 CI 测试中，[CSI hostpath 示例 driver](https://github.com/kubernetes-csi/csi-driver-host-path) 会先部署到真实的 Kubernetes 集群，然后 `csi-sanity` 通过 [`socat`](https://github.com/kubernetes-csi/csi-driver-host-path/blob/v1.2.0/deploy/kubernetes-1.16/hostpath/csi-hostpath-testing.yaml) 提供的端口转发连上去。[脚本](https://github.com/kubernetes-csi/csi-driver-host-path/blob/v1.2.0/release-tools/prow.sh#L808-L859)则用来创建与删除目录。

下面演示如何用 CSI hostpath driver 的 v1.2.0 发布版复现这一过程：

```
$ cd csi-driver-host-path
$ git describe --tags HEAD
v1.2.0
$ kubectl get nodes
NAME        STATUS   ROLES    AGE   VERSION
127.0.0.1   Ready    <none>   42m   v1.16.0

$ deploy/kubernetes-1.16/deploy-hostpath.sh 
applying RBAC rules
kubectl apply -f https://raw.githubusercontent.com/kubernetes-csi/external-provisioner/v1.4.0/deploy/kubernetes/rbac.yaml
...
deploying hostpath components
   deploy/kubernetes-1.16/hostpath/csi-hostpath-attacher.yaml
        using           image: quay.io/k8scsi/csi-attacher:v2.0.0
service/csi-hostpath-attacher created
statefulset.apps/csi-hostpath-attacher created
   deploy/kubernetes-1.16/hostpath/csi-hostpath-driverinfo.yaml
csidriver.storage.k8s.io/hostpath.csi.k8s.io created
   deploy/kubernetes-1.16/hostpath/csi-hostpath-plugin.yaml
        using           image: quay.io/k8scsi/csi-node-driver-registrar:v1.2.0
        using           image: quay.io/k8scsi/hostpathplugin:v1.2.0
        using           image: quay.io/k8scsi/livenessprobe:v1.1.0
...
service/hostpath-service created
statefulset.apps/csi-hostpath-socat created
07:38:46 waiting for hostpath deployment to complete, attempt #0
deploying snapshotclass
volumesnapshotclass.snapshot.storage.k8s.io/csi-hostpath-snapclass created

$ cat >mkdir_in_pod.sh <<EOF
#!/bin/sh
kubectl exec csi-hostpathplugin-0 -c hostpath -- mktemp -d /tmp/csi-sanity.XXXXXX
EOF

$ cat >rmdir_in_pod.sh <<EOF
#!/bin/sh
kubectl exec csi-hostpathplugin-0 -c hostpath -- rmdir "\$@"
EOF

$ chmod u+x *_in_pod.sh
$ csi-sanity -ginkgo.v \
             -csi.endpoint dns:///127.0.0.1:$(kubectl get "services/hostpath-service" -o "jsonpath={..nodePort}") \
             -csi.createstagingpathcmd ./mkdir_in_pod.sh \
             -csi.createmountpathcmd ./mkdir_in_pod.sh \
             -csi.removestagingpathcmd ./rmdir_in_pod.sh \
             -csi.removemountpathcmd ./rmdir_in_pod.sh

Running Suite: CSI Driver Test Suite
====================================
Random Seed: 1570540138
Will run 72 of 72 specs
...
Controller Service [Controller Server] ControllerGetCapabilities 
  should return appropriate capabilities
  /nvme/gopath/src/github.com/kubernetes-csi/csi-test/pkg/sanity/controller.go:111
STEP: connecting to CSI driver
STEP: creating mount and staging directories
STEP: checking successful response
•
------------------------------
Controller Service [Controller Server] GetCapacity 
  should return capacity (no optional values added)
  /nvme/gopath/src/github.com/kubernetes-csi/csi-test/pkg/sanity/controller.go:149
STEP: reusing connection to CSI driver at dns:///127.0.0.1:30056
STEP: creating mount and staging directories
...
Ran 53 of 72 Specs in 148.206 seconds
SUCCESS! -- 53 Passed | 0 Failed | 0 Pending | 19 Skipped
PASS
```

几点说明：

- 这些测试的源码在 [`pkg/sanity` 包](https://github.com/kubernetes-csi/csi-test/tree/master/pkg/sanity)中。
- 如何确定节点的外部 IP 地址取决于集群。本例中的集群是用 `hack/local-up-cluster.sh` 起起来的，因此运行在本机（`127.0.0.1`）。它使用一个由 Kubernetes 分配的端口，即上面通过 `kubectl get "services/hostpath-service"` 获得的端口。Kubernetes-CSI 的 CI 使用 [kind](https://kind.sigs.k8s.io/docs/user/quick-start/)，在那里可以用[一条 Docker 命令](https://github.com/kubernetes-csi/csi-driver-host-path/blob/3488dc7f994e33485629b86b69a6f34ebb7ef2d9/release-tools/prow.sh#L850)达到同样效果。
- 创建脚本必须打印最终目录。为每个测试用例使用唯一目录的好处是：如果某个测试用例出了问题，其他用例仍然从干净状态开始。
- 「staging 目录」，即 CSI 规范中的 `NodePublishVolumeRequest.target_path`，必须由 CSI driver 创建与删除，而父目录由 CO 负责。`csi-sanity` 的处理方式是先创建一个目录，然后把该目录路径末尾加上 `/target` 交给 CSI driver。Kubernetes [在这件事上搞错了](https://github.com/kubernetes/kubernetes/issues/75535)，它会创建实际的 `target_path` 目录，所以想让 driver 能配合 Kubernetes 工作，目前就必须宽容一些，在该目录已存在时不能失败。
- 「mount 目录」对应 `NodeStageVolumeRequest.staging_target_path`，它确实是由 CO（即 `csi-sanity`）创建的。

下图对比这两条测试路径的差别：

{{< figure src="/images/posts/kubernetes/310-testing-of-csi-drivers/01-sanity-vs-e2e.svg"
    caption="csi-sanity 绕过 Kubernetes 直接对 driver 发 gRPC 调用；e2e.test 从 PVC 等普通用户 API 出发，经过 apiserver、kubelet 再到 driver。" >}}

## 端到端测试

与 `csi-sanity` 不同，端到端测试通过 Kubernetes API 与 CSI driver 交互，也就是说它模拟的是普通用户的操作，例如创建 PersistentVolumeClaim。对外部 CSI driver 的测试支持在 Kubernetes 1.14.0 中[加入](https://github.com/kubernetes/kubernetes/commit/6644db9914379a4a7b3d3487b41b2010f226e4dc#diff-5b2d9461c960bc9b146c4ab3d77bcaa5)。

### 安装

每个 Kubernetes 发布版都会发布一个测试 tar 归档。它不会列在发布说明里（例如 [1.16](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG-1.16.md#downloads-for-v1161) 的那些），所以你只能自己知道完整 URL 是 `https://dl.k8s.io/<version>/kubernetes-test-linux-amd64.tar.gz`（比如 [v1.16.0](https://dl.k8s.io/v1.16.0/kubernetes-test-linux-amd64.tar.gz)）。

这些归档包含一个用于 Linux x86-64 的 `e2e.test` 二进制。其他平台的归档也可用，见[这份 KEP](https://github.com/kubernetes/enhancements/blob/master/keps/sig-testing/20190118-breaking-apart-the-kubernetes-test-tarball.md#proposal)。`e2e.test` 二进制是完全自包含的，因此可以这样「安装」它和 [`ginkgo` 测试运行器](https://onsi.github.io/ginkgo/)：

```
curl --location https://dl.k8s.io/v1.16.0/kubernetes-test-linux-amd64.tar.gz | \
  tar --strip-components=3 -zxf - kubernetes/test/bin/e2e.test kubernetes/test/bin/ginkgo
```

每个 `e2e.test` 二进制都包含与对应发布版可用特性相匹配的测试。特别是 `[Feature: xyz]` 标签会在不同发布版之间变化：它们把 alpha 特性的测试与非 alpha 特性的测试区分开来。此外，旧发布版的测试可能依赖在更新 Kubernetes 版本中已被移除的 API。为避免麻烦，最好直接使用与你要测试的 Kubernetes 发布版相匹配的 `e2e.test` 二进制。

### 用法

并非 CSI driver 的所有特性都能通过 Kubernetes API 被发现。因此需要一个 YAML 或 JSON 格式的配置文件来描述待测试的 driver。该文件用于填充 [driverDefinition 结构](https://github.com/kubernetes/kubernetes/blob/v1.16.0/test/e2e/storage/external/external.go#L142-L211)及其内嵌的 [DriverInfo 结构](https://github.com/kubernetes/kubernetes/blob/v1.16.0/test/e2e/storage/testsuites/testdriver.go#L139-L185)。各字段的详细用法请参阅这两个结构。

一句提醒：测试往往只在设置了某些字段时才会运行，而文件解析器**不会对未知字段报警**，所以务必检查文件确实与这些结构匹配。

下面是一个测试 [`csi-driver-host-path`](https://github.com/kubernetes-csi/csi-driver-host-path) 的例子：

```
$ cat >test-driver.yaml <<EOF
StorageClass:
  FromName: true
SnapshotClass:
  FromName: true
DriverInfo:
  Name: hostpath.csi.k8s.io
  Capabilities:
    block: true
    controllerExpansion: true
    exec: true
    multipods: true
    persistence: true
    pvcDataSource: true
    snapshotDataSource: true
InlineVolumes:
- Attributes: {}
EOF
```

至少需要定义测试中要用的 storage class、driver 的名字，以及你想测试哪些能力。
和 `csi-sanity` 一样，driver 必须在测试之前就在集群里运行。实际的 `e2e.test` 调用则通过 `-storage.testdriver` 为该 driver 启用测试，并用 `-ginkgo.focus` 选择对应的存储测试：

```
$ ./e2e.test -ginkgo.v \
             -ginkgo.focus='External.Storage' \
             -storage.testdriver=test-driver.yaml
Oct  8 17:17:42.230: INFO: The --provider flag is not set. Continuing as if --provider=skeleton had been used.
I1008 17:17:42.230210  648569 e2e.go:92] Starting e2e run "90b9adb0-a3a2-435f-80e0-640742d56104" on Ginkgo node 1
Running Suite: Kubernetes e2e suite
===================================
Random Seed: 1570547861 - Will randomize all specs
Will run 163 of 5060 specs

Oct  8 17:17:42.237: INFO: >>> kubeConfig: /var/run/kubernetes/admin.kubeconfig
Oct  8 17:17:42.241: INFO: Waiting up to 30m0s for all (but 0) nodes to be schedulable
...
------------------------------
SSSSSSSSSSSSSSSSSSSS
------------------------------
External Storage [Driver: hostpath.csi.k8s.io] [Testpattern: Dynamic PV (filesystem volmode)] multiVolume [Slow] 
  should access to two volumes with different volume mode and retain data across pod recreation on the same node
  /workspace/anago-v1.16.0-rc.2.1+2bd9643cee5b3b/src/k8s.io/kubernetes/_output/dockerized/go/src/k8s.io/kubernetes/test/e2e/storage/testsuites/multivolume.go:191
[BeforeEach] [Testpattern: Dynamic PV (filesystem volmode)] multiVolume [Slow]
...
```

你可以用 `ginkgo` 并行运行某些类型的测试。alpha 特性测试，或按设计必须串行运行的测试，则需要单独运行：

```
$ ./ginkgo -p -v \
         -focus='External.Storage' \
         -skip='\[Feature:|\[Disruptive\]|\[Serial\]' \
         ./e2e.test \
         -- \
         -storage.testdriver=test-driver.yaml
$ ./ginkgo -v \
         -focus='External.Storage.*(\[Feature:|\[Disruptive\]|\[Serial\])' \
         ./e2e.test \
         -- \
         -storage.testdriver=test-driver.yaml
```

> 💡 **译注**：为什么这里必须把测试分成两批跑？`ginkgo -p` 会把 spec 分散到多个进程，而 `[Disruptive]` 类测试会重启组件或污染节点、`[Serial]` 类测试本身就不允许并发，`[Feature:*]` 则依赖默认关闭的能力门。把它们混进并行批次，结果不是误报失败就是给出无法复现的结论。所以标准做法是：并行跑「干净」的那一大批，再串行补跑这三类。判断自己的 driver 该跑多少 spec，也应以 `-focus='External.Storage'` 过滤后的数量为准，而不是 5060 这个全量数字。

## 参与进来

Kubernetes 存储测试与 sanity 测试都意在适用于任意 CSI driver。但测试有时会基于额外假设，而你的 driver 虽然符合 CSI 规范却通不过测试。如果遇到这种情况，请提 issue（链接如下）。

这些是开源项目，依赖使用者的帮助，因此一旦某个问题被确认，针对它的 pull request 会非常受欢迎。

写新测试也是一样。下面这些 issue tracker 搜索会筛出被专门标记为「需要有人帮忙」的 issue：

- [csi-test](https://github.com/kubernetes-csi/csi-test/issues?q=is%3Aissue+is%3Aopen+label%3A%22help+wanted%22)
- [Kubernetes](https://github.com/kubernetes/kubernetes/issues?utf8=%E2%9C%93&q=is%3Aopen+is%3Aissue+label%3A%22help+wanted%22+label%3Asig%2Fstorage+)

祝测试愉快！愿你发现的问题既少又容易修。

---

## 总结

- **先按目标选路径**：只验证规范一致性就用 `csi-sanity`，它连集群都不需要；要覆盖「用户创建 PVC 到卷真正可用」的完整链路，才值得上 `e2e.test` 并付出维护测试环境的成本。
- **`csi-sanity` 的隐形成本在于目录**：driver 必须真实执行 mount，因此常常需要 root；跨主机部署时还得用 `-csi.create*pathcmd` 之类的钩子让脚本在正确的主机上建目录。
- **`e2e.test` 的隐形成本在于配置**：能力矩阵写错不会报错，只会安静地少跑测试；版本不配对则会因为 `[Feature:*]` 标签与 API 变更而失败。这两点都要靠人盯着。
- **Kubernetes 的历史 bug 会变成 driver 的兼容性负担**：`target_path` 被 Kubernetes 提前创建（issue #75535），所以 driver 必须在目标目录已存在时不报错——这类「对方不合规但你必须兼容」的情况，是 CSI 生态里的常态。
- **并行是分组问题，不是加个 `-p` 就完事**：`[Feature:]`、`[Disruptive]`、`[Serial]` 三类必须拆出来单独跑，否则结果不可信。
- **通不过测试不等于 driver 有问题**：测试本身可能带着额外假设，这时应该提 issue 而不是改 driver 去迁就错误断言。
