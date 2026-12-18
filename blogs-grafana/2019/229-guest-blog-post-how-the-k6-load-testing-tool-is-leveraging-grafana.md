# 客座博客：k6 负载测试工具如何借助 Grafana

> 原文标题：Guest Blog Post: How the k6 Load Testing Tool Is Leveraging Grafana
> 原文链接：https://grafana.com/blog/guest-blog-post-how-the-k6-load-testing-tool-is-leveraging-grafana/
> 发布日期：2019-07-23
> 原文作者：Robin Gustafsson（Load Impact）

---

## 核心要点

- k6 于 2017 年 2 月开源，三条设计原则是「测试即代码」（JavaScript）、命令行应用、自动化原生（易接入 CI/CD）。
- 选型时明确不自己造全套：k6 只负责产生负载与时序指标，存储交给 InfluxDB，可视化交给 Grafana，`k6 run -o influxdb=<URL>` 一条参数即可打通。
- 社区已贡献多套 k6 dashboard（2587、4411、8156），这也是 k6 团队看重 Grafana 的原因之一：测试结果能通过友好界面扩散到研发之外的角色。
- 商业模式是「开源 k6（AGPL）+ SaaS」：压测要产生大量合成流量、需要很多服务器，托管这部分基础设施即产品。
- k6 与 Grafana 的分工边界很清楚：k6 不解决结果存储与长期查询，InfluxDB + Grafana 补的正是这一层。

## 导读

这篇是 Load Impact 的 Robin Gustafsson 写给 Grafana 博客的客座文章，讲 k6 这个负载测试工具为什么长成现在这个样子，以及它为什么把可视化交给了 Grafana。文章交代了 k6 的三条设计原则、技术栈的选型理由（为什么是 InfluxDB 而不是自研），并给出了从安装、写测试到把结果流进 InfluxDB 再打开 dashboard 的完整路径。读完你能独立跑通一次带可视化的压测，也能理解「开源工具 + 商业托管」这种模式在可观测性/测试领域为什么反复出现。

---

和 Grafana Labs 一样，我的公司 [Load Impact](https://loadimpact.com/) 也是建立在开源之上的。当我们开始做 [k6 负载测试工具](https://k6.io/)时，就很清楚要提供一套纯开源的栈。

过去 15 年里，我们大部分时间都在做性能测试。几年前看市场时，我们看到大量商业和开源工具，但它们大多不是太简单就是太复杂。而且，没有任何一个工具是专门为开发者设计的。所以我们看到了一个大机会：做一个面向开发者日常工作流与习惯的工具，既能跑简单测试，又能在需要时扩展。

## 为开发者而做的工具

我们在 2017 年 2 月推出了开源 k6，带有这些对开发者友好的特性：

1. **测试就是代码。** 你写的测试用例全部是 JavaScript，这是很多开发者非常熟悉的语言。市面上很多其他工具要么用一种晦涩的脚本语言，要么基于图形界面（GUI），这意味着你的表达能力被削弱，而且对 GUI 工具来说，产出物没法可靠地做版本控制。
2. **它是命令行应用。** 我们用了现代的命令行界面，用起来和其他 DevOps 工具一致。
3. **工具是自动化原生的。** 我们内建了让它可以轻松嵌入 CI/CD 流水线的能力，这在你想把测试自动化时也是必需的。

## 用 Grafana 做可视化

我们选择开源栈，是因为很多开发者喜欢并且期待这个选项。而且我们知道不想把整个东西都自己造——测试我们很懂，但其他部分未必是专家。所以我们决定借助 InfluxDB，它非常适合我们的工具产出的时序指标。

Grafana 是我们自己一直在用的，也知道它是开发者可视化时序数据时事实上的标准。它和 InfluxDB 配合得也非常好，所以是自然的选择。

我觉得 Grafana 好的一点是：你能做出非常灵活的 dashboard 和可视化，但它依然很好用。这也正是我们在 k6 上追求的东西。

工具发布之后，我们开始听到用户反馈：他们喜欢用 Grafana 看自己跑的测试结果，也喜欢通过那些易用的 dashboard 把数据开放给组织里的其他部门。

社区成员做并发布了这些出色的 k6 dashboard：

- [k6 Load Testing Results](https://grafana.com/grafana/dashboards/2587)，作者 Dave Cadwallader
- [k6 Load Testing Results](https://grafana.com/grafana/dashboards/4411)，作者 Stian Øvrevåge
- [k6 Load Testing Results](https://grafana.com/grafana/dashboards/8156)，作者 cyaiox

## k6 是怎么工作的

把 k6 和 InfluxDB、Grafana 一起用很直接。下面我假设你已经跑着 InfluxDB 和 Grafana；如果没有，可以看我们放在 k6 GitHub 仓库里的[这个 Docker Compose 文件](https://github.com/loadimpact/k6/blob/master/docker-compose.yml)，快速把测试环境跑起来。

1. **安装 k6**

我们为 Linux、Mac 和 Windows 提供了[原生安装说明](https://docs.k6.io/docs/installation)。也有可以用 `docker pull loadimpact/k6` 拉取的 Docker 镜像。下面我假设 k6 已经装在你的系统上。

1. **写一个测试**

装好 k6 之后，你需要用 JavaScript 写一个测试用例。我用下面这个例子去打我们的[测试 API](https://test-api.loadimpact.com/)：

> 💡 **译注**：原文这里的内嵌代码块在现行页面中已经丢失（当年是嵌入的代码片段，现在只剩一张空段落）。下面这段是按 k6 当时的标准写法重构的最小示例，用于说明「测试即代码」长什么样：`options` 里的 `vus`/`duration` 控制并发与时长，`export default function` 是每个虚拟用户反复执行的函数体。它体现的是结构，不必当作原文逐字内容。

```javascript
import http from 'k6/http';
import { check, sleep } from 'k6';

export let options = {
  vus: 10,
  duration: '30s',
};

export default function () {
  let res = http.get('https://test-api.loadimpact.com/');
  check(res, { 'status was 200': (r) => r.status == 200 });
  sleep(1);
}
```

1. **跑测试**

跑测试时，k6 会拿这份脚本，按照你在 `options` 里的指示逐步增加并发用户数。用 `k6 run <FILENAME>` 启动测试。下面是默认情况下跑测试时终端输出的截图：

![k6 默认的终端输出](https://a-us.storyblok.com/f/1022730/9d4f06d71c/k6_output.png)

好，这就是控制台输出。现在我们把 InfluxDB 也配成输出端；这样 k6 会在测试执行过程中把结果流式写入 InfluxDB。

用 `k6 run -o influxdb=<URL_TO_INFLUXDB> <FILENAME>` 指定 InfluxDB 作为输出。

我用了上面提到的那张社区贡献的 dashboard，作者是 [Dave Cadwallader](https://www.geekdave.io/)——顺便说一句，他在 GrafanaCon 上讲过[怎么教自己孩子用 Grafana](https://www.youtube.com/watch?v=Xj-TwAZtWHQ)，非常精彩！

下图是这条链路的全貌：

![k6 只负责产生负载和指标，InfluxDB 负责存时序数据，Grafana 负责查询与展示——三者靠一个 -o influxdb 参数串起来。](/images/posts/grafana/229-guest-blog-post-how-the-k6-load-testing-tool-is-leveraging-grafana/01-k6-pipeline.svg)

## 商业开源

除了以 AGPL 许可发布的开源 k6，我们还做了一个 SaaS 产品，让组织不必自己管理基础设施和结果存储。跑负载测试时你需要产生大量合成流量，通常需要很多服务器。我们要做的就是替你把这份管理工作跑起来。这类似 Grafana Labs 的模式：一个开源工具，加上一个相关的商业产品。

现在的开发节奏相当快。很多公司有数百甚至数千名开发者同时推代码。我们想帮你确认：在这样的代码流速下，系统在到达终端用户时性能没有受损。我们决心让 k6 成为开发者同行的首选工具。

想了解更多 k6 的信息，访问 [k6.io](https://k6.io/)；想看我们基于它构建的 SaaS 产品，去 [loadimpact.com](https://loadimpact.com/)。

## 总结

- k6 的定位差异来自「测试即代码」：用 JavaScript 写用例，天然可以进版本库、进 CI，这是它区别于 GUI 压测工具的根本点。
- 技术栈是刻意做减法的结果：k6 只做负载生成与指标产出，存储和可视化分别交给 InfluxDB 和 Grafana，避免在自己不擅长的领域造轮子。
- 打通只需一个参数：`k6 run -o influxdb=<URL>`，之后在 Grafana 里导入社区 dashboard 即可看到结果。
- 「开源工具 + 托管服务」是这类基础设施产品的常见形态：开源解决采用门槛，SaaS 解决压测所需的机器规模与结果存储。
- 注意边界：InfluxDB 适合短周期的测试结果，长期、大规模的结果留存与跨测试对比并不在本文讨论范围内；文中 dashboard ID（2587/4411/8156）属于 2019 年的社区版本，导入后可能仍需按当前 Grafana 版本调整。
