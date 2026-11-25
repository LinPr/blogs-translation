# 发布 etcd v3.7.0

> 原文标题：Announcing etcd v3.7.0
> 原文链接：https://kubernetes.io/blog/2026/07/08/announcing-etcd-3.7/
> 发布日期：2026-07-08
> 原文作者：SIG Etcd Leads

---

## 核心要点

- etcd v3.7.0 正式发布，核心卖点是长期被要求的 **RangeStream**：大结果集按 chunk 流式返回，不再把整个响应缓冲起来，延迟与内存占用变得可预测。
- 新增 keys-only Range 优化：只从内存索引返回键名，不再从 bbolt 读出所有序列化值，只有按 value 排序（SortTarget=VALUE）时才例外。
- etcd 现在**完全从 v3store 启动**，摆脱了对遗留 v2 store 的依赖；但为了兼容仍会生成 v2 snapshot，`--snapshot-count` 保留到 v3.8 一并移除。
- protobuf 全面翻修：`github.com/golang/protobuf` 与 `github.com/gogo/protobuf` 换成 `google.golang.org/protobuf`，grpc-logging 迁到 grpc-middleware v2，CPU 占用也随之下降。
- 这是一个包含 breaking change 的版本：所有 `--experimental-*` flag 被移除，v2 discovery / v2 request / v2 client 相关包被删，容器镜像**只提供 multiarch**，升级前必须读 upgrade guide。

## 导读

etcd 是 Kubernetes 的事实标准 datastore，它的每次 minor release 都会顺着 Kubernetes 的版本节奏放大成整个集群的体验变化。v3.7 的两条主线很清楚：一条是性能——RangeStream 解决「大结果集把内存和延迟一起拖崩」的老问题，keys-only 与 lease 优化直接压 CPU；另一条是还债——彻底从 v3store 启动、清掉 gogo/protobuf、删掉实验性 flag 和 v2 包。代价是升级不再是无痛滚动。这篇官方公告值得按「我该不该升、升级会踩什么」的角度读一遍。

今天，SIG etcd 发布 [etcd v3.7.0](https://github.com/etcd-io/etcd/releases/tag/v3.7.0)——这款流行的分布式键值存储、也是 Kubernetes 核心组件的最新 minor 版本。v3.7 带来了长期被要求的 RangeStream 特性，还包含若干其他性能改进，移除了遗留 v2store 的最后残余，并完成了一次大规模的 protobuf 翻修。

你可以在这里下载 etcd v3.7.0：

- [源代码](https://github.com/etcd-io/etcd/archive/refs/tags/v3.7.0.tar.gz)
- [二进制文件](https://github.com/etcd-io/etcd/releases/tag/v3.7.0)
- [官方容器镜像](https://gcr.io/etcd-development/etcd)

此次发布还包含 etcd 两个核心依赖的新版本：[bbolt v1.5.0](https://github.com/etcd-io/bbolt/releases/tag/v1.5.0) 与 [raft v3.7.0](https://github.com/etcd-io/raft/releases/tag/v3.7.0)。

安装 etcd 的说明见[安装文档](https://etcd.io/docs/v3.7/install/)。完整改动列表见 [etcd v3.7 changelog](https://github.com/etcd-io/etcd/blob/main/CHANGELOG/CHANGELOG-3.7.md)。

衷心感谢所有让这次发布成为可能的贡献者！

## 主要特性

v3.7.0 中最重要的改动包括：

- [**RangeStream**](#rangestream)——以 chunk 为单位流式返回大结果集，而不是把整个响应缓冲起来。
- **keys-only range 请求**、**更快更可靠的 lease**，以及若干其他[**性能改进**](#性能改进)。
- etcd 现在[完全从 v3store 启动](#从-v3store-启动)，消除了对遗留 v2 store 的长期依赖。
- 完成了一次 [**protobuf 翻修**](#protobuf-翻修)，用受完整支持的库替换过时的 protobuf 库。
- etcd v3.7 附带 [bbolt v1.5.1](#bbolt-v151) 与 [raft v3.7.0](#raft-v370)。

## 特性

### RangeStream

在 etcd v3.6 及更早版本中，处理会返回大结果集的请求是件麻烦事。数据库会先把完整结果集缓冲好再发送，导致服务端与客户端的延迟和内存占用都不可预测。[RangeStream RPC](https://github.com/kubernetes/enhancements/tree/master/keps/sig-etcd/5966-etcd-range-stream) 让调用方以 chunk 为单位接收结果集，从而降低延迟，并让缓冲的内存占用更可预测。

如何在 [gRPC 调用](https://etcd.io/docs/v3.7/learning/api/#rangestream)中、以及[在 etcdctl 中](https://etcd.io/docs/v3.7/dev-guide/interacting_v3/#read-keys)使用 RangeStream，etcd 文档里都有说明。用户应当在自己的应用中试用。

在协同发布中，RangeStream 特性将通过开启 `EtcdRangeStream` feature gate，提供给运行即将到来的 Kubernetes v1.37 的用户。这种提前且有计划的采纳之所以可行，得益于 2023 年 etcd 与 Kubernetes 开发的合并。

{{< figure src="/images/posts/kubernetes/746-announcing-etcd-3.7/01-rangestream.svg" caption="RangeStream 前后的大结果集读取路径：v3.6 及更早由服务端把整个结果集缓冲完再一次性发送，客户端也要全量收下；v3.7 改成按 chunk 边读边发、客户端逐个消费，峰值内存从「结果集大小」降到「单个 chunk 大小」。" >}}

> 💡 **译注**：为什么「分块」比「一次发完」重要？etcd 的 Range 请求在服务端要从 bbolt 把匹配的 key-value 全读出来、序列化成一个巨大的 gRPC 响应，客户端还得一次性反序列化到内存。结果集一旦到百万级，服务端和客户端的内存峰值同时被这一个请求拉满，而这个请求本身还占着 gRPC 的并发额度——延迟抖动会扩散到同节点的其他请求。RangeStream 把这份内存压力切成可控的小块，代价是调用方必须按流式接口写代码。`EtcdRangeStream` 这个 feature gate 的存在也意味着：升级后行为不会自动改变，需要显式开启。

### 性能改进

v3.7 带来了多项具体性能改进，既针对 Kubernetes 控制平面，也针对其他使用场景。与 v3.6 相比，Kubernetes 用户应能看到 etcd 成员整体 CPU 占用显著下降。

#### keys-only range 优化

etcd v3.7.0 包含一项 keys-only Range 优化（[#21791: keys-only Range optimization](https://github.com/etcd-io/etcd/pull/21791)）。处理 keys_only 的 Range 请求或 `etcdctl get --keys-only` 时，etcd 只从内存索引读取，直接返回匹配的键名，而不再像以前那样从 bbolt 加载所有序列化的值。唯一仍需从 bbolt 加载的例外是：keys_only 的 Range 请求需要按 value 排序时（即 SortTarget 设为 VALUE）。

这减少了只需要键名的工作负载所产生的不必要后端读取与内存占用，让大型 keys-only range 请求更高效。

#### 更快、更可靠的 etcd lease

v3.7 改进了 lease 过期与续约：

- LeaseRevoke 请求现在被赋予更高优先级，以在过载期间保证 lease 及时过期（[#20492: stability enhancement during overload conditions](https://github.com/etcd-io/etcd/pull/20492)）。
- 新的 FastLeaseKeepAlive 特性通过跳过对 applied index 的等待，加快 lease 续约（[#20589: etcdserver: improve linearizable renew lease](https://github.com/etcd-io/etcd/pull/20589)）。

#### 更快的 find() 操作

etcd 3.7 通过让 find() 操作变快，提升了并发 watch 相同键时的性能（[#19768: adt: split interval tree by right endpoint on matched left endpoints](https://github.com/etcd-io/etcd/pull/19768)）。

### 其他特性

#### protobuf 翻修

v3.7 迁移并替换了多个过时的 protobuf 库，改用受完整支持的依赖。这包括把 `github.com/golang/protobuf` 与 `github.com/gogo/protobuf` 替换为受完整支持的 `google.golang.org/protobuf`（[#14533: Protobuf: cleanup both golang/protobuf and gogo/protobuf](https://github.com/etcd-io/etcd/issues/14533)），并把 grpc-logging 迁移到 grpc-middleware v2（[#20420: Migrate grpc-logging to grpc-middleware v2](https://github.com/etcd-io/etcd/pull/20420)）。

除了提升安全性与可维护性，这次重构还被证明能降低 etcd 组件的 CPU 占用。

这些改动预计不会直接影响通过官方二进制或容器镜像运行 etcd 的用户，但可能影响依赖 etcd Go modules 的用户，例如 client SDK，或 `api/`、`pkg/` 下的包。由于本次发布引入的 protobuf 及相关 API 变更，这些使用方可能需要更新代码或依赖。更详细的信息见 [API 变更跟踪 issue](https://github.com/etcd-io/website/issues/1162)。

#### Unix socket 支持

etcd 现在支持 Unix socket 端点（[#19760: Add Support for Unix Socket endpoints](https://github.com/etcd-io/etcd/pull/19760)），可以在不占用 TCP 端口的情况下做本地通信。由于这仅限于单成员集群，它主要面向开发、测试和边缘设备场景。

#### 从 v3store 启动

etcd v3.7 的主要改动之一是：服务端现在完全从 v3 store 启动（[#20187 Bootstrap etcdserver from v3store](https://github.com/etcd-io/etcd/issues/20187)），在启动过程中消除了对遗留 v2 store 的依赖。

这个里程碑是跨越多个版本（从 v3.4 到 v3.7）的长期努力的结果。它解决了长期存在的技术债，显著简化了启动流程，也为 etcd 未来的改进打下基础。

为保持向后兼容，etcd v3.7 仍会生成 v2 snapshot。因此 `--snapshot-count` flag 在 v3.7 中也被保留。这是对遗留 v2 store 的最后一项依赖，v2 snapshot 的生成与 `--snapshot-count` flag 都将在 v3.8 中移除。

#### etcdutl 超时

所有 etcdutl 命令现在都有了超时命令行参数（[#20708: etcdutl: enable timeout functionality for all commands](https://github.com/etcd-io/etcd/pull/20708)），因此离线工具命令在持有锁时不会无限阻塞。

#### 直接设置认证 token

Client v3 现在允许用户直接设置 JWT，在认证选项上提供了更多灵活性（[#16803: clientv3: allow setting JWT directly](https://github.com/etcd-io/etcd/pull/16803)、[#20747: clientv3: disable auth retry when token is set](https://github.com/etcd-io/etcd/pull/20747)），

#### 无需先认证即可获取 AuthStatus

客户端可以在不先尝试认证的情况下检查自己的 AuthStatus，省掉一些应用侧开销（[#20802: etcdserver: remove permission check on AuthStatus api](https://github.com/etcd-io/etcd/pull/20802)）。

#### 新的 watch 指标

v3.7 增加了可选的 watch send-loop 指标（[#21030: Instrument watchstream send loop](https://github.com/etcd-io/etcd/pull/21030)），让 watch 路径有更好的可观测性：

- `etcd_debugging_server_watch_send_loop_watch_stream_duration_seconds`
- `etcd_debugging_server_watch_send_loop_watch_stream_duration_per_event_seconds`
- `etcd_debugging_server_watch_send_loop_control_stream_duration_seconds`
- `etcd_debugging_server_watch_send_loop_progress_duration_seconds`

此外还有一个新指标 `etcd_server_request_duration_seconds`（[#21038: Add metric `etcd_server_request_duration_seconds`](https://github.com/etcd-io/etcd/pull/21038)）。

#### etcdctl 命令清理

etcdctl 命令为清晰起见做了重新组织（[#20162: etcdctl: organize etcdctl subcommand](https://github.com/etcd-io/etcd/pull/20162)），全局命令行参数现在被隐藏以精简 help 输出（[#20493: etcdctl: hide global flags](https://github.com/etcd-io/etcd/pull/20493)）。

## 升级

本次发布包含 breaking change，尤其是在移除遗留 v2 组件方面。用户应先阅读[升级指南](https://etcd.io/docs/v3.7/upgrades/upgrade_3_7/)再升级节点。与所有 minor 版本一样，请一次一个成员做滚动升级，并在每一步之间确认集群健康。

### 实验性 flag 被移除

所有已废弃的实验性 flag 都已被移除（[#19959: Cleanup the deprecated experimental flags](https://github.com/etcd-io/etcd/pull/19959)）。etcd 的特性现在遵循 v3.6 引入的 Kubernetes 风格 feature-gate 生命周期（Alpha → Beta → GA），而不再使用旧的 `--experimental` 前缀。如果你的配置仍然依赖 `--experimental-*` 命令行参数，请在升级到 etcd 3.7 之前迁移到对应的 feature gate 或稳定命令行参数。

> 💡 **译注**：为什么 `--experimental-*` 的移除容易在升级时炸掉？这类 flag 长期被当成「反正还在」的稳定配置，写进了 Helm chart、kubeadm 配置和各类 Operator 的默认参数里；而 etcd 的启动参数解析并不容忍已删除的 flag。于是升级卡住的原因常常不是数据或协议，而是启动参数里还留着一条 `--experimental-initial-corrupt-check` 之类的旧字符串。升级前值得做一次具体自检：用 `grep -r experimental` 扫一遍所有 manifest 与启动脚本。

### 遗留 V2 API 包与代码清理

为了移除对 v2store 的依赖，以下组件已被删除：

- [v2 discovery](https://github.com/etcd-io/etcd/pull/20109)（[#20109: Remove v2discovery](https://github.com/etcd-io/etcd/pull/20109)）包被移除，
- [v2 请求](https://github.com/etcd-io/etcd/pull/21263)支持（[#21263: Remove v2 Request and apply\_v2.go](https://github.com/etcd-io/etcd/pull/21263)）
- [v2 客户端](https://github.com/etcd-io/etcd/pull/20117)支持（[#20117: Remove client/internal/v2](https://github.com/etcd-io/etcd/pull/20117)）。

这些改动可能给部分用户带来破坏，尤其是尚未升级到 v3.6.11 或更高版本的用户。遇到阻塞或需要更好的升级文档，请上报。

### 非阻塞的客户端创建

etcd 不再遵循已废弃的 `grpc.WithBlock` dial 选项（[#21942: Make the etcd client creation non-blocking](https://github.com/etcd-io/etcd/pull/21942)）。需要在必要时保留先前的阻塞行为，请遵循 grpc-go 的[反模式文档](https://github.com/grpc/grpc-go/blob/master/Documentation/anti-patterns.md#especially-bad-using-deprecated-dialoptions)中的指引。

### 仅提供 multiarch 容器镜像

对于依赖官方 etcd 容器镜像的用户：v3.7 **只**以 multiarch 容器形式分发。带架构标签的镜像不再提供，请相应调整部署。

### API 变更

与每个 etcd 发布一样，本次有一批 API 变更。它们被设计为尽可能向后兼容，但部分用户可能需要调整。完整信息见[API 文档](https://etcd.io/docs/v3.7/learning/api/)。

## bbolt v1.5.1

etcd v3.7 依赖并包含 bbolt 存储引擎的 [v1.5.1](https://github.com/etcd-io/bbolt/blob/main/CHANGELOG/CHANGELOG-1.5.md)。v1.5 包含若干功能与性能改进，包括：

- [数据库文件大小上限](https://github.com/etcd-io/bbolt/pull/929)：用户可以设置文件大小上限，并由 bbolt 强制执行。当 bolt 数据库超过该上限时，它会拒绝接受写入，直到数据库被压缩或上限被修改。
- [为性能禁用统计](https://github.com/etcd-io/bbolt/pull/977)：用户可以设置 `NoStatistics`，以限制数据库统计查看器取锁带来的开销。
- [更高效的 hashmap 处理](https://github.com/etcd-io/bbolt/pull/1179)：以更低开销更快地合并 span。

## raft v3.7.0

etcd 3.7 依赖并包含 raft 共识引擎的 v3.7.0。v3.7 包含若干改进，包括：

- [更新启动流程](https://github.com/etcd-io/raft/pull/370)：v3.7 现在允许从部分初始化的 snapshot 启动，支持 etcd 直接由 v3store 初始化。
- [改进 ReadIndex 流程以防止陈旧读](https://github.com/etcd-io/raft/pull/397)：通过向只读操作的心跳上下文中注入唯一标识符。

raft v3.7.0 也包含与 etcd [相同的 protobuf 库更新](https://github.com/etcd-io/etcd/issues/14533)与重构。

## 依赖更新

其他依赖更新包括：为修复 CVE 将 `golang.org/x/crypto` 升到 v0.52.0（[#21903: [release-3.7] Bump golang.org/x/crypto to v0.52.0](https://github.com/etcd-io/etcd/pull/21903)），OpenTelemetry contrib 更新到 v0.61.0（[#20017: Update otelgrpc to v0.61.0](https://github.com/etcd-io/etcd/pull/20017)），以及使用 Go 1.26.4 编译（[#21891: [release-3.7] Update Go to 1.26.4](https://github.com/etcd-io/etcd/pull/21891)）。

## 贡献者

etcd v3.7.0 是社区上百位贡献者的成果。感谢每一位写代码、审 PR、提报与分诊 issue，以及帮助测试 alpha、beta 和 release candidate 的人。

### Leads

v3.7 发布的 SIG etcd leads 是 [ivanvc](https://github.com/ivanvc)、[serathius](https://github.com/serathius)、[ahrtr](https://github.com/ahrtr)、[fuweid](https://github.com/fuweid)、[siyuanfoundation](https://github.com/siyuanfoundation) 和 [jberkus](https://github.com/jberkus)。Ivan 领导我们的 release 团队。

### 其他贡献者

[ah8ad3](https://github.com/ah8ad3)、[ajaysundark](https://github.com/ajaysundark)、[aladesawe](https://github.com/aladesawe)、[amosehiguese](https://github.com/amosehiguese)、[ArkaSaha30](https://github.com/ArkaSaha30)、[ashikjm](https://github.com/ashikjm)、[AwesomePatrol](https://github.com/AwesomePatrol)、[dims](https://github.com/dims)、[Elbehery](https://github.com/Elbehery)、[gangli113](https://github.com/gangli113)、[henrybear327](https://github.com/henrybear327)、[Jille](https://github.com/Jille)、[jmhbnz](https://github.com/jmhbnz)、[joshuazh-x](https://github.com/joshuazh-x)、[kishen-v](https://github.com/kishen-v)、[lavishpal](https://github.com/lavishpal)、[liggitt](https://github.com/liggitt)、[marcelfranca](https://github.com/marcelfranca)、[miancheng7](https://github.com/miancheng7)、[mmorel-35](https://github.com/mmorel-35)、[MrDXY](https://github.com/MrDXY)、[mrueg](https://github.com/mrueg)、[purpleidea](https://github.com/purpleidea)、[qsyqian](https://github.com/qsyqian)、[redwrasse](https://github.com/redwrasse)、[ronaldngounou](https://github.com/ronaldngounou)、[skitt](https://github.com/skitt)、[spzala](https://github.com/spzala)、[tcchawla](https://github.com/tcchawla)、[tjungblu](https://github.com/tjungblu)、[vivekpatani](https://github.com/vivekpatani)、[wenjiaswe](https://github.com/wenjiaswe)

### 新贡献者

特别欢迎在本周期完成首次 etcd 贡献的贡献者——包括 [Jeffrey Ying](https://github.com/jefftree)，他的工作推动了 RangeStream 特性。新贡献者可以对 etcd 产生实质影响；如果你想参与，见[贡献者指南](https://github.com/etcd-io/etcd/blob/main/CONTRIBUTING.md)。

[1911860538](https://github.com/1911860538)、[4rivappa](https://github.com/4rivappa)、[aaronjzhang](https://github.com/aaronjzhang)、[abdurrehman107](https://github.com/abdurrehman107)、[ABin-Huang](https://github.com/ABin-Huang)、[adeptvin1](https://github.com/adeptvin1)、[aditya7880900936](https://github.com/aditya7880900936)、[AHBICJ](https://github.com/AHBICJ)、[akstron](https://github.com/akstron)、[alliasgher](https://github.com/alliasgher)、[aman4433](https://github.com/aman4433)、[aojea](https://github.com/aojea)、[apullo777](https://github.com/apullo777)、[AR21SM](https://github.com/AR21SM)、[arturmelanchyk](https://github.com/arturmelanchyk)、[AshrafAhmed9](https://github.com/AshrafAhmed9)、[asttool](https://github.com/asttool)、[asutorufa](https://github.com/asutorufa)、[BBQing](https://github.com/BBQing)、[beforetech](https://github.com/beforetech)、[boqishan](https://github.com/boqishan)、[caltechustc](https://github.com/caltechustc)、[carsontham](https://github.com/carsontham)、[christophsj](https://github.com/christophsj)、[chuanye-gao](https://github.com/chuanye-gao)、[cnuss](https://github.com/cnuss)、[cuiweixie](https://github.com/cuiweixie)、[dmvolod](https://github.com/dmvolod)、[Dogacel](https://github.com/Dogacel)、[dongjiang1989](https://github.com/dongjiang1989)、[EduardoVega](https://github.com/EduardoVega)、[evertrain](https://github.com/evertrain)、[eyupcanakman](https://github.com/eyupcanakman)、[gaganhr94](https://github.com/gaganhr94)、[goingforstudying-ctrl](https://github.com/goingforstudying-ctrl)、[greenblade29](https://github.com/greenblade29)、[Himanshu-370](https://github.com/Himanshu-370)、[HossamSaberX](https://github.com/HossamSaberX)、[huajianxiaowanzi](https://github.com/huajianxiaowanzi)、[hwdef](https://github.com/hwdef)、[ishan-gupta2005](https://github.com/ishan-gupta2005)、[ishan16696](https://github.com/ishan16696)、[ivangsm](https://github.com/ivangsm)、[JasonLove-Coding](https://github.com/JasonLove-Coding)、[Jefftree](https://github.com/Jefftree)、[jihogh](https://github.com/jihogh)、[jonathan-albrecht-ibm](https://github.com/jonathan-albrecht-ibm)、[joshjms](https://github.com/joshjms)、[kairosci](https://github.com/kairosci)、[kei01234kei](https://github.com/kei01234kei)、[kjgorman](https://github.com/kjgorman)、[kovan](https://github.com/kovan)、[kstrifonoff](https://github.com/kstrifonoff)、[Kunalbehbud](https://github.com/Kunalbehbud)、[letreturn](https://github.com/letreturn)、[lorenz](https://github.com/lorenz)、[m4l1c1ou5](https://github.com/m4l1c1ou5)、[madhav-murali](https://github.com/madhav-murali)、[madvimer](https://github.com/madvimer)、[majiayu000](https://github.com/majiayu000)、[marcus-hodgson-antithesis](https://github.com/marcus-hodgson-antithesis)、[mattsains](https://github.com/mattsains)、[mcrute](https://github.com/mcrute)、[mingl1](https://github.com/mingl1)、[MohanadKh03](https://github.com/MohanadKh03)、[mstrYoda](https://github.com/mstrYoda)、[NAM-MAN](https://github.com/NAM-MAN)、[neeraj542](https://github.com/neeraj542)、[nicknikolakakis](https://github.com/nicknikolakakis)、[nihalmaddala](https://github.com/nihalmaddala)、[niuyueyang1996](https://github.com/niuyueyang1996)、[notandruu](https://github.com/notandruu)、[ntdkhiem](https://github.com/ntdkhiem)、[nwnt](https://github.com/nwnt)、[olamilekan000](https://github.com/olamilekan000)、[pigeio](https://github.com/pigeio)、[pjsharath28](https://github.com/pjsharath28)、[progmem](https://github.com/progmem)、[Qian-Cheng-nju](https://github.com/Qian-Cheng-nju)、[quocvibui](https://github.com/quocvibui)、[ravisastryk](https://github.com/ravisastryk)、[robin-vidal](https://github.com/robin-vidal)、[robinkb](https://github.com/robinkb)、[rockswe](https://github.com/rockswe)、[roman-khimov](https://github.com/roman-khimov)、[rsafonseca](https://github.com/rsafonseca)、[sahilpatel09](https://github.com/sahilpatel09)、[SalehBorhani](https://github.com/SalehBorhani)、[SebTardif](https://github.com/SebTardif)、[seshachalam-yv](https://github.com/seshachalam-yv)、[shashwat010](https://github.com/shashwat010)、[shivamgcodes](https://github.com/shivamgcodes)、[shuan1026](https://github.com/shuan1026)、[silentred](https://github.com/silentred)、[sneaky-potato](https://github.com/sneaky-potato)、[socketpair](https://github.com/socketpair)、[srri](https://github.com/srri)、[subrajeet-maharana](https://github.com/subrajeet-maharana)、[sxllwx](https://github.com/sxllwx)、[tchap](https://github.com/tchap)、[tsujiri](https://github.com/tsujiri)、[tzfun](https://github.com/tzfun)、[upamanyus](https://github.com/upamanyus)、[uzairhameed](https://github.com/uzairhameed)、[varunu28](https://github.com/varunu28)、[vihasmakwana](https://github.com/vihasmakwana)、[wendy-ha18](https://github.com/wendy-ha18)、[xiaoxiangirl](https://github.com/xiaoxiangirl)、[xigang](https://github.com/xigang)、[xUser5000](https://github.com/xUser5000)、[yagikota](https://github.com/yagikota)、[yajianggroup](https://github.com/yajianggroup)、[yedou37](https://github.com/yedou37)、[Zanda256](https://github.com/Zanda256)、[zechariahkasina](https://github.com/zechariahkasina)、[zhijun42](https://github.com/zhijun42)、[zhoujiaweii](https://github.com/zhoujiaweii)

反馈可以通过以下渠道分享：

- [GitHub issues](https://github.com/etcd-io/etcd/issues)
- [Kubernetes Slack](https://www.kubernetes.dev/docs/comms/slack/#joining-slack) 中的 [#sig-etcd 频道](https://kubernetes.slack.com/archives/C3HD8ARJ5)
- [etcd-dev 邮件列表](https://groups.google.com/g/etcd-dev)

本文是[原始文章](https://etcd.io/blog/2026/announcing-etcd-3.7/)的镜像。

## 总结

- **升级前先扫 flag**：`--experimental-*` 全被移除，启动参数里留一条旧 flag 就足以让 etcd 起不来；先把 Helm chart、kubeadm 配置、Operator 默认参数里的残留清干净。
- **RangeStream 需要显式启用**：v3.7 里它要靠 feature gate（Kubernetes v1.37 中是 `EtcdRangeStream`）打开，且调用方要改成流式消费；不开启的话行为与 v3.6 一致。
- **性能收益主要落在 CPU**：keys-only 少读 bbolt、lease 续约跳过 applied index 等待、concurrent watch 的 find() 变快，官方明确说 Kubernetes 用户会看到 etcd 成员 CPU 明显下降。
- **仓库与代码层的破坏面在 Go modules**：用官方二进制或镜像的人基本无感，但直接依赖 `api/`、`pkg/` 或 client SDK 的代码要跟着 protobuf 翻修调整。
- **镜像形态变了**：只有 multiarch，架构标签镜像不再发布，Pin 了 `-amd64` 之类 tag 的部署会拉不到镜像。
- **最后一笔 v2 技术债留到 v3.8**：v3.7 仍生成 v2 snapshot 并保留 `--snapshot-count`，到 v3.8 一起删除。
