# Kubernetes 发布：0.15.0

> 原文标题：Kubernetes Release: 0.15.0
> 原文链接：https://kubernetes.io/blog/2015/04/kubernetes-release-0150/
> 发布日期：2015-04-00

---

## 核心要点

- v0.15.0 启用 v1beta3 并将其设为默认 API 版本，同时新增多端口 Service 支持。
- 新增 controller framework 与 DeltaFIFO，这是后来所有控制器（含 Deployment 控制器）的实现骨架。
- kubelet 开始监听安全的 HTTPS 端口，apiserver 支持客户端证书认证并限制并发请求数。
- scheduler 引入 Balanced Resource Allocation（BRA）作为 PriorityFunction，并开始上报延迟指标。
- master 组件开始容器化：etcd 2.0.5 与 nginx 都以 Pod/容器形式跑在 master 上，并开始为 master 组件构建 Docker 镜像。
- 新增 iSCSI、GlusterFS、AWS EBS 三种卷插件；kube-proxy 修复了 service 公网 IP 变更后不更新 iptables 规则的问题。

## 导读

本文原文发表于 2015 年，已超过一年，内容可能已过时。请在阅读时确认页面信息是否仍然正确。

---

# Kubernetes 发布：0.15.0

2015 年 4 月 16 日，星期四

版本说明：

- 启用 v1beta3 API 并将其设为默认 API 版本（[#6098](https://github.com/kubernetes/kubernetes/pull/6098 "Enabling v1beta3 api version by default in master")）
- 新增多端口 Service（[#6182](https://github.com/kubernetes/kubernetes/pull/6182 "Implement multi-port Services")）
  - 新的入门指南
  - 多节点本地启动指南（[#6505](https://github.com/kubernetes/kubernetes/pull/6505 "Docker multi-node")）
  - Google Cloud Platform 上的 Mesos（[#5442](https://github.com/kubernetes/kubernetes/pull/5442 "Getting started guide for Mesos on Google Cloud Platform")）
  - Ansible 安装说明（[#6237](https://github.com/kubernetes/kubernetes/pull/6237 "example ansible setup repo")）
- 新增控制器框架（[#5270](https://github.com/kubernetes/kubernetes/pull/5270 "Controller framework")、[#5473](https://github.com/kubernetes/kubernetes/pull/5473 "Add DeltaFIFO (a controller framework piece)")）
- kubelet 现在监听安全的 HTTPS 端口（[#6380](https://github.com/kubernetes/kubernetes/pull/6380 "Configure the kubelet to use HTTPS (take 2)")）
- 让 kubectl 的错误信息更友好（[#6338](https://github.com/kubernetes/kubernetes/pull/6338 "Return a typed error for config validation, and make errors simple")）
- apiserver 现在支持客户端证书认证（[#6190](https://github.com/kubernetes/kubernetes/pull/6190 "Add client cert authentication")）
- apiserver 现在限制其处理的并发请求数（[#6207](https://github.com/kubernetes/kubernetes/pull/6207 "Add a limit to the number of in-flight requests that a server processes.")）
- 为 Pod 删除操作加入限流（[#6355](https://github.com/kubernetes/kubernetes/pull/6355 "Added rate limiting to pod deleting")）
- 在 scheduler 包中把 Balanced Resource Allocation 算法实现为 PriorityFunction（[#6150](https://github.com/kubernetes/kubernetes/pull/6150 "Implement Balanced Resource Allocation (BRA) algorithm as a PriorityFunction in scheduler package.")）
- 支持从 master 收集日志（[#6396](https://github.com/kubernetes/kubernetes/pull/6396 "Enable log collection from master.")）
- 新增用于拉取 Pod 日志的 API endpoint（[#6497](https://github.com/kubernetes/kubernetes/pull/6497 "Pod log subresource")）
- 为 scheduler 新增延迟指标（[#6368](https://github.com/kubernetes/kubernetes/pull/6368 "Add basic latency metrics to scheduler.")）
- 为 REST client 新增延迟指标（[#6409](https://github.com/kubernetes/kubernetes/pull/6409 "Add latency metrics to REST client")）
- etcd 现在以 Pod 形式运行在 master 上（[#6221](https://github.com/kubernetes/kubernetes/pull/6221 "Run etcd 2.0.5 in a pod")）
- nginx 现在以容器形式运行在 master 上（[#6334](https://github.com/kubernetes/kubernetes/pull/6334 "Add an nginx docker image for use on the master.")）
- 开始为 master 组件创建 Docker 镜像（[#6326](https://github.com/kubernetes/kubernetes/pull/6326 "Create Docker images for master components ")）
- 更新 GCE provider 以适配 gcloud 0.9.54（[#6270](https://github.com/kubernetes/kubernetes/pull/6270 "Updates for gcloud 0.9.54")）
- 更新 AWS provider，修复 Region 与 Zone 的语义问题（[#6011](https://github.com/kubernetes/kubernetes/pull/6011 "Fix AWS region vs zone")）
- 镜像 GC 失败时记录事件（[#6091](https://github.com/kubernetes/kubernetes/pull/6091 "Record event when image GC fails.")）
- 为 kubernetes client 加入 QPS 限流器（[#6203](https://github.com/kubernetes/kubernetes/pull/6203 "Add a QPS limiter to the kubernetes client.")）
- 缩短 `make release` 的执行时间（[#6196](https://github.com/kubernetes/kubernetes/pull/6196 "Parallelize architectures in both the building and packaging phases of `make release`")）
- 新增卷支持
  - 新增 iscsi 卷插件（[#5506](https://github.com/kubernetes/kubernetes/pull/5506 "add iscsi volume plugin")）
  - 新增 glusterfs 卷插件（[#6174](https://github.com/kubernetes/kubernetes/pull/6174 "implement glusterfs volume plugin")）
  - AWS EBS 卷支持（[#5138](https://github.com/kubernetes/kubernetes/pull/5138 "AWS EBS volume support")）
- 将 heapster 版本更新到 v0.10.0（[#6331](https://github.com/kubernetes/kubernetes/pull/6331 "Update heapster version to v0.10.0")）
- 更新到 etcd 2.0.9（[#6544](https://github.com/kubernetes/kubernetes/pull/6544 "Build etcd image (version 2.0.9), and upgrade kubernetes cluster to the new version")）
- 将 Kibana 更新到 v1.2（[#6426](https://github.com/kubernetes/kubernetes/pull/6426 "Update Kibana to v1.2 which paramaterizes location of Elasticsearch")）
- Bug 修复
  - kube-proxy 现在会在 service 的公网 IP 变化时更新 iptables 规则（[#6123](https://github.com/kubernetes/kubernetes/pull/6123 "Fix bug in kube-proxy of not updating iptables rules if a service's public IPs change")）
  - 如果 kube-addons 首次创建失败则重试（[#6200](https://github.com/kubernetes/kubernetes/pull/6200 "Retry kube-addons creation if kube-addons creation fails.")）
  - 让 kube-proxy 在文件描述符耗尽时更从容（[#6727](https://github.com/kubernetes/kubernetes/pull/6727 "pkg/proxy: panic if run out of fd")）

下载请访问 <https://github.com/GoogleCloudPlatform/kubernetes/releases/tag/v0.15.0>

> 💡 **译注**：Controller framework 与 DeltaFIFO 的引入是这一版最重要的架构变化。DeltaFIFO 是一个记录“对象发生了哪些变化”（Added / Updated / Deleted / Sync）的队列，配合 Reflector（list-watch）与 Indexer（本地缓存）构成 informer 三件套，是今天所有 controller 的实现基础。同一时期加进来的 Heapster 则是 Metrics Server 的前身。

下图示意这一版引入的 informer 骨架如何驱动控制器：

```
   kube-apiserver                              控制器进程
  ┌──────────────┐
  │  list/watch  │◀─────────── watch 长连接 ──────────┐
  └──────┬───────┘                                    │
         │ 事件流                                     │
         ▼                                            │
  ┌────────────────────┐    ┌────────────────┐    ┌───┴──────────┐
  │ Reflector          │───▶│ DeltaFIFO      │───▶│  Indexer     │
  │ （list + watch）    │    │ Added/Updated/ │    │ （本地缓存）  │
  └────────────────────┘    │ Deleted/Sync   │    └──────────────┘
                            └───────┬────────┘
                                    │ 出队
                                    ▼
                            ┌────────────────┐
                            │  workqueue     │
                            └───────┬────────┘
                                    │
                                    ▼
                            ┌────────────────┐
                            │  reconcile     │──▶ 写 status / 调 API
                            │  （业务逻辑）   │
                            └────────────────┘
```

list-watch 保证不丢事件，本地缓存保证 reconcile 不用每次回源，workqueue 保证同一个对象不会并发处理——这套结构从 0.15.0 一直用到现在。

- [←上一篇](https://kubernetes.io/blog/2015/04/weekly-kubernetes-community-hangout_11/)
- [下一篇→](https://kubernetes.io/blog/2015/04/introducing-kubernetes-v1beta3/)

最后修改于 2026 年 1 月 3 日下午 2:37（PST）：[重新整理 2015 年博客内容（147a2ceb45）](https://github.com/kubernetes/website/commit/147a2ceb45a632c08658a21ed2c88bd077cf099c)

---

## 总结

**关键结论**

- v0.15.0 启用 v1beta3 并将其设为默认 API 版本，同时新增多端口 Service 支持
- 新增 controller framework 与 DeltaFIFO，这是后来所有控制器（含 Deployment 控制器）的实现骨架
- kubelet 开始监听安全的 HTTPS 端口，apiserver 支持客户端证书认证并限制并发请求数

*（本段由正文结构与核心要点自动整理。）*
