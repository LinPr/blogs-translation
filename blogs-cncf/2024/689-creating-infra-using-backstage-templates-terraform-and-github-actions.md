# 用 Backstage 模板、Terraform 和 GitHub Actions 创建基础设施

> 原文标题：Creating infra using Backstage templates, Terraform and GitHub actions.
> 原文链接：https://www.cncf.io/blog/2024/01/29/creating-infra-using-backstage-templates-terraform-and-github-actions/
> 发布日期：2024-01-29
> 原文作者：Sagar Parmar

---

## 核心要点

- Backstage 是构建内部开发者门户（IDP）的开源平台，模板（Template）用四个 step 就能把「填表 → 生成仓库 → 跑 Terraform → 登记组件」串成一条自助链路。
- 模板文件结构接近 Kubernetes manifest，上手成本低；关键字段是 `apiVersion: scaffolder.backstage.io/v1beta3`、`kind: Template`、`spec.parameters`、`spec.steps`、`output.links`。
- 真正创建 AWS EC2 的不是 Backstage 本身，而是 `github:actions:dispatch` 触发的 GitHub workflow 里的 `terraform apply`——Backstage 只负责收集参数和编排。
- 四个 step 的动作分别是 `fetch:template`（渲染 `content/` 目录）、`publish:github`（建仓库并提交）、`github:actions:dispatch`（打 workflow）、`catalog:register`（把新组件写入软件目录）。
- 参数表单支持 `enum` 限定可选值（如 `t2.micro` / `t3.medium`）和 `RepoUrlPicker` 限定 `allowedHosts: github.com`，把「写错参数」的概率压到最低。

## 导读

这是一篇动手教程，回答的是「怎么让开发者不找 DevOps 也能自己拿到一台机器」。作者用一台 AWS EC2 做例子，完整走了一遍 Backstage Software Template 的四步链路：表单收集参数、渲染模板文件、开新仓库、触发 GitHub Actions 跑 Terraform，最后把生成的基础设施登记回软件目录。文中的模板 YAML 是可直接改的骨架，重点不在 Terraform 怎么写，而在于「参数从哪来、动作在哪配、结果怎么回填目录」。读完你能照着搭一条自己的自助式基础设施流水线。

---

*本文为社区投稿，原文首发于 [Medium](https://sagar-parmar.medium.com/creating-infra-using-backstage-templates-terraform-and-github-actions-15ca4a93b1a1)，作者 Sagar Parmar。*

## 引言

Backstage 是一个用于构建内部开发者门户（Internal Developer Portals，IDP）的开源平台。内部开发者门户扮演一站式入口的角色，提供所有资源的统一视图。IDP 让我们可以在同一个地方无缝地创建、管理、监控并记录软件资源。IDP 的首要目标是消除对 DevOps 与开发者之间「人工对接」的依赖。

下图是一次「创建 EC2」请求在 Backstage 里的完整调用链：

{{< figure src="/images/posts/cncf/689-creating-infra-using-backstage-templates-terraform-and-github-actions/01-scaffolder-flow.svg"
    caption="用户在 Backstage 填表后，Scaffolder 依次执行 publish:github 与 github:actions:dispatch，真正落地资源的是 GitHub Actions 里的 terraform apply，最后 catalog:register 把新组件登记回软件目录。" >}}

## 前置条件

1. Backstage 已经跑起来。如果需要部署 Backstage 的帮助，请参考这份[**入门指南**](https://backstage.io/docs/features/software-templates/)。
2. Backstage 已经与 GitHub 完成集成。
3. 一份可用的 Terraform 代码已经上传到 GitHub 仓库。
4. 已经创建用于执行该 Terraform 代码的 GitHub action 文件。

本文假定你具备 Terraform 和 GitHub Actions 的基本使用经验。示例中我们使用 GitHub 和 AWS，但你可以自由选择任何 CI/CD 工具和云厂商。

## 模板

Backstage 提供一个软件目录（software catalog），用来管理我们所有的软件资源，包括 CI-CD、文档、API、K8s、网站、微服务等等。要在软件目录里创建一个新组件（实体），我们需要模板。

模板文件的结构几乎与 Kubernetes manifest 一致。这种结构上的相似性，让熟悉 Kubernetes 的用户更容易上手 Backstage 模板。

下面这个 Backstage 模板可以用来在 AWS 上创建一台 EC2 实例。

```yaml
apiVersion: scaffolder.backstage.io/v1beta3
kind: Template
metadata:
  name: sagar
  title: Backstage automation
  description: creating ec2 using backstage and terraform.
spec:
  owner: guest
  type: service
```

```yaml
parameters:
  - title: backstage demo template
    required:
      - name
    properties:
      name:
        type: string
```

```yaml
steps:
  - id: test
    name: backstage-blog
    action: debug:log
    input:
      message: 'Hello, ${{ parameters.name }}!'
```

```yaml
output:
  links:
    - title: Open in catalog
      icon: catalog
      entityRef: ${{ steps['register'].output.entityRef }}
```

1. ***apiVersion: –*** 是必填字段，API 版本的最新取值是 `scaffolder.backstage.io/v1beta3`。
2. ***Kind: –*** template 是 Backstage 里的实体类型；要配置模板，就把 kind 的值设为 Template。
3. ***metadata: –*** 你写进 metadata 的信息会显示在模板卡片上。
4. ***spec: –*** 包含模板的所有者/所属组名称，以及模板类型——可以是 service、website、app 等任意值。
5. ***parameters: –*** 这些是你可以添加到模板里的选项列表，用于从用户那里收集信息。parameters 必须包含以下组成部分：
   **5.1.** ***title***：模板的标题；
   **5.2.** ***required***：在这里加上必填参数，用户就无法跳过；
   **5.3.** ***properties***：用于从用户处获取输入。
6. ***steps***：在这里定义模板执行时采取的动作。
7. ***output: –*** 这是模板文件里的最后一节。执行完 `steps` 中指定的所有动作后，这一部分才会运行。它用于展示模板执行结果，不过并非必填。

想进一步了解模板格式，可以看[***这里***](https://backstage.io/docs/features/software-catalog/descriptor-format)。

下图把一个 `template.yaml` 拆成五层看，除了 `apiVersion` / `kind`，剩下的就是「给谁看、要什么、做什么、回什么」：

{{< figure src="/images/posts/cncf/689-creating-infra-using-backstage-templates-terraform-and-github-actions/02-template-anatomy.svg"
    caption="template.yaml 的五个部分：metadata 决定模板卡片长什么样，spec.parameters 收集表单输入，spec.steps 是脚手架动作序列，output.links 把结果链接回填给用户。" >}}

> 💡 **译注**：为什么要把「建基础设施」放在 GitHub Actions 里跑、而不是让 Backstage 直接调 AWS API？因为 Backstage 的 Scaffolder 只做编排，本身不持有云凭证，也不该持有——把凭证留在 CI 系统里、把执行记录留在 workflow 日志里，既符合最小权限，也让每次创建都有可审计的痕迹。这也是 `github:actions:dispatch` 这个 action 存在的意义：它只是「按一下按钮」，真正干活的是已经配好权限的流水线。

## 部署自定义模板

现在看看我们为这个 demo 创建的这些文件。在我的 Backstage 代码里，我创建了一个目录 `ec2-demo/template`，在模板目录中创建了 `template.yaml` 文件。此外我还创建了一个 `content` 目录，在里面放了 2 个文件：`component-info.yaml`、`index.json` 和 `package.json`。

（原文此处配有一张截图：模板目录的文件结构。）

我在下面加上了 `component-info.yaml`、`index.json` 和 `package.json` 文件。在 `component-info.yaml` 里，我引用了存放 Terraform workflow 的那个 GitHub 仓库。

```yaml
apiVersion: scaffolder.backstage.io/v1beta3
kind: Template
metadata:
  name: create-ec2-instance
  title: Create an EC2 Instance
  description: Create an Instance to deploy your application
  tags: ['recommended']
spec:
  owner: guests
  type: service
  parameters:
    - title: EC2 Instance Creation
      required:
         - InstanceName
         - Region
         - InstanceType    
      properties:
        InstanceName:
          title: Instance Name.
          type: string
          description: Name of the Instnace to be created.
          ui:autofocus: true
          ui:options:
            rows: 5

        Region:
          title:  AWS Region
          type: string
          description: Name of the region where you want to create your create-ec2-instance eg:- us-east-1, ap-south-1 etc.

        InstanceType:
          title: Type of Instance.
          type: string
          description: Type of the instance that you want to deploy, for eg:- t2.medium, t3.medium etc.
          enum:
            - t2.medium
            - t2.small
            - t2.micro
            - t3.medium
        action:
          title: action
          type: string
          description: What action do you want to perform? Create or delete?
          enum:
            - apply
            - destroy

    - title: Choose a Repository Location
      required:
        - repoUrl
      properties:
        repoUrl:
          title: Location of the repository
          type: string
          ui:field: RepoUrlPicker
          ui:options:
            allowedHosts:
              - github.com

  steps:
# Getting the all the files/details from the template
    - id: fetch-base
      name: Fetching Details from content folder
      action: fetch:template
      input:
        url: ./content  # Location of the content directory where catlog-info.yaml file is present for the template
        values:
          name: ${{ parameters.InstanceName}}

# Publish the content of the current working directory to our github directory
    - id: publish
      name: Publishing Details
      action: publish:github
      input:
        allowedHosts: ['github.com']
        description: This repo is to create an ec2 instance ${{ parameters.InstanceName }} using backstage.
        repoUrl: ${{ parameters.repoUrl }}
        repoVisibility: public # or 'internal' or 'private'
        # defaultBranch: master

# Triggering CI-CD to create resource in our case github action. 
    - id: github-action
      name: Starting GitHub action
      action: github:actions:dispatch
      input:
        workflowId:  instance.yml # ID of GitHub action WorkFlow
        repoUrl: 'github.com?repo=aws-ec2&owner=sagar0419'
        branchOrTagName: 'master'
        workflowInputs:
          instanceName: ${{ parameters.InstanceName }}
          awsRegion: ${{ parameters.Region }}
          instanceType: ${{ parameters.InstanceType }}
          action: ${{ parameters.action }}

# Registering new component in the catalog of backstage.
    - id: register
      name: Registering the new Component 
      action: catalog:register
      input:
        repoContentsUrl: ${{steps['publish'].output.repoContentsUrl }}
        catalogInfoPath: '/component-info.yaml' # where the info of the catalog is stored.

# Output links  are displayed to the user after the template execution.
  output:
    links:
      - title: Repository
        url: ${{ steps['publish'].output.remoteUrl }}
      - title: Open in catalog
        icon: catalog
        entityRef: ${{ steps['register'].output.entityRef }}
```

添加完这些文件后，打开 `app-config.yaml`，在 `catalog` 一节下插入模板路径，如下方截图所示。请按你的实际需求调整目标路径。

（原文此处配有一张截图：`app-config.yaml` 里 `catalog` 一节的模板路径配置。）

添加路径之后，执行 `yarn dev` 命令。现在在 Backstage 门户的 `Create` 选项下，你就能看到刚创建的模板。

在 `template.yaml` 文件的 parameter 部分，我添加了 instanceName、region 和 instanceType。打开这个 ec2-template 时，它会要求你填入这些值。

（原文此处配有一张截图：模板的参数填写页面。）

填好值之后，下一页会要求你填写仓库名和所有者。仓库名可以随便取，你在这里写什么名字，模板就会在 GitHub 上创建一个同名仓库。所有者可以是 Backstage 的 group 或者用户。

（原文此处配有一张截图：仓库位置选择页面。）

所有信息填完后，模板会让你核对自己提交的内容。

（原文此处配有一张截图：提交前的核对页面。）

核对无误后点击 `Create`。生成目录需要几秒钟。在后台，Backstage 会触发 GitHub workflow。这个 workflow 会执行 `terraform apply` 命令，进而创建一台 EC2 实例。下面是 GitHub action 的截图。

（原文此处配有一张截图：GitHub workflow 文件。）

如果你查看 GitHub action Job 的状态，就能看到当前 job 的状态与进度。

（原文此处配有一张截图：GitHub Action 的运行状态。）

回到 Backstage UI，你会看到目录已经创建好了。

（原文此处配有一张截图：模板执行完成后的输出窗口。）

完成后你可以点目录链接，它会带你进入刚创建的目录页面。

（原文此处配有一张截图：新建的软件目录页面。）

在这里你会看到一个 CI-CD 选项，在该选项下可以查看 GitHub workflow job 的状态/进度。

（原文此处配有一张截图：目录页面里的 CI-CD 选项。）

流水线结束后，你的 EC2 实例就跑起来了。

## 小结

在这篇文章里，我们看到了如何用 Backstage 模板创建一台 AWS EC2 实例。你也可以用模板在任何地方拉起基础设施、创建部署应用的 CI-CD 流水线等等。

希望这篇文章对你有帮助也有意思。我很想听听你对这篇文章的想法，欢迎在 [**Twitter**](https://twitter.com/sagarrajput27) 或 [**LinkedIn**](https://www.linkedin.com/in/sagar-parmar-834403a6/) 上和我聊聊。

## 总结

- **分工是这套方案的关键**：Backstage 负责「人」的入口（表单、目录、可发现性），GitHub Actions 负责「机器」的执行（凭证、日志、可审计），Terraform 负责「状态」。三者职责不重叠，才让整条链路可维护。
- **模板的四个 step 各有明确产出**：`fetch:template` 渲染文件、`publish:github` 建仓库、`github:actions:dispatch` 触发流水线、`catalog:register` 回填目录；漏掉最后一个，创建出来的资源在门户里就「查无此物」。
- **参数校验要放在表单层**：`enum` 限定机型、`RepoUrlPicker` 的 `allowedHosts` 限定仓库来源，能在用户点 Create 之前就挡住大部分错误配置，比在 Terraform 里报错要快得多。
- **易踩的坑**：`workflowId` 必须与仓库里 workflow 文件名完全一致；`repoUrl` 在 `publish:github` 步骤用的是用户选的值，而在 dispatch 步骤里写的是固定仓库（示例中为 `github.com?repo=aws-ec2&owner=sagar0419`），两者不是同一个仓库——照着抄时务必改掉。
- **适用边界**：这套模式适合「结构固定、参数有限」的资源（EC2、数据库实例、脚手架仓库）；如果资源之间的关系复杂、需要多步审批或跨账号编排，就得把逻辑下沉到流水线里，模板只保留入口。
