# 只为需要的 resource detector 构建自己的 Collector

> 原文标题：Only include resource detectors you need by building your own Collector
> 原文链接：<https://opentelemetry.io/blog/2026/collector-with-less-dependencies/>
> 发布日期：2026-11-06

---

## 核心要点

- Go 的链接器只能剔除完全未被引用的代码，而这些 detector 都被 processor 的注册表引用着，因此全部进了二进制
- 这两个是 ocb 的默认配置
- 只要 detector 的 init() 或注册表引用了某个厂商 SDK 的类型，那些代码就必须进二进制
- 它们能减小体积，但无法移除被引用的代码
- Go 的 build tag 是编译期的条件包含

## 导读

构建自己的 OpenTelemetry Collector 发行版有很多理由。现成的发行版被设计为广泛适用，因此它们包含的组件远多于单个部署实际会用到的。自己构建能让你只挑选关心的组件、加入自己的自定义组件，并精确控制最终运行在生产环境的二进制里到底有什么。（全文分 4 个小节展开。）

---

我偏好自建发行版的原因之一，是控制需要分发的二进制大小，并确保引入的依赖尽可能少。依赖越少意味着二进制越小、攻击面越小，在漏洞公开时需要跟踪的第三方模块也更少。[OpenTelemetry Collector Builder（ocb）](https://opentelemetry.io/docs/collector/extend/ocb/)让这件事成为可能：你写一个 YAML manifest 文件来挑选关心的组件，ocb 把它们编译成最终的二进制。

> 💡 **译注**：resource detector（资源探测器）在进程启动时自动探测运行环境，把 `cloud.provider`、`k8s.pod.name`、`host.name` 之类的属性注入到 `Resource` 中，此后该进程产出的所有 span / metric / log 都会带上这些属性。Collector 内置了数十个探测器，覆盖 AWS、GCP、Azure、阿里云、Kubernetes、Docker 等各种环境；问题在于它们各自引入自己的云厂商 SDK，即使你只在一种环境里运行，也会把全部 SDK 编进二进制。

## Resource detector

限制组件数量固然好，但正如[最近有用户反馈](https://github.com/open-telemetry/opentelemetry-collector/issues/16075)的那样，resource detector 会用你根本用不到的依赖把二进制撑大。Resource detector 用于向进程产出的遥测数据中[自动注入 resource 属性](https://opentelemetry.io/docs/specs/otel/resource/sdk/#resource-detector)。它们在云环境中非常有用，因为你希望尽可能多地掌握应用与服务部署情况的信息。

问题在于，面向不同环境（各种云厂商、容器运行时等）的探测器各自带着自己的依赖。选择一个支持资源探测的组件（例如 resource detection processor），就会把它所有的探测器都编译进来，哪怕你只在一种环境中运行。

此外，从 v0.128.0 起，Collector 的内部遥测还支持 [OpenTelemetry Configuration Schema](https://github.com/open-telemetry/opentelemetry-configuration/)。这是通过 [otelconf](https://pkg.go.dev/go.opentelemetry.io/contrib/otelconf/v0.3.0) 包实现的，该包同样支持 resource detector。即使没有包含 resource detection processor，这个包也会被编译进 Collector。到目前为止，manifest 无法表达「我只要这几个探测器」。

下图示意依赖是如何被「连坐」引入二进制的：

```
  manifest 里只写了一行：
  ┌──────────────────────────────┐
  │ processors:                  │
  │   - resourcedetection        │
  └──────────────────────────────┘
                 │
          编译时全部拉入
                 ▼
  ┌──────────────────────────────────────────┐
  │ resourcedetection                        │
  │  ├── aws/ec2      （aws-sdk）            │
  │  ├── azure/vm     （azure-sdk）          │
  │  ├── gcp          （cloud.google.com）   │
  │  ├── digitalocean                        │
  │  ├── hetzner                             │
  │  ├── openstack                           │
  │  └── ...（共数十个）                     │
  └──────────────────────────────────────────┘
                       │
        实际只用得到 1 个，其余是死代码

  另外：otelconf 包（内部遥测的 Configuration Schema 支持）
        也会无条件带入它自己那份 detector 依赖
```

## 使用 go build flags

由于 ocb 产出的是普通的 Go 程序，标准 Go 工具链本来就能帮忙精简结果。例如用 `-ldflags="-s -w"` 去掉调试信息与符号表，用 `-trimpath` 去掉本地文件系统路径，都能减小二进制体积。这些已是 ocb 的默认值，需要时可通过命令行参数覆盖。

不过这些 flag 只能压缩已编译的内容，无法移除二进制仍然 import 的代码，因此解决不了 resource detector 的问题。Build tag 可以把代码排除在构建之外，但前提是你所依赖的代码提供了这些 tag。所幸，随着 [otelconf](https://github.com/open-telemetry/opentelemetry-go-contrib/pull/9818) 和 [resource detection processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/47218) 两处更新，现在可以在编译期省去探测器了。例如下面的配置会省略 system resource detector：

```yaml
dist:
  module: github.com/open-telemetry/opentelemetry-collector-releases/core
  name: otelcol
  description: OpenTelemetry Collector
  version: 0.163.1
  output_path: ./_build
  build_tags: 'omit_detector_system'
```

每个探测器都可以通过一个 `omit_` flag 禁用。这样 Collector 默认仍会包含所有探测器，保持与既有行为向后兼容。这为用户提供了很大的灵活性，但配置起来可能相当繁琐。下面这份配置禁用了当前所有可用的探测器：

```yaml
dist:
  name: otelcol-custom
  description: My Custom Collector
  version: 0.199.0
  build_tags: 'omit_detector_akamai,omit_detector_alibaba_ecs,omit_detector_aws_ec2,omit_detector_aws_ecs,omit_detector_aws_eks,omit_detector_aws_elastic_beanstalk,omit_detector_aws_lambda,omit_detector_azure,omit_detector_azure_aks,omit_detector_azure_appservice,omit_detector_azure_containerapps,omit_detector_azure_functions,omit_detector_azure_vm,omit_detector_consul,omit_detector_digitalocean,omit_detector_docker,omit_detector_dynatrace,omit_detector_env,omit_detector_gcp,omit_detector_heroku,omit_detector_hetzner,omit_detector_ibmcloud_classic,omit_detector_ibmcloud_vpc,omit_detector_k8s_api,omit_detector_kubeadm,omit_detector_openshift,omit_detector_openstack_nova,omit_detector_oraclecloud,omit_detector_scaleway,omit_detector_system,omit_detector_tencent_cvm,omit_detector_upcloud,omit_detector_vultr'
...
processors:
  - gomod:
      github.com/open-telemetry/opentelemetry-collector-contrib/processor/resourcedetectionprocessor
      v0.163.0
...
```

## 新的 OCB 配置

Collector 的 [v0.163.1 版本](https://github.com/open-telemetry/opentelemetry-collector-releases/releases/tag/v0.163.1)与 [ocb](https://github.com/open-telemetry/opentelemetry-collector-releases/releases/tag/cmd%2Fbuilder%2Fv0.163.1) 现在也支持用更少的配置过滤 resource detector。它遵循 Configuration schema 中的定义；下面的配置会移除所有探测器，只保留 `resource` 块中配置的那些：

```yaml
dist:
  name: otelcol-custom
  description: My Custom Collector
  version: 0.199.0
  resource:
    detection:
      detectors:
        - env:
        - system:
...
processors:
  - gomod:
      github.com/open-telemetry/opentelemetry-collector-contrib/processor/resourcedetectionprocessor
      v0.163.0
...
```

只把需要的探测器编译进来，就不会再为你不运行的环境拉入依赖。差别有多大？下面是用公开发布的 OpenTelemetry Collector Kubernetes 发行版 [manifest](https://github.com/open-telemetry/opentelemetry-collector-releases/blob/e3bd087aedd311e3b1a5cdbb4c4f82043f02f1f2/distributions/otelcol-k8s/manifest.yaml)，在使用与不使用上述 resource 配置两种情况下的结果：

```sh
$ ocb --config ./manifest.yaml
$ ls -alh ./_build/otelcol-k8s
-rwxr-xr-x@ 1 alexboten  alexboten   182M Oct 16 14:25 ./_build/otelcol-k8s

$ ocb --config ./manifest-less-detectors.yaml
$ ls -alh ./_build/otelcol-k8s-less-detectors
-rwxr-xr-x@ 1 alexboten  alexboten   147M Oct 16 14:30 ./_build/otelcol-k8s-less-detectors
```

二进制大约小了 20%，再比较两者的依赖，清单减少了 13 个包：

```sh
$ go version -m ./_build/otelcol-k8s | grep -w dep | sort > /tmp/deps-all-detectors.txt
$ go version -m ./_build/otelcol-k8s-less-detectors | grep -w dep | sort > /tmp/deps-less-detectors.txt
$ diff --suppress-common-lines /tmp/deps-all-detectors.txt /tmp/deps-less-detectors.txt
3d2
<       dep     cloud.google.com/go/compute     v1.72.0 h1:cwmwK/ADu7G1DNRN2Dt+qTpdg1hrAqzArBSmgSFumXE=
64d62
<       dep     github.com/digitalocean/go-metadata     v0.0.0-20250129100319-e3650a3df44b      h1:2EkxDInMJ3ii8mk8kZs0Qq75JpsvNOOoa5etBJluzbI=
178d175
<       dep     github.com/linode/go-metadata   v0.3.1  h1:F34TL9aF2qNDEViTOxFf9cXOMrdhckczVg3T80h1XZY=
228d224
<       dep     github.com/open-telemetry/opentelemetry-collector-contrib/internal/aws/ecsutil  v0.163.0        h1:U8O65C/kBbHdsFNfCU3PG8wDn3llm2TXJafCOw9HOA4=
330d325
<       dep     github.com/stretchr/objx        v0.5.3  h1:jmXUvGomnU1o3W/V5h2VEradbpJDwGrzugQQvL0POH4=
429,432d423
<       dep     go.opentelemetry.io/contrib/detectors/aws/elasticbeanstalk      v0.19.0 h1:U5lXYh/n93SXxBOvBp9B1e1AeC+Nc5j/VYna6cBP5qI=
<       dep     go.opentelemetry.io/contrib/detectors/azure/azureappservice     v0.19.0 h1:VKQWNR6IxVq9DyZxsGEciogNo8wQST3IeFw7Dp0jtV0=
<       dep     go.opentelemetry.io/contrib/detectors/azure/azurecontainerapps  v0.19.0 h1:jod9iGbB4p8smBQ0IRILOXq444KGnvBMHDJF6jqVDTo=
<       dep     go.opentelemetry.io/contrib/detectors/azure/azurefunctions     v0.19.0 h1:Dn5+LcOW0qvxP/2eNDZr3HA+RoJe3L/UhjwWAEFzPz0=
435,437d425
<       dep     go.opentelemetry.io/contrib/detectors/hetzner   v0.19.0 h1:bt2D4vPOIxDjgvZiBQ69UhMmWR7+K7TbXwv9c25+lQ4=
<       dep     go.opentelemetry.io/contrib/detectors/ibmcloud/vpc      v0.19.0 h1:jxs+/EjbVFUyPmqWWF/4FZ8mzdKrjcjTE9FLAuK8g/c=
<       dep     go.opentelemetry.io/contrib/detectors/vultr     v0.19.0 h1:xFmRazM+v0Kbk7YbkgeX5JajCL5HC+U6cGN3gbpow6k=
487d474
<       dep     google.golang.org/genproto      v0.0.0-20260715232425-e75dac1f907d      h1:C9v1o0/4quuhOAfmRXA2j+we0PqZIp8traLdeogF3Ms=
```

下图示意新老两种写法在 ocb 里的区别：

```
     旧写法：逐个 omit                       新写法：白名单

 build_tags:                            resource:
   'omit_detector_aws_ec2,                detection:
    omit_detector_aws_ecs,                  detectors:
    omit_detector_azure_vm,                   - env
    omit_detector_gcp,                        - system
    ...（33 项）'

             │                                      │
             ▼                                      ▼
┌─────────────────────────┐            ┌─────────────────────────┐
│ 默认包含全部            │            │ 只编译白名单里          │
│ detector，再逐个        │            │ 的 detector             │
│ 用 tag 减掉             │            │                         │
└────────────┬────────────┘            └────────────┬────────────┘
             │                                      │
             └──────────────────┬───────────────────┘
                                ▼
                 两种写法得到的都是约 147 MB 的精简二进制
```

## 试一试

把 ocb 更新到最新版本，在 manifest 里加上探测器过滤，然后重新构建。如果遇到问题，或者有进一步减少依赖的想法，请在 [opentelemetry-collector](https://github.com/open-telemetry/opentelemetry-collector) 仓库开 issue，或者到 [CNCF Slack](https://slack.cncf.io) 的 `#otel-collector-dev` 频道找我们。

---

## 总结

**关键结论**

- Go 的链接器只能剔除完全未被引用的代码，而这些 detector 都被 processor 的注册表引用着，因此全部进了二进制
- 这两个是 ocb 的默认配置
- 只要 detector 的 init() 或注册表引用了某个厂商 SDK 的类型，那些代码就必须进二进制

**行文脉络**

- Resource detector
- 使用 go build flags
- 新的 OCB 配置
- 试一试

*（本段由正文结构与核心要点自动整理。）*
