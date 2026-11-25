# Kubernetes 上的 WebAssembly：实践指南（第二部分）

> 原文标题：WebAssembly on Kubernetes: the practice guide (part 02)
> 原文链接：https://www.cncf.io/blog/2024/03/28/webassembly-on-kubernetes-the-practice-guide-part-02/
> 发布日期：2024-03-28
> 原文作者：Seven Cheng

---

## 核心要点

- 用 Rust + `wasm32-wasi` 目标编译出的 HTTP 服务（warp_wasi + tokio_wasi），可以直接用 WasmEdge 以 `wasmedge xxx.wasm` 跑起来，不需要任何容器。
- 把 Wasm 模块塞进 `wasmedge/slim-runtime` 的 Linux 镜像是最省事的做法；改用 `FROM scratch` 后镜像体积只剩约 **1/4**，但需要运行时支持直接加载 Wasm。
- 低层运行时路线：给 crun 编译 `--with-wasmedge`，用 `config.json` 里的 `annotations: module.wasm.image/variant: compat` 标记「这是无 Guest OS 的 Wasm 应用」，再 `crun run` 直接启动。
- 高层运行时路线：containerd 通过两类 shim 对接 Wasm——`containerd-shim-runc-v2` 调 crun，或 `containerd-wasm-shim`（runwasi）直接对接 WasmEdge / Wasmtime / Spin / Slight。
- Kubernetes 上用 `RuntimeClass` + 节点 label 把 Pod 调度到已装 Wasm 运行时的节点；手工改 `containerd` 配置或交给 Kwasm Operator 自动完成，两条路都只需要 Pod 上加一个 `runtimeClassName`。
- crun 新增的 `module.wasm.image/variant: compat-smart` 让同一个 Pod 里 Wasm 容器与普通 Linux 容器（如 nginx sidecar）可以共存。

## 导读

这是「Kubernetes 上的 WebAssembly」实践指南的下半篇：上一篇讲概念与容器内跑 Wasm 的原理，这一篇从头到尾只有一条可复制的路径——写 Rust 服务、编译成 `.wasm`、再逐层往上换宿主：先 WasmEdge 裸跑，再塞进 Linux 镜像，再换成 `scratch`，然后交给 crun、containerd、Docker Desktop，最后落到 Kubernetes 的 RuntimeClass 与 Kwasm Operator。每一步都给了完整命令和预期输出。跟着做完，你会拿到一个判断依据：同一份 `.wasm`，在「兼容性优先」和「体积与安全优先」之间到底差在哪几处配置。

---

在上一篇文章里，我概述了 Wasm 的特性与优势，也解释了如何在容器环境中运行 Wasm 模块。这一篇里，我会带你一步步在云原生生态中构建并部署 Wasm 应用。你需要准备：

- 一个 Docker Hub 账号（你也可以改成使用其他容器镜像仓库）。
- 一套 Rust 开发环境（文中会说明去哪里找安装说明）。
- 一台运行 Debian、Ubuntu 或类似 Debian 系 Linux 发行版的 PC。
  这台 PC 应当使用 AMD64 或兼容的 CPU。
  同样，如果你用其他 Linux 发行版或其他类型的 CPU，可以相应调整。如果你用的不是 Linux，请在虚拟机里搭一个本地 Linux 环境。

## 用 Rust 和 WebAssembly 写一个示例应用

一个应用能否编译成 Wasm，很大程度上取决于所用的编程语言。Rust、C 和 C++ 这类语言对 Wasm 的支持很好，Go 从 1.21 版开始提供对 WASI 的初步支持，在此之前需要 tinygo 这类第三方工具才能编译。由于 Rust 对 Wasm 的支持是一等的，本文用 Rust 来开发 Wasm 应用。

### 安装 Rust

请参考 [Rust 安装说明](https://www.rust-lang.org/tools/install)安装 Rust。
确保同时安装了 Cargo（Rust 的包管理器）和 Rust 本身。

### 为 Rust 添加 wasm32-wasi 目标

如前所述，WASI 是 WebAssembly 的系统级接口，旨在促进 WebAssembly 与宿主系统在各类环境中的交互。它提供了一套标准化方法，让 WebAssembly 能够访问文件 I/O、网络和系统调用等系统级功能。

Rustc 是一个跨平台编译器，有众多编译目标，其中包括 *wasm32-wasi*。这个目标会把 Rust 代码编译成符合 WASI 标准的 Wasm 模块。把 Rust 代码编译到 wasm32-wasi 目标，能让 Rust 的功能性与安全性融入 WebAssembly 环境，同时利用 wasm32-wasi 提供的标准化系统接口与宿主系统交互。

给 Rust 编译器添加 wasm32-wasi 目标：

```
rustup target add wasm32-wasi
```

### 写一个 Rust 程序

用 cargo new 命令创建一个名为 http-server 的新 Rust 项目：

```
cargo new http-server
```

编辑 Cargo.toml 文件，加入下面列出的依赖。[*warp_wasi*](https://crates.io/crates/warp_wasi) 是专门为 WASI 设计的，它构建在 [*Warp*](https://docs.rs/warp/latest/warp/) 框架之上，后者是一个用于开发高性能异步 Web 应用的轻量 Web 服务器框架。

```
[dependencies]
tokio_wasi = { version = "1", features = ["rt", "macros", "net", "time", "io-util"]}
warp_wasi = "0.3"
```

创建一个简单的 HTTP 服务器，在 8080 端口上暴露服务，并在收到请求时返回 "Hello, World!"。

```
use warp::Filter;

#[tokio::main(flavor = "current_thread")]
async fn main() {
    let hello = warp::get()
        .and(warp::path::end())
        .map(|| "Hello, World!");

    println!("Listening on http://0.0.0.0:8080");
    warp::serve(hello).run(([0, 0, 0, 0], 8080)).await;
}
```

把这个文件存到你的 PC 上，命名为 main.rs。
把程序编译成 Wasm 模块，产物会写到项目的 target/wasm32-wasi/release 目录下。

```
cargo build --target wasm32-wasi --release
```

### 安装 WasmEdge

编译好的 Wasm 模块需要合适的 Wasm 运行时来执行。常见的选择包括 WasmEdge、Wasmtime 和 Wasmer 等。

本文使用 [*WasmEdge*](https://wasmedge.org/docs/)，一个轻量、高性能、可扩展的 WebAssembly 运行时。

运行以下命令安装 WasmEdge：

```
# Running scripts directly via curl | bash has security implications.
# Carefully examine the script content and only execute if you completely understand and trust the source.
curl -sSf https://raw.githubusercontent.com/WasmEdge/WasmEdge/master/utils/install.sh | bash
```

让已安装的二进制在当前会话中可用：

```
source $HOME/.wasmedge/env
```

### 运行 Wasm 模块

你可以用 wasmedge 命令运行 Wasm 模块：

```
wasmedge target/wasm32-wasi/release/http-server.wasm
```

向本地运行的服务发一个请求：

```
curl http://localhost:8080
```

输出是：

```
Hello, World!
```

## 在 Linux 容器中运行 Wasm 模块

在当前容器生态中无缝运行 Wasm 模块，最简单的办法是把 Wasm 模块嵌入 Linux 容器镜像。下面我演示具体怎么做。

用编译好的 Wasm 模块构建一个 Linux 容器镜像。我将用 Docker 来说明，这是制作容器镜像非常常见的方式。在 http-server 项目根目录下创建一个名为 Dockerfile-wasmedge-slim 的 *Dockerfile*。在这个 Dockerfile 里，把 Wasm 模块放进一个装了 wasmedge 的精简 Linux 镜像，并用 wasmedge 命令执行该模块。

```
FROM wasmedge/slim-runtime:0.10.1
COPY target/wasm32-wasi/release/http-server.wasm /
CMD ["wasmedge", "--dir", ".:/", "/http-server.wasm"]
```

构建容器镜像：

```
# replace cr7258 with your own Docker Hub repository name
docker build -f Dockerfile-wasmedge-slim -t cr7258/wasm-demo-app:slim .
```

为了在本地测试代码，我用 Docker 运行这个容器：

```
docker run -itd -p 8080:8080 \
--name wasm-demo-app \
docker.io/cr7258/wasm-demo-app:slim
```

向本地测试容器里运行的服务发一个请求：

```
curl http://localhost:8080
```

输出是：

```
Hello, World!
```

## 在支持 Wasm 的容器运行时中运行 Wasm 模块

上一节我演示了如何把 Wasm 模块嵌入 Linux 容器来运行。接下来，我会分别从低层容器运行时和高层容器运行时的角度，演示如何直接用支持 Wasm 的容器运行时运行 Wasm 模块。这种做法能带来更好的安全性与性能。

在运行 Wasm 模块之前，先把它构建成一个不带 Linux OS 的镜像。*scratch* 是 Docker 中保留的最小基础镜像。Dockerfile 长这样：

```
FROM scratch
COPY target/wasm32-wasi/release/http-server.wasm /
CMD ["/http-server.wasm"]
```

构建容器镜像。这次创建的镜像大约只有之前构建的 wasm-demo-app:slim 镜像体积的 1/4。

```
# replace cr7258 with your own Docker Hub repository name
docker build -t docker.io/cr7258/wasm-demo-app:v1 .
```

为了在后续演示中方便使用，把镜像推送到 Docker Hub。请把仓库名换成你自己的。

```
# replace cr7258 with your own Docker Hub repository name
docker push docker.io/cr7258/wasm-demo-app:v1
```

接下来，我会分别演示如何通过低层和高层容器运行时来运行 Wasm 模块。

下图对比前面两种打包方式的关键差别：

{{< figure src="/images/posts/cncf/783-webassembly-on-kubernetes-the-practice-guide-part-02/01-run-modes.svg"
    caption="左边把 .wasm 放进带 wasmedge 的精简 Linux 镜像，右边用 scratch 只装字节码；后者体积约为前者的 1/4，代价是需要运行时能直接加载 Wasm。" >}}

### 通过低层容器运行时运行 Wasm 模块

[*Crun*](https://github.com/containers/crun) 是一个用 C 写的快速轻量 OCI 容器运行时，内置对 WasmEdge 的支持。本节我会演示如何利用 crun，仅凭提供的 config.json 和 rootfs 就直接启动一个 Wasm 模块，而不依赖高层容器运行时。

💡 请确认已按 [安装 WasmEdge](https://docs.google.com/document/d/1eM-iK_0s-Z7daLe1w_8TKujj5cxHl4S6/edit#bookmark=id.gjdgxs) 一节的说明安装好 WasmEdge。

安装编译所需的依赖：

```
apt update
apt install -y make git gcc build-essential pkgconf libtool \
    libsystemd-dev libprotobuf-c-dev libcap-dev libseccomp-dev libyajl-dev \
    go-md2man libtool autoconf python3 automake
```

配置、构建并安装包含 WasmEdge 支持的 crun 二进制：

```
git clone https://github.com/containers/crun
cd crun
./autogen.sh
./configure --with-wasmedge
make
make install
```

运行 crun -v 检查安装是否成功。

```
crun -v
```

看到 `+WASM:wasmedge` 就说明 crun 里已经装好了 WasmEdge。

```
crun version 1.8.5.0.0.0.23-3856
commit: 385654125154075544e83a6227557bfa5b1f8cc5
rundir: /run/crun
spec: 1.0.0
+SYSTEMD +SELINUX +APPARMOR +CAP +SECCOMP +EBPF +WASM:wasmedge +YAJL
```

创建一个目录用来存放运行容器所需的文件与目录（config.json 和 rootfs），再把根文件系统拷进去：

```
mkdir test-crun
cd test-crun
mkdir rootfs
# Copy the compiled Wasm module to the rootfs directory, replace it with the appropriate directory path for your system.
cp ~/hands-on-lab/wasm/runtime/http-server/target/wasm32-wasi/release/http-server.wasm rootfs
```

运行 crun spec 命令生成默认的 config.json 配置文件，然后做以下修改：

- 把 args 字段里的 `sh` 替换为 `/http-server.wasm`。
- 在 annotations 字段里加上 `"module.wasm.image/variant": "compat"`，表示这是一个没有 Guest OS 的 Wasm 应用。
- 在 network namespace 里加上 `"path": "/proc/1/ns/net"`，让程序与宿主机共享网络命名空间。这样我们才能在本地访问这个容器。

修改后的配置文件应当是这样的：

```
{
	"ociVersion": "1.0.0",
	"process": {
		"terminal": true,
		"user": {
			"uid": 0,
			"gid": 0
		},
		"args": [
			"/http-server.wasm"
		],
		"env": [
			"PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
			"TERM=xterm"
		],
		"cwd": "/",
		"capabilities": {
			"bounding": [
				"CAP_AUDIT_WRITE",
				"CAP_KILL",
				"CAP_NET_BIND_SERVICE"
			],
			"effective": [
				"CAP_AUDIT_WRITE",
				"CAP_KILL",
				"CAP_NET_BIND_SERVICE"
			],
			"inheritable": [
			],
			"permitted": [
				"CAP_AUDIT_WRITE",
				"CAP_KILL",
				"CAP_NET_BIND_SERVICE"
			],
			"ambient": [
				"CAP_AUDIT_WRITE",
				"CAP_KILL",
				"CAP_NET_BIND_SERVICE"
			]
		},
		"rlimits": [
			{
				"type": "RLIMIT_NOFILE",
				"hard": 1024,
				"soft": 1024
			}
		],
		"noNewPrivileges": true
	},
	"root": {
		"path": "rootfs",
		"readonly": true
	},
	"hostname": "crun",
	"mounts": [
		{
			"destination": "/proc",
			"type": "proc",
			"source": "proc"
		},
		{
			"destination": "/dev",
			"type": "tmpfs",
			"source": "tmpfs",
			"options": [
				"nosuid",
				"strictatime",
				"mode=755",
				"size=65536k"
			]
		},
		{
			"destination": "/dev/pts",
			"type": "devpts",
			"source": "devpts",
			"options": [
				"nosuid",
				"noexec",
				"newinstance",
				"ptmxmode=0666",
				"mode=0620",
				"gid=5"
			]
		},
		{
			"destination": "/dev/shm",
			"type": "tmpfs",
			"source": "shm",
			"options": [
				"nosuid",
				"noexec",
				"nodev",
				"mode=1777",
				"size=65536k"
			]
		},
		{
			"destination": "/dev/mqueue",
			"type": "mqueue",
			"source": "mqueue",
			"options": [
				"nosuid",
				"noexec",
				"nodev"
			]
		},
		{
			"destination": "/sys",
			"type": "sysfs",
			"source": "sysfs",
			"options": [
				"nosuid",
				"noexec",
				"nodev",
				"ro"
			]
		},
		{
			"destination": "/sys/fs/cgroup",
			"type": "cgroup",
			"source": "cgroup",
			"options": [
				"nosuid",
				"noexec",
				"nodev",
				"relatime",
				"ro"
			]
		}
	],
	"annotations": {
		"module.wasm.image/variant": "compat"
	},
	"linux": {
		"resources": {
			"devices": [
				{
					"allow": false,
					"access": "rwm"
				}
			]
		},
		"namespaces": [
			{
				"type": "pid"
			},
			{
				"type": "network",
				"path": "/proc/1/ns/net"
			},
			{
				"type": "ipc"
			},
			{
				"type": "uts"
			},
			{
				"type": "cgroup"
			},
			{
				"type": "mount"
			}
		],
		"maskedPaths": [
			"/proc/acpi",
			"/proc/asound",
			"/proc/kcore",
			"/proc/keys",
			"/proc/latency_stats",
			"/proc/timer_list",
			"/proc/timer_stats",
			"/proc/sched_debug",
			"/sys/firmware",
			"/proc/scsi"
		],
		"readonlyPaths": [
			"/proc/bus",
			"/proc/fs",
			"/proc/irq",
			"/proc/sys",
			"/proc/sysrq-trigger"
		]
	}
}
```

用 crun 启动容器：

```
crun run wasm-demo-app
```

向该容器里的演示服务发一个请求：

```
curl http://localhost:8080
```

输出是：

```
Hello, World!
```

要删除这个容器，可以执行以下命令：

```
crun kill wasm-demo-app SIGKILL
```

### 通过高层容器运行时运行 Wasm 模块

*容器 shim* 充当高层与低层容器运行时之间的桥梁。它的主要用途是抽象掉低层运行时的细节，使得高层运行时能统一管理各种低层运行时。本节我会以 [*containerd*](https://github.com/containerd/containerd) 为例。Containerd 是一个行业标准的容器运行时，强调简单性、健壮性与可移植性。

Containerd 可以用两种方式管理 Wasm 模块：

1. 通过支持用 Wasm 运行时库构建的容器运行时（如 crun、youki）来管理 Wasm 模块。这两个运行时也能运行普通的 Linux 容器。Containerd 使用 containerd-shim-runc-v2 与低层容器运行时对接。
2. 直接通过 Wasm 运行时（如 Slight、Spin、WasmEdge 和 Wasmtime）管理 Wasm 模块。Containerd 使用 containerd-wasm-shim（runwasi）与 Wasm 运行时对接。

下图示意从 CLI 到 Wasm 模块的完整调用栈，两条 shim 路径正是上面这两类方式：

{{< figure src="/images/posts/cncf/783-webassembly-on-kubernetes-the-practice-guide-part-02/02-containerd-shim.svg"
    caption="containerd 到 Wasm 模块的调用栈：shim 层分叉成两条路——走 crun/youki 的低层运行时，或由 runwasi 直接对接 Wasm 运行时。" >}}

#### Containerd + Crun

本节我会演示如何把 crun 配置为 containerd 中的运行时，从而支持运行 Wasm 模块。

💡 请确认已按 [通过低层容器运行时运行 Wasm 模块](https://docs.google.com/document/d/1eM-iK_0s-Z7daLe1w_8TKujj5cxHl4S6/edit#bookmark=id.30j0zll) 一节的说明安装好带 Wasm 支持的 crun 二进制。

运行以下命令安装 containerd：

```
export VERSION="1.7.3"
sudo apt install -y libseccomp2
sudo apt install -y wget

wget https://github.com/containerd/containerd/releases/download/v${VERSION}/cri-containerd-cni-${VERSION}-linux-amd64.tar.gz
wget https://github.com/containerd/containerd/releases/download/v${VERSION}/cri-containerd-cni-${VERSION}-linux-amd64.tar.gz.sha256sum
# expected checksum: ea70faeb6c5d656fa0787dfc7d88a48daf961482c46bb22953cb5396289fd5b8
sha256sum --check cri-containerd-cni-${VERSION}-linux-amd64.tar.gz.sha256sum

sudo tar --no-overwrite-dir -C / -xzf cri-containerd-cni-${VERSION}-linux-amd64.tar.gz
sudo systemctl daemon-reload
sudo systemctl enable containerd --now
```

你可以通过 containerd 运行 Wasm 模块：

- `--runc-binary`：指定用 crun 作为低层运行时来启动容器。
- `--runtime`：指定 shim 的版本与名称，containerd 会把它转换成 shim 的二进制名。例如 `io.containerd.runc.v2` → `containerd-shim-runc-v2`。Containerd 通过运行 containerd-shim-runc-v2 这个二进制来启动 shim，后者再调用 crun 启动容器。
- `--label`：添加 `"module.wasm.image/variant": "compat"`，表示这是一个没有 Guest OS 的 Wasm 应用。

```
# Pull the image
ctr i pull docker.io/cr7258/wasm-demo-app:v1

# Run the container
ctr run --rm --net-host \
--runc-binary crun \
--runtime io.containerd.runc.v2 \
--label module.wasm.image/variant=compat \
docker.io/cr7258/wasm-demo-app:v1 \
wasm-demo-app
```

向该容器里的演示服务发一个请求：

```
curl http://localhost:8080
```

输出是：

```
Hello, World!
```

要删除这个容器，可以执行以下命令。

```
ctr task kill wasm-demo-app --signal SIGKILL
```

#### Containerd + Runwasi

[*Runwasi*](https://github.com/containerd/runwasi) 是一个用 Rust 写的库，也是 containerd 的子项目。借助 runwasi，你可以编写 containerd wasm shim 来对接 Wasm 运行时，从而方便地直接运行由 containerd 管理的 Wasm 模块。目前有几个用 runwasi 开发的 containerd wasm shim，包括：

- WasmEdge、Wasmtime 和 Wasmer，可以在 [runwasi](https://github.com/containerd/runwasi/tree/main/crates) 仓库里找到。
- Spin、Slight、Wasm Workers Server 和 Lunatic，可以在 [containerd-wasm-shims](https://github.com/deislabs/containerd-wasm-shims) 仓库里找到。

本文使用 WasmEdge 的 containerd shim 来运行 Wasm 模块。

克隆 runwasi 仓库：

```
git clone https://github.com/containerd/runwasi.git
cd runwasi
```

安装编译所需的依赖：

```
sudo apt-get -y install    \
      pkg-config          \
      libsystemd-dev      \
      libdbus-glib-1-dev  \
      build-essential     \
      libelf-dev          \
      libseccomp-dev      \
      libclang-dev        \
      libssl-dev
```

构建并安装各个 shim：

```
make build
sudo make install
```

指定 `--runtime=io.containerd.wasmedge.v1`，通过 WasmEdge shim 运行 Wasm 模块：

```
ctr run --rm --net-host \
--runtime=io.containerd.wasmedge.v1 \
docker.io/cr7258/wasm-demo-app:v1 \
wasm-demo-app
```

向该容器里的演示服务发一个请求：

```
curl http://localhost:8080
```

输出是：

```
Hello, World!
```

要删除这个容器，可以执行以下命令。

```
ctr task kill wasm-demo-app --signal SIGKILL
```

## 在容器管理平台上运行 Wasm 模块

### 在 Docker Desktop 上运行 Wasm 模块

开发软件时，你会希望在本地也试一试，而不只是跑到云上。我会用 Docker Desktop 作为示例，它是你在本地容器里运行代码的可用工具。

Docker Desktop 同样使用 runwasi 来支持 Wasm 模块。按 [Docker Wasm 文档](https://docs.docker.com/desktop/wasm/#turn-on-wasm-workloads)的说明在 Docker Desktop 上启用 Wasm 支持。

用下面的 docker run 命令在你的系统上启动一个 Wasm 容器。`--runtime=io.containerd.wasmedge.v1` 告诉 Docker 引擎你想用 Wasm 的 containerd shim，而不是标准的 Linux 容器运行时。

```
docker run -d -p 8080:8080 \
--name=wasm-demo-app \
--runtime=io.containerd.wasmedge.v1 \
docker.io/cr7258/wasm-demo-app:v1
```

向该容器里的演示服务发一个请求：

```
curl http://localhost:8080
```

输出是：

```
Hello, World!
```

要删除这个容器，可以执行以下命令：

```
docker rm -f wasm-demo-app
```

### 在 Kubernetes 上运行 Wasm 模块

要在 Kubernetes 上运行 Wasm 工作负载，worker 节点需要先装配好 Wasm 运行时，然后用 RuntimeClass 对象把工作负载分配到支持 Wasm 的节点上。

[*Kind*](https://kind.sigs.k8s.io/)（Kubernetes in Docker）是一个用本地容器作为「节点」来运行本地 Kubernetes 集群的工具，通常跑在 Docker 里。为了方便实验，用 kind 创建一个 Kubernetes 集群供后续小节使用。运行以下命令安装 kind：

```
[ $(uname -m) = x86_64 ] && curl -Lo ./kind https://kind.sigs.k8s.io/dl/v0.20.0/kind-linux-amd64
chmod +x ./kind
sudo mv ./kind /usr/local/bin/kind
```

#### 手动为集群配置 Wasm，然后在 Pod 里运行应用

本节我会演示如何手动安装带 WasmEdge 运行时库的 crun，并调整 containerd 配置让它使用 crun 作为运行时，从而在 Kubernetes 节点上启用 Wasm 支持。

用 kind 创建一个单节点 Kubernetes 集群。

```
kind create cluster --name wasm-demo
```

kind 创建的每个 Kubernetes 节点都是一个容器，通常跑在 Docker 里。你可以用 docker exec 命令进入这个节点。

```
docker exec -it wasm-demo-control-plane bash
```

💡 进入节点上的 shell 之后，按 [通过低层容器运行时运行 Wasm 模块](https://docs.google.com/document/d/1eM-iK_0s-Z7daLe1w_8TKujj5cxHl4S6/edit#bookmark=id.30j0zll) 一节的说明，在节点上安装带 Wasm 支持的 crun 二进制。

修改 containerd 配置文件 /etc/containerd/config.toml，在末尾加上以下内容：

- 把 crun 配置为 containerd 的运行时 handler。格式是 `[plugins."io.containerd.grpc.v1.cri".containerd.runtimes.${HANDLER_NAME}]`。
- `pod_annotations` 允许把注解 `module.wasm.image/variant` 传给 crun，该注解在 Pod metadata 中设置，用来标识 Wasm 工作负载。

```
cat >> /etc/containerd/config.toml << EOF
[plugins."io.containerd.grpc.v1.cri".containerd.runtimes.crun]
    runtime_type = "io.containerd.runc.v2"
    pod_annotations = ["module.wasm.image/variant"]
[plugins."io.containerd.grpc.v1.cri".containerd.runtimes.crun.options]
    BinaryName = "crun"
EOF
```

重启 containerd：

```
systemctl restart containerd
```

给节点打上 `runtime=crun` 标签：

```
kubectl label nodes wasm-demo-control-plane runtime=crun
```

创建一个名为 crun 的 RuntimeClass 资源，以使用 containerd 中预先配置好的 crun handler；`scheduling.nodeSelector` 属性会把 Pod 送到带 `runtime=crun` 标签的节点上。

```
apiVersion: node.k8s.io/v1
kind: RuntimeClass
metadata:
  name: crun
scheduling:
  nodeSelector:
    runtime: crun
handler: crun
```

接下来，在 Kubernetes Pod 里运行 Wasm 应用。给 Pod 设置 `.spec.runtimeClassName`，把它指向 crun 这个 RuntimeClass。这能确保 Pod 被分配到 crun RuntimeClass 所指定的节点与运行时上。此外，设置注解 `module.wasm.image/variant: compat`，告诉 crun 这是一个 Wasm 工作负载。

```
apiVersion: v1
kind: Pod
metadata:
  name: wasm-demo-app
  annotations:
    module.wasm.image/variant: compat
spec:
  runtimeClassName: crun
  containers:
  - name: wasm-demo-app
    image: docker.io/cr7258/wasm-demo-app:v1
```

你可以用 `kubectl port-forward` 把流量从本地机器转发进 Kubernetes 集群：

```bash
kubectl port-forward pod/wasm-demo-app 8080:8080
```

新开一个终端，向服务发请求。

```
curl http://localhost:8080
```

输出是：

```
Hello, World!
```

测试完成后，可以运行以下命令销毁集群：

```
kind delete cluster --name wasm-demo
```

本文用 `module.wasm.image/variant: compat` 这个注解来告诉容器运行时该工作负载是 Wasm 工作负载。在这个 [PR](https://github.com/containers/crun/pull/886) 中，crun 引入了新注解：`module.wasm.image/variant: compat-smart`。

使用 compat-smart 注解时，crun 可以根据一个工作负载究竟是 Wasm 还是 OCI 容器，智能地决定如何启动容器。这就让带 sidecar 的 Wasm 容器成为可能。下面是一个同时含 Wasm 容器与 Linux 容器的 Pod YAML 示例：

```
apiVersion: v1
kind: Pod
metadata:
  name: wasm-demo-app
  annotations:
    module.wasm.image/variant: compat-smart # Kubernetes copies Pod annotations to container runtime labels, which is why this works.
spec:
  runtimeClassName: crun
  containers:
  - name: wasm-demo-app
    image: docker.io/cr7258/wasm-demo-app:v1
  - name: linux-demo-app
    image: nginx:1.20
```

> 💡 **译注**：`compat` 与 `compat-smart` 的差别看起来只是一个字符串，实际决定了「这个 Pod 里能不能混跑普通容器」。`compat` 会把整个 Pod 都按 Wasm 处理，注入的 sidecar（日志采集、mesh proxy 等）就没法以 Linux 进程方式启动；`compat-smart` 让 crun 按容器逐个判断，这才让 Wasm 主容器 + nginx sidecar 的组合成立。这也是 2024 年之后 Wasm 在 K8s 上真正落地的前提之一——否则任何带 sidecar 的注入式架构都用不了。

#### 用 Kwasm 自动为集群配置 Wasm，然后在 Pod 里运行应用

*[Kwasm](https://kwasm.sh/)* 是一个 Kubernetes Operator，能自动为你的 Kubernetes 节点加上 WebAssembly 支持。本节我会演示如何用 Kwasm Operator 自动为 Kubernetes 节点添加 Wasm 支持。

要给某个节点启用 Wasm 支持，只需在该节点上添加注解 `kwasm.sh/kwasm-node=true`。这会触发 Kwasm 创建一个 Job，用来部署在该节点上运行 Wasm 所需的二进制文件。同时，containerd 的配置也会被相应修改。

下图是这个自动装配过程的四个步骤：

{{< figure src="/images/posts/cncf/783-webassembly-on-kubernetes-the-practice-guide-part-02/03-kwasm-bootstrap.svg"
    caption="Kwasm 给节点加 Wasm 能力的链路：打节点注解触发 Operator，Operator 下发 Job 安装 WasmEdge shim 并改写 containerd 配置，最后靠 RuntimeClass 完成调度绑定。" >}}

用 kind 创建一个单节点 Kubernetes 集群。

```bash
kind create cluster --name kwasm-demo
```

有一个 Helm chart 可以用来方便地安装 Kwasm operator。用 helm 安装 Kwasm Operator，并通过添加注解 `kwasm.sh/kwasm-node=true` 为节点 kwasm-demo-control-plane 启用 Wasm 支持。

```
# Add Helm repository if not already done
helm repo add kwasm http://kwasm.sh/kwasm-operator/
# Install KWasm operator
helm install -n kwasm --create-namespace kwasm-operator kwasm/kwasm-operator
# Provision Nodes
kubectl annotate node kwasm-demo-control-plane kwasm.sh/kwasm-node=true
```

给节点添加标签 `runtime=wasmedge`。

```
kubectl label nodes kwasm-demo-control-plane runtime=wasmedge
```

kwasm-node-installer 的 v0.3.0 版已经移除了 crun，改用 WasmEdge shim。WasmEdge shim 的行为与 crun + Wasmedge 搭配 `module.wasm.image/variant: compat-smart` 注解时相同，但不需要任何注解。

创建一个名为 wasmedge 的 RuntimeClass 资源，以使用 Kwasm 在 containerd 中自动配置好的 wasmedge handler；`scheduling.nodeSelector` 属性会把 Pod 送到带 `runtime=wasmedge` 标签的节点上。

```
apiVersion: node.k8s.io/v1
kind: RuntimeClass
metadata:
  name: wasmedge
scheduling:
  nodeSelector:
    runtime: wasmedge
handler: wasmedge
```

接下来，在 Kubernetes Pod 里运行 Wasm 应用。给 Pod 设置 `.spec.runtimeClassName`，把它指向 wasmedge 这个 RuntimeClass。这能确保 Pod 被分配到 wasmedge RuntimeClass 所指定的节点与运行时上。

```
apiVersion: v1
kind: Pod
metadata:
  name: wasm-demo-app
spec:
  runtimeClassName: wasmedge
  containers:
  - name: wasm-demo-app
    image: docker.io/cr7258/wasm-demo-app:v1
```

你可以用 `kubectl port-forward` 把流量从本地机器转发进 Kubernetes 集群：

```bash
kubectl port-forward pod/wasm-demo-app 8080:8080
```

新开一个终端，向服务发请求。

```
curl http://localhost:8080
```

输出是：

```
Hello, World!
```

测试完成后，可以运行以下命令销毁集群：

```
kind delete cluster --name kwasm-demo
```

## 结论

随着 WebAssembly 不断演进，它在 Kubernetes 中的采纳代表着云原生应用开发向前迈出的重要一步。

感谢你阅读本文。希望它能帮助你理解 WebAssembly 的潜力，以及它如何与容器生态协作。

## 致谢

本文纳入了 Kubernetes 项目的贡献与反馈，其版权归 © 2024 The Linux Foundation 所有。

---

## 总结

- **从「能跑」到「跑得好」有四层台阶**：WasmEdge 裸跑 → 塞进 slim Linux 镜像 → `scratch` 只装字节码 → 交给 crun/containerd 直接加载。每往上一层，体积与启动开销都降一档，对运行时配置的要求升一档。
- **镜像体积的跃变发生在换成 `scratch` 那一刻**：文中给的量级是约 1/4，代价是镜像里不再有 shell、libc 之外的东西，调试手段也随之消失。
- **`module.wasm.image/variant` 这个 annotation 是关键开关**：`compat` 把整个 Pod 按 Wasm 处理，`compat-smart` 让 crun 逐容器判断，后者才支持 Wasm 主容器 + Linux sidecar 的组合。
- **Kubernetes 上的接入点只有两个**：节点侧装 Wasm 运行时（手工改 containerd 配置，或交给 Kwasm Operator 下发 Job），Pod 侧写 `runtimeClassName` + 节点 label 匹配。
- **两条 containerd shim 路径别混**：crun/youki 走 `containerd-shim-runc-v2`，Wasm 运行时直连走 `containerd-wasm-shim`（runwasi），`--runc-binary` 与 `--runtime` 两个参数分别对应两者。
- **容易踩的坑**：crun 必须用 `--with-wasmedge` 编译才带 Wasm 支持（用 `crun -v` 看有没有 `+WASM:wasmedge`）；Kwasm v0.3.0 起已移除 crun 改用 WasmEdge shim，所以它的 RuntimeClass 不需要再写 annotation。一句话——同一份 `.wasm`，宿主换一层，安全性、体积、调试便利性就换一组权衡。
