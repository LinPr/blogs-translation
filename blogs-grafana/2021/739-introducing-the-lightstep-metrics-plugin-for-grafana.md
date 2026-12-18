# 为 Grafana 引入 Lightstep Metrics 插件

> 原文标题：Introducing the Lightstep Metrics plugin for Grafana
> 原文链接：https://grafana.com/blog/introducing-the-lightstep-metrics-plugin-for-grafana/
> 发布日期：2021-09-08

---

## 核心要点

- Lightstep Metrics 插件用 `grafana-toolkit` 的 `plugin:create` 从模板起步，核心文件只有 5 个：`ConfigEditor.tsx`、`QueryEditor.tsx`、`datasource.ts`、`types.ts`、`plugin.json`。
- API key 存为 `secureJsonData`，由 Grafana 服务端加密后保存，浏览器再也读不到明文；查询请求经 data source proxy 注入 `Bearer` 头。
- 数据转换的关键决定是把「每序列一个 DataFrame」改成 **WideDataFrame**——所有序列共享单个 time 字段，显著加快面板渲染。
- 每个数值字段上挂 `links` 配置即可自动生成 Data Link，点击图表上的点跳转到 Lightstep 的 Change Intelligence。
- 插件源码在 GitHub 的 `lightstep/lightstep-metrics-datasource`，可直接作为写数据源插件的样板。

## 导读

这篇是 Lightstep 工程师对自家 Grafana 数据源插件的实现拆解，回答的是「把第三方指标 API 接进 Grafana，代码要写在哪几处、哪些坑必须绕开」。全文顺着一条查询的生命周期走：模板生成骨架、配置页收凭据、`datasource.ts` 发请求并转换、最后由 WideDataFrame 决定渲染性能，末尾再加上一条通往 Change Intelligence 的数据链接。读完你能拿到一个可复用的数据源插件骨架，理解 `secureJsonData` 与 data source proxy 的分工，也能判断自己转换数据时该选长表还是宽表。

---

*Chris Sackes 是 Lightstep 的软件工程师。他生为纽约人，热爱公共交通、建筑摄影和城市探险；过去五年一直在为各类应用打造令人愉悦的用户体验。*

Lightstep 强大的指标上报与分析能力现在对 Grafana 用户开放了。借助新的 [Lightstep Metrics 插件](https://grafana.com/grafana/plugins/lightstep-metrics-datasource/?pg=introducing-the-lightstep-metrics-plugin-for-grafana&plcmt=in-text)，你可以直接在 Grafana 实例里查看上报给 Lightstep 的指标数据。当你发现系统出现变化时，只需在图表上点击，就能跳转到 Lightstep 的 Change Intelligence 去查清是什么导致了这次变化。今天我们就来看看这个新工具是怎么做出来的。

## 编写插件

为了在 Grafana 里展示上报给 Lightstep 的指标数据，我们写了一个数据源插件。Grafana 数据源插件的工作方式是：先从外部数据源取回数据，再把数据转换成 Grafana 能理解的格式。Grafana 为开发这类插件提供了现成的资源，包括一份[教程](https://grafana.com/tutorials/build-a-data-source-plugin/?pg=introducing-the-lightstep-metrics-plugin-for-grafana&plcmt=in-text)和一套 [CLI 工具](https://github.com/grafana/grafana/tree/main/packages/grafana-toolkit)。成品插件的源码可以在 GitHub 的 [lightstep/lightstep-metrics-datasource](https://github.com/lightstep/lightstep-metrics-datasource) 查看。

我们用 `grafana-toolkit`，先从模板生成插件骨架，执行的是 `plugin:create` 命令，它会把起步所需的文件全部生成好：

- `ConfigEditor.tsx`：插件配置界面的 React 组件
- `QueryEditor.tsx`：编写图表查询的 React 组件
- `datasource.ts`：数据拉取与转换函数
- `types.ts`：插件共用的 TypeScript 类型定义
- `plugin.json`：插件的基本信息与元数据定义

## 使用 Configuration Editor

要向 Lightstep 的公共 API 请求指标数据，得先让用户把组织、项目、API key 这些信息配置到数据源里。Grafana 的 Configuration Editor 借助 `@grafana/ui` 包里的表单字段组件，提供了一整套标准化的 UI 输入元素。

出于安全考虑，API key 被当作敏感数据管理，用的是 Grafana 的 `secureJsonData` 机制。把 API key 的值保存为 secureJsonData 之后，Grafana 会先在服务端加密再存储。加密之后，API key 的值就不可能再从浏览器里读到了。Grafana 发出的查询请求会经过 [data source proxy](https://grafana.com/docs/grafana/latest/developers/plugins/add-authentication-for-data-source-plugins/?pg=introducing-the-lightstep-metrics-plugin-for-grafana&plcmt=in-text#authenticate-using-the-data-source-proxy)，由它在请求里带上 API key，用于向 Lightstep 公共 API 做认证。

Grafana 插件提供了好用的类型定义，用来声明配置编辑器里的值：

```typescript
/**
* These are options configured for each DataSource instance
*/
export interface LightstepDataSourceOptions extends DataSourceJsonData {
  orgName: string;
  projectName: string;
}

/**
* Value that is used in the backend, but never sent over HTTP to the frontend
*/
export interface LightstepSecureJsonData {
  apiKey?: string;
}
```

> 💡 **译注**：为什么要把 API key 拆进单独的 `secureJsonData` 类型，而不是塞进普通的 `jsonData`？因为这两个字段在 Grafana 里走的是两条完全不同的通道。`jsonData` 会随数据源配置一起被序列化、下发到浏览器，前端代码和任何能打开数据源设置页的人都看得到；`secureJsonData` 只在写入时上行一次，服务端加密落库，之后前端只能看到「已配置」这个状态，读不回原值。对应到插件 API 上，就是后端读 `.SecureJsonData`、前端读 `.JsonData`——所以 `LightstepSecureJsonData` 的类型注释特意写了 "never sent over HTTP to the frontend"。写第三方数据源插件时，凡是凭据、token、私钥，都应该走这条路。

## 查询 Lightstep API

配置好插件之后，就可以向 Lightstep 公共 API 发请求取指标数据了。在 `datasource.ts` 里，`query` 函数定义了取数与转换逻辑。在这个函数内部，我们把 Lightstep 返回的数据转换成 Grafana 能理解的格式。

真正完成取数的最后一步，是定义由服务端执行的数据源代理路由：

```json
{
  "path": "query",
  "url": "https://api.lightstep.com/public/v0.2/{{ .JsonData.orgName }}/projects/{{ .JsonData.projectName }}/telemetry/query_timeseries",
  "headers": [
    {
      "name": "Authorization",
      "content": "Bearer {{ .SecureJsonData.apiKey }}"
    },
    {
      "name": "Content-Type",
      "content": "application/json"
    }
  ]
}
```

![Lightstep Metrics 插件的查询链路：面板只负责生成查询，凭据由服务端代理拼进请求头，前端始终接触不到明文 API key。](/images/posts/grafana/739-introducing-the-lightstep-metrics-plugin-for-grafana/01-query-path.svg)

## 转成 WideDataFrame 以获得更好的性能

Lightstep 返回的指标数据，是按每条被请求的序列（query）排好序的时间戳数据集。

```yaml
data:
  attributes: {
    series: [
      { points: [[6, 123], [9, 124], [12, 125], …] },
      { points: [[17, 123], [24, 124], [19, 125], …] },
      ...
    ]
  }
```

要在 Grafana 里用这份指标数据，我们得把它转换成 DataFrame，具体来说是 WideDataFrame。使用 WideDataFrame 大幅提升了 Grafana 的图表渲染性能。WideDataFrame 让所有时间序列数据共享同一个 time 属性。因此我们不是为每条序列各建一个 DataFrame、各带一份 time 字段，而是把各序列的数据放在一起，只用一个 time 字段。

```json
[
  { type: FieldType.time, values: [123, 124, 125] },
  { type: FieldType.number, values: [6, 9, 12] },
  { type: FieldType.number, values: [17, 24, 19] },
  ...
]
```

![长表为每条序列复制一份时间轴，宽表让所有序列共用一个 time 字段，序列数越多差距越明显。](/images/posts/grafana/739-introducing-the-lightstep-metrics-plugin-for-grafana/02-wide-dataframe.svg)

## 点睛之笔：链接到 Change Intelligence

最后一个、可能也是最激动人心的改动，是让 Grafana 图表能够链接到 Lightstep 的 Change Intelligence 功能。为此，我们给数据源里的每条序列自动生成 [Data Links](https://grafana.com/docs/grafana/latest/linking/data-links/?pg=introducing-the-lightstep-metrics-plugin-for-grafana&plcmt=in-text)，做法是加上 `links` 配置：

```javascript
[
  {
    type: FieldType.number,
    values: [6, 9, 12],
    links: [
      {
        url: `https://app.lightstep.com/${projectName}/chart-relay?${query}`,
        targetBlank: true,
        title: 'View what changed in Lightstep',
      }
    ]
  },
  ...
]
```

这样配置之后，点击图形上的某个点，就会得到一个指向 Lightstep Change Intelligence 的自定义 URL 数据链接。

> 💡 **译注**：为什么把跳转链接挂在字段上而不是整个面板上？因为 Data Link 是按字段（field）声明的，Grafana 在渲染时会为每个数据点求值 `url`，并把当前点的值通过变量注入——这就是 `${query}` 能带上「你点的这一条序列」的原因。挂在面板上的链接只能跳到固定页面，挂在字段上才能做到「点哪个点、查哪条序列」。代价是要保证每条序列的 `links` 与它自己的字段一一对应，否则点 A 跳到 B。

## 下一步

想上手 Lightstep Metrics 插件，请查看[插件页面与文档](https://grafana.com/grafana/plugins/lightstep-metrics-datasource/?pg=introducing-the-lightstep-metrics-plugin-for-grafana&plcmt=in-text)。想进一步了解 Change Intelligence，可以读我们的[博客](https://lightstep.com/blog/announcing-lightsteps-change-intelligence)或看[演示](https://youtu.be/GGRAvY8_7Ps)。

---

## 总结

- **插件的职责边界很清晰**：Grafana 负责 UI 与渲染，插件只做两件事——把外部 API 的响应取回来、转换成 DataFrame。`query()` 里既不该处理认证，也不该关心图形长什么样。
- **凭据只能走 `secureJsonData` + data source proxy**：`jsonData` 会下发到浏览器，`secureJsonData` 不会。这条边界一旦越过，API key 就等于公开，而且前端代码里看不出问题。
- **WideDataFrame 是性能决定，不是风格偏好**：共享时间轴省掉的是 N 份时间字段和逐帧对齐的开销，序列越多收益越大；只有一条序列时差别几乎为零。
- **适用边界**：文中给出的数字是 2021 年的 `@grafana/ui` / `grafana-toolkit` 时代写法，`grafana-toolkit` 后来已被 `@grafana/create-plugin` 取代，`FieldType` 等 API 也有变化，照抄前先对照当前版本文档。
- **容易踩的坑**：Data Link 的 `url` 里 `${query}` 依赖字段级求值，字段与序列错位就会「点 A 查 B」；另外 `targetBlank` 只影响打开方式，不影响链接是否会带出上下文。

