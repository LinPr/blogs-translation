# 用 Azure Pipelines 做负载测试

> 原文标题：Load testing with Azure Pipelines
> 原文链接：https://grafana.com/blog/load-testing-with-azure-pipelines/
> 发布日期：2020-05-29

---

## 核心要点

- 把 k6 负载测试塞进 Azure Pipelines 只需一份 `azure-pipelines.yml` 加一个 `k6-load-test@0` 任务，整个接入过程以分钟计。
- 一个最小可用的 k6 脚本包含三部分：一个 HTTP 请求、一段用 `stages` 描述的压力曲线（本例 10s 爬升到 15 VU、20s 保持、10s 回落）、一条阈值（本例 `http_req_duration: ['p(95)<250']`）。
- 阈值未达成时 k6 以非零退出码结束，Azure Pipelines 据此把该步骤判为失败，性能回归从此能卡住流水线。
- 云端执行只需在配置里加 `cloud: true`，脚本本身不用改；执行区域由 `ext.loadimpact.distribution` 指定，默认在弗吉尼亚北部（Ashburn）。
- 没权限装市场扩展时，可以改用官方 `grafana/k6` Docker 镜像，通过 `K6_CLOUD_TOKEN` 环境变量传令牌。

## 导读

性能回归往往要等到线上用户抱怨才被发现，这篇讲的是怎么把它提前到 CI 里。它给出一份可以直接抄的 k6 脚本——请求、压力曲线、SLO 阈值三件套——再把它挂进 Azure Pipelines，让阈值不达标直接失败构建。除了本地跑，它还讲了云端执行、按地理区域分散压力、夜间定时跑，以及装不了市场扩展时的 Docker 兜底方案。读完你能拿到一套最小闭环，也能看清哪些环节需要额外的权限或令牌。

---

*本文最初发表在 [k6.io](https://k6.io/)，作者是 Rafael Muñoz Cárdenas 和 Simon Aronsson。*

性能问题变贵的速度很快。原因五花八门：意料之外的流量高峰、某段实现不佳的代码变成瓶颈、或者网络组件配置错误。把负载测试和性能测试接进 CI 流水线，你就能尽早发现性能退化——大多数情况下，甚至早于它对生产环境的用户产生任何影响。

在这份指南里，我们会用 [Grafana k6](https://azure.microsoft.com/en-us/services/devops/pipelines/) 和 [Azure Pipelines](https://azure.microsoft.com/en-us/services/devops/pipelines/)，快速且毫不费力地起步。

**k6** 是一个免费开源的测试工具，用于对 API、微服务和网站做负载与性能测试。它给用户提供一个易用的 JavaScript 接口，让你用代码写负载与性能测试，从而能把测试顺滑地嵌进日常开发流程和工具链，而不用忍受点点点式的图形界面。

**Azure Pipelines** 是微软 Azure DevOps 产品里的[持续集成（CI）](https://en.wikipedia.org/wiki/Continuous_integration)与[持续交付（CD）](https://en.wikipedia.org/wiki/Continuous_delivery)服务。你可以用它持续地测试、构建源码，并按需把它部署到任意目标。和 k6 一样，它也是通过代码和标记来配置的。

> 💡 **译注**：k6 把测试写成代码、并且用退出码表达结果，这两点才是它能进 CI 的根本原因。图形化的压测工具通常把结论留在报告页面里，流水线无法判断「这次通过还是失败」；而 k6 的 `thresholds` 一旦不满足就直接以非零码退出，CI 只需要看退出码。这也解释了为什么这篇的写法是「先定阈值，再接流水线」——如果阈值定义不清楚，k6 在 CI 里就退化成「跑了一遍但没人看结果」的一步。

## 写你的第一个性能测试

通常最好不要一上来就按最终目标做设计。相反，先挑被测系统里一个孤立但有高价值的部分小步开始，等你摸熟了再迭代、再扩展。我们的测试由三部分组成：

1. 一个针对目标端点的 HTTP 请求。
2. 若干负载阶段（load stage），用来控制持续时间和虚拟用户数量。
3. 一个性能目标，或者说服务等级目标（SLO），用阈值（threshold）表达。

### 编写测试脚本

执行期间，每个虚拟用户会尽可能多地循环执行我们导出为 default 的那个函数，直到时间结束。现在这还不成问题，因为我们尚未配置负载；但为了避免之后把被测系统打爆，我们会加一个 sleep，让它在继续之前先等一秒。

```
import http from "k6/http";
import { sleep } from "k6";

export default function () {
	const res = http.get("https://test.k6.io");
	sleep(1);
}
```

### 配置负载

本指南里我们会创建一个 k6 测试，模拟在十秒内从 0 个虚拟用户（VU）逐步爬升到 15 个，然后 15 个虚拟用户保持 20 秒，最后在 10 秒内回落到 0 个虚拟用户。

```
import http from 'k6/http';
import { sleep } from 'k6';

export const options = {
  stages: [
    { duration: '10s', target: 15 },
    { duration: '20s', target: 15 },
    { duration: '10s', target: 0 },
  ],
};

export default function () {
  const res = http.get('https://test.k6.io');
  sleep(1);
}
```

这样一来，我们的测试平均大约每秒发出十个请求。由于被测端点使用 SSL，每个请求之前还会先有一个 OPTIONS 请求，所以 k6 显示的总平均值会在每秒 20 次左右。

下图是这个脚本的时间结构：

![k6 的 stages 把 40 秒测试拆成爬升、保持、回落三段，每段的 duration 与 target 共同决定 VU 数量随时间的变化。](/images/posts/grafana/426-load-testing-with-azure-pipelines/01-stages.svg)

### 表达你的性能目标

想在性能测试上做好，一个核心前提是定义清晰、可度量的**服务等级目标（SLO）**用来做对比。SLO 是保证被测系统可靠性的关键一环。

由于这些 SLO 常常单独或成组地构成与客户之间的**服务等级协议（SLA）**，确保协议被履行就至关重要，否则可能面临昂贵的赔偿。

阈值让你能清晰定义什么算测试成功、什么算失败。我们来给 `options` 对象加一条阈值：

```
import http from "k6/http";
import { sleep } from "k6";

export const options = {
	stages: [
		{ duration: "10s", target: 15 },
		{ duration: "20s", target: 15 },
		{ duration: "10s", target: 0 },
	],
	thresholds: {
		http_req_duration: ["p(95)<250"],
	},
};

export default function () {
	const res = http.get("https://test.k6.io");
	sleep(1);
}
```

在这个例子里，第 95 百分位响应时间必须低于 250 ms。如果响应时间更高，测试就会失败。阈值失败会导致非零退出码，CI 工具据此得知该步骤已失败、构建需要进一步关注。

> ℹ️ **阈值的灵活性**
>
> 阈值极其通用，你几乎可以对响应时间返回的任何数值聚合结果设置阈值。最常见的是最大值或第 95/99 百分位指标。更多细节请查阅我们的[阈值文档](https://docs.k6.io/docs/thresholds)。

继续之前，把这个脚本文件加入 git 并把改动提交到你的仓库。如果你本地装了 k6，可以在终端用命令本地跑一遍测试：`k6 run loadtest.js`。

## 在 Azure Pipelines 里跑测试

要在流水线里使用市场扩展，我们得先把它装进 Azure DevOps 组织。这可以直接在市场列表页完成。装好之后，我们就可以开始创建流水线配置了。

> ⚠️ **需要有安装市场扩展的权限**
>
> 推荐做法是使用市场扩展；但如果你出于某种原因用不了——比如没有安装扩展的权限——那么按后文所述改用 [Docker 镜像](https://k6.io/blog/integrating-load-testing-with-azure-pipelines/#using-the-official-docker-image)也同样好用。

### 本地执行

```
# azure-pipelines.yml

pool:
  vmImage: 'ubuntu-latest'

steps:
  - task: k6-load-test@0
    inputs:
      filename: 'YOUR_K6_TEST_SCRIPT.js'
```

我们会在运行最新可用 Ubuntu 版本的虚拟机上跑测试。要运行实际的负载测试，只需要一个步骤。

这一步的任务就是运行刚装好的 `k6-load-test` 扩展。此外我们给它传入测试脚本的文件名。这等价于在流水线虚拟机上执行 `k6 run YOUR_K6_TEST_SCRIPT.js`。

如果你的测试文件叫 `test.js` 并放在项目根目录，那么 `inputs` 这一段可以整个省掉。

别忘了把 `azure-pipelines.yml` 加入并提交到你的仓库。推送代码之后，到 Azure 面板里打开这次 git push 触发的那次任务。下面是成功执行的样子：

### 云端执行

云端执行在以下几种常见场景下很有用：

- 你想从一个或多个地理位置（load zone）发起测试。
- 你想跑高负载测试，需要的算力超过 CI 服务器能提供的量。
- 想自动获得结果分析。

在云端跑测试对用户是透明的，脚本不需要任何改动，只要在流水线配置里加上 `cloud: true`。

要让这个脚本工作，你需要从 [Grafana Cloud k6 拿到账户令牌](https://grafana.com/docs/grafana-cloud/k6/author-run/tokens-and-cli-authentication/?pg=load-testing-with-azure-pipelines&plcmt=in-text)并把它加为变量。Azure Pipeline 命令会把你的账户令牌作为 `K6_CLOUD_TOKEN` 环境变量传给 Docker 实例，k6 读取它来自动完成向 Grafana Cloud k6 的认证。

默认情况下，云服务会从弗吉尼亚北部（Ashburn）发起测试。不过我们会给之前的脚本加一点代码，用来选择另一个负载区域：

```
export const options = {
	// ...
	ext: {
		loadimpact: {
			name: "test.k6.io",
			distribution: {
				loadZoneLabel1: {
					loadZone: "amazon:ie:dublin",
					percent: 100,
				},
			},
		},
	},
};
```

这会把 100% 的虚拟用户放在爱尔兰。想了解更多负载区域选项，请看[这里](https://grafana.com/docs/grafana-cloud/k6/author-run/cloud-scripting-extras/load-zones/?pg=load-testing-with-azure-pipelines&plcmt=in-text)。

现在，我们建议你先在自己机器上试试怎么触发一次云测试。在终端执行下面的命令：

```
k6 login cloud
k6 cloud loadtest.js
```

做完这些，我们就可以 `git add`、`git commit`、`git push` 刚才的改动，并触发 CI 任务。

默认情况下，Azure Pipelines 的这个任务会打印 Grafana Cloud k6 中**测试结果的 URL**，你可以直接用这个链接跳到结果视图，做需要的人工分析。

我们建议你在前面那一步就把 k6 测试里的性能阈值定义好。如果阈值配置得当并且测试通过，那就没什么可担心的。

如果测试失败，你会想要去云端服务上查看测试结果，找出原因。

## 变体

### 定时运行（每夜构建）

一种常见的做法是在夜间用户不访问被测系统时跑一些负载测试。比如为了把较大的测试与其他类型的测试隔离开，或者为了定期生成性能报告。

下面第一个例子配置了一个每天 UTC 午夜触发的定时触发器，但只有在自上次运行以来 master 分支上的代码有变化时才会真正跑。

```
# azure-pipelines.yml

pool:
  vmImage: 'ubuntu-latest'

steps:
  - task: k6-load-test@0
    inputs:
      filename: 'YOUR_K6_TEST_SCRIPT.js'

schedules:
  - cron: '0 0 * * *'
    displayName: Daily midnight build
    branches:
      include:
        - master
```

### 使用官方 Docker 镜像

如果你出于任何原因不想用市场扩展，改用官方 Docker 镜像几乎同样简单。

```
# azure-pipelines.yml

pool:
  vmImage: 'ubuntu-18.04'

steps:
  - script: |
      docker pull grafana/k6
    displayName: Pull k6 image
  - script: |
      docker run -i \
        -e K6_CLOUD_TOKEN=$(K6_CLOUD_TOKEN) \
        -v `pwd`:/src \
        grafana/k6 \
        cloud /src/loadtest.js \
    displayName: Run cloud test
```

## 更多资源

- Azure DevOps 市场里的 [k6 负载测试扩展](https://marketplace.visualstudio.com/items?itemName=k6.k6-load-test)。
- GitHub 上 [k6 在 Azure Pipelines 中运行的完整示例](https://github.com/grafana/k6-example-azure-pipelines)。

## 小结

在 Azure Pipelines 里接入 k6 也就是几分钟的事。把性能测试纳入 CI/CD 流程之后，你就能识别并修正性能回归，持续满足 SLO 或 SLA 要求。

如果你是微软用户、正在为已被弃用的负载测试服务寻找替代品，我们建议你看看我们那篇把 k6 作为 Visual Studio Load Tests 替代方案的文章。

---

## 总结

- **接入成本极低，判断标准要自己定**：一个 marketplace 任务或一个 Docker 命令就能跑起来，但真正决定这套流程有用与否的是阈值——没有 `thresholds`，k6 在 CI 里只是一步无人查看的执行。
- **阈值失败 = 构建失败，这是整条链路的枢纽**：`p(95)<250` 这类表达式把「性能」翻译成 CI 能理解的布尔值加退出码，也是与 SLA 挂钩时唯一可自动化的部分。
- **本地执行够用就别急着上云**：CI 机器的算力决定了能压多高；只有需要多地域发起、或负载超出 CI 虚拟机能力时才需要 `cloud: true`。
- **云执行的两个隐性前提**：`K6_CLOUD_TOKEN` 必须作为流水线变量存在，且市场扩展需要组织级安装权限；缺权限时 Docker 镜像是等价路径，不是降级方案。
- **定时任务容易空转**：`schedules` 那条只在 master 有变更时才真的跑，配置它的时候要想清楚是想要「每天一份报告」还是「每次变更都测」。
