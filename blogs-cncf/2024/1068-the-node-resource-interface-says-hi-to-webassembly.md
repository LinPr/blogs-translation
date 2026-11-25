# Node Resource Interface 向 WebAssembly 说「你好」

> 原文标题：The Node Resource Interface says “hi” to WebAssembly
> 原文链接：https://www.cncf.io/blog/2024/12/19/the-node-resource-interface-says-hi-to-webassembly/
> 发布日期：2024-12-19
> 原文作者：Sascha Grunert，CRI-O maintainer

---

## 核心要点

- NRI（Node Resource Interface）通过 [containerd/nri#121](https://github.com/containerd/nri/pull/121) 引入 [go-plugin](https://github.com/knqyf263/go-plugin) 机制，插件可以直接编译成 Wasm 模块在运行时进程内加载。
- Wasm 插件天然具备体积小、内存安全、自动沙箱与跨平台可移植四个属性，因此**同一份二进制可以在任何架构上运行**，不再需要多架构构建。
- 插件与 NRI 复用 ttRPC 那套 Protocol Buffers API，但通信发生在**内存中**而非 RPC 往返，省掉了 UDS 与序列化开销。
- 受限于原生 Go 编译器对 `wasip1` 的支持尚不完整，插件目前必须用 [TinyGo](https://tinygo.org/) 编译；`GOOS=wasip1 GOARCH=wasm go build` 的路径还没走通。
- 插件按「数字前缀 + 名字」放进 `/opt/nri/plugins`（例如 `10-wasm`），前缀即插件执行顺序；CRI-O v1.32 及 `main` 分支可加载并验证。
- 插件内的日志通过 **host function** 回传给宿主（NRI），由宿主统一写到 `stderr`，插件本身不直接持有 I/O 能力。

## 导读

NRI 让用户能为 OCI 兼容的运行时（CRI-O、containerd）编写插件，在容器生命周期的特定节点上做受控改动。过去这些插件要么是常驻守护进程（状态好留、但每次事件都要走一次 ttRPC 往返），要么是每次事件启动一次的二进制插件（开销小、但无法保留状态）。这篇文章介绍的改动把第三种形态带了进来：用 TinyGo 编译成 Wasm 的插件，加载进运行时的内存里执行。作者用一段真实的 CRI-O 日志与一次 `crictl runp` 演示了完整链路，也点明了当前的两个边界——编译器支持与热重载。如果你在评估「插件怎么分发到异构边缘节点」，这篇是能直接上手的一手说明。

---

[Node Resource Interface（NRI）](https://github.com/containerd/nri) 允许用户为 [Open Container Initiative（OCI）](https://opencontainers.org/) 兼容的运行时编写插件，例如 [CRI-O](https://cri-o.io/) 与 [containerd](https://containerd.io/)。这些插件能够在容器生命周期的特定节点上对容器做出受控的修改。举例来说，借助 NRI 可以在容器创建时额外分配节点资源，并在容器被移除之后再把这些资源释放掉。

插件被写成一个类似守护进程的进程，对外提供一套[预定义的](https://github.com/containerd/nri/blob/eaf78a9/pkg/api/api.proto) API，底层基于 [ttRPC](https://github.com/containerd/ttrpc)（可以理解为面向低内存环境的 [gRPC](https://grpc.io/)）。具体来说，运行时侧的 NRI 实现（CRI-O、containerd）会通过 UNIX Domain Socket（UDS）与每个插件通信，并把所需的事件数据全部提供给插件。事件可以是容器或 Pod sandbox 的*创建*、*停止*、*移除*，对应的数据则是*名称*、*命名空间*或相应的*注解*。

以守护进程形式编写的插件，好处是天然就能把当前状态持久化下来；但代价是性能与管理上的额外开销。正因如此，NRI 同时也支持类似 [OCI hook](https://github.com/opencontainers/runtime-spec/blob/9ceba9f/config.md#posix-platform-hooks) 的[二进制插件](https://github.com/containerd/nri/tree/693d64e/plugins/v010-adapter)，它们会针对每个事件被启动执行一次。把「小型二进制插件」这一思路与 [WebAssembly（Wasm）](https://webassembly.org/) 这样的通用标准结合起来，就让 NRI 有能力跑在边缘、跑在所有能想象到的平台上。

## 它是怎么工作的

NRI 所需的改动随 [Pull Request containerd/nri#121](https://github.com/containerd/nri/pull/121) 合入。这个改动给 NRI 增加了一套 [go-plugin](https://github.com/knqyf263/go-plugin) 机制。每个插件都会被编译成 Wasm，这意味着它天生就体积高效、内存安全、自动沙箱化，而且高度可移植。插件体系的工作方式与 NRI 一致，同样使用 [Protocol Buffers](https://protobuf.dev/)。也就是说，NRI 可以复用 ttRPC 已有的 API，而通信会发生在内存里，不再经过远程过程调用（RPC）。

下图示意一次事件在这条链路上的位置：

{{< figure src="/images/posts/cncf/1068-the-node-resource-interface-says-hi-to-webassembly/01-wasm-plugin-path.svg"
    caption="CRI-O / containerd 收到生命周期事件后由 NRI 适配层分发给已加载的 Wasm 插件；插件与宿主共用 Protocol Buffers 定义的类型，但调用发生在同一个进程的内存里。" >}}

一个关键好处是，WebAssembly 本就是为「可移植的编译目标」而设计的。编译成 Wasm 的插件可以到处使用，也就是说不再需要为不同架构分别产出二进制。除此之外，Wasm 这套栈式虚拟机被设计成以「体积与时间都高效」的二进制格式编码，这让它非常适合作为二进制执行的目标。

> 💡 **译注**：为什么值得为「少一个进程」这么大动干戈？守护进程插件每处理一次事件都要付出一次 UDS 往返 + 序列化/反序列化的成本，而容器创建恰恰是节点上最热的路径之一，节点上跑几百个 Pod 时这些开销会累积成可观测的延迟；Wasm 插件把这次调用压成同进程内的函数调用，同时用 Wasm 的沙箱边界换掉了「信任一个独立进程」的假设——插件不再拥有文件系统与网络的默认访问权，需要什么能力必须由宿主以 host function 的形式显式提供。

## 演示

遗憾的是，原生 Go（`go`）编译器目前还没有完整的 WebAssembly 支持，这意味着插件必须改用另一个编译器 [tinygo](https://tinygo.org/) 来编译。NRI 仓库里有一个[示例 Wasm 插件](https://github.com/containerd/nri/blob/dd57194/plugins/wasm/plugin.go)，可以在本地这样编译：

```
make $(pwd)/build/bin/wasm
```

或者在容器镜像里编译：

```
make $(pwd)/build/bin/wasm TINYGO_DOCKER=1
```

未来也许可以用 `GOOS=wasip1 GOARCH=wasm go build` 来交叉编译插件，但目前还没有实现（见 [knqyf263/go-plugin#58](https://github.com/knqyf263/go-plugin/issues/58)）。

生成的文件应该是一个合法的 WebAssembly 二进制：

```
file build/bin/wasm
```

```
build/bin/wasm: WebAssembly (wasm) binary module version 0x1 (MVP)
```

要试用这个二进制，得把它放进 NRI 的默认本地目录。同时还要给二进制加一个自选索引作为前缀，这个索引之后会决定插件的执行顺序：

```
sudo mkdir -p /opt/nri/plugins
sudo cp build/bin/wasm /opt/nri/plugins/10-wasm
```

可以用 [CRI-O](https://github.com/cri-o/cri-o) v1.32（写作时尚未发布）或它近期的 [`main`](https://github.com/cri-o/cri-o/commits/main) 分支来验证插件是否成功加载：

```
sudo ./bin/crio
```

```
…
INFO[…] Create NRI interface
INFO[…] runtime interface created
INFO[…] Registered domain "k8s.io" with NRI
INFO[…] runtime interface starting up...
INFO[…] starting plugins...
INFO[…] discovered plugin 10-wasm
INFO[…] starting pre-installed NRI plugin "wasm"...
INFO[…] Found WASM plugin: /opt/nri/plugins/10-wasm
INFO[…] WASM: Got configure request
INFO[…] Synchronizing NRI (plugin) with current runtime state
INFO[…] synchronizing plugin 10-wasm
INFO[…] WASM: Got synchronize request
INFO[…] pre-installed NRI plugin "10-wasm" synchronization success
INFO[…] plugin invocation order
INFO[…]   #1: "10-wasm" (external:10-wasm[0])
…
```

上面这段截断的日志说明 `10-wasm` 插件已被加载，并且 WebAssembly 插件收到了 `configure` 与 `synchronize` 请求。以 `WASM:` 为前缀的日志行是[由插件自己](https://github.com/containerd/nri/blob/d138684/plugins/wasm/plugin.go#L39)直接输出的：

```
func (p *plugin) Configure(ctx context.Context, req *api.ConfigureRequest) (*api.ConfigureResponse, error) {
	log(ctx, "Got configure request")
	return nil, nil
}
```

日志能力本身是通过所谓的 *host function* 实现的。这个函数可以把数据回传给宿主（也就是 NRI），由宿主在处理（写到 `stderr`）。插件只需要实现宿主的 [`log` 函数](https://github.com/containerd/nri/blob/d138684/plugins/wasm/plugin.go#L31-L36)：

```
func log(ctx context.Context, msg string) {
	api.NewHostFunctions().Log(ctx, &api.LogRequest{
		Msg:   "WASM: " + msg,
		Level: api.LogRequest_LEVEL_INFO,
	})
}
```

而 NRI 侧则实现[日志功能](https://github.com/containerd/nri/blob/d138684/pkg/adaptation/plugin.go#L699-L715)：

```
func (wasmHostFunctions) Log(ctx context.Context, request *api.LogRequest) (*api.Empty, error) {
	switch request.GetLevel() {
	case api.LogRequest_LEVEL_INFO:
		log.Infof(ctx, request.GetMsg())
	case api.LogRequest_LEVEL_WARN:
		log.Warnf(ctx, request.GetMsg())
	case api.LogRequest_LEVEL_ERROR:
		log.Errorf(ctx, request.GetMsg())
	default:
		log.Debugf(ctx, request.GetMsg())
	}

	return &api.Empty{}, nil
}
```

如果插件已经加载进内存，而 CRI-O 这时去创建[一个示例 sandbox](https://github.com/cri-o/cri-o/blob/e83973d/test/testdata/sandbox_config.json)，那么 WebAssembly 实例就会被调用正确的入口点执行：

```
sudo crictl runp test/testdata/sandbox_config.json
```

```
…
INFO[…] Running pod sandbox: test.crio/podsandbox1/POD  id=…
…
INFO[…] WASM: Got state change request with event: RUN_POD_SANDBOX
INFO[…] WASM: Got run pod sandbox request
…
INFO[…] Ran pod sandbox … with infra container: test.crio/podsandbox1/POD  id=…
…
```

WebAssembly 形式的 NRI 插件让人们能以安全且高性能的方式，把功能分发与目标平台解耦。这让它非常适合边缘场景，也适合以 OCI artifact 的形式分发。未来可以想象为已加载进内存的插件提供（半）自动的重载能力，不过这是目前正在细化的方向。

下图对比两种插件形态的取舍：

{{< figure src="/images/posts/cncf/1068-the-node-resource-interface-says-hi-to-webassembly/02-daemon-vs-wasm.svg"
    caption="守护进程插件胜在状态天然持久，但要为每次事件付出 RPC 与进程开销、并按架构分别构建；Wasm 插件把这些成本换成一次内存内调用，代价是当前必须依赖 TinyGo 编译。" >}}

感谢阅读这篇博文！如果有任何问题或意见，欢迎在 [NRI 仓库](https://github.com/containerd/nri/issues/new)里开 issue。

---

## 总结

- **这次改的是什么**：NRI 新增 go-plugin 机制，把插件编译成 Wasm 后在运行时进程内加载执行；API 定义沿用 ttRPC 那套 Protocol Buffers，只是传输层从 UDS+RPC 换成了内存调用。
- **收益落在哪**：一份 `.wasm` 跨架构通用，省掉多架构镜像与二进制矩阵；Wasm 天然沙箱化，插件默认拿不到文件系统与网络，能力必须经 host function 显式授予；体积小、启动快，适合边缘节点。
- **当前的硬约束**：原生 Go 对 `wasip1` 的支持还不完整，必须用 TinyGo 编译；插件加载后没有热重载，重载能力仍在讨论阶段。
- **运维视角的细节**：插件放 `/opt/nri/plugins`，数字前缀即执行顺序；`WASM:` 前缀的日志是插件经 host function 回传的，宿主才是真正的写入方——排障时不要去找插件进程的 stdout。
- **适用判断**：需要跨异构平台分发、又希望比守护进程更轻的插件，选 Wasm；需要长期持有复杂状态、或依赖大量宿主能力的插件，守护进程形态仍然更直接。
