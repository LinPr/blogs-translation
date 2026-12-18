# 如何用 Argo CD 配置 Grafana Cloud 中的 Kubernetes Monitoring

> 原文标题：How to use Argo CD to configure Kubernetes Monitoring in Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-use-argo-cd-to-configure-kubernetes-monitoring-in-grafana-cloud/
> 发布日期：2023-05-24

---


## 核心要点

- 3. Git 仓库将作为 Kubernetes 资源的唯一事实来源（single source of truth）来维护
- 1. 你会用基于 GitOps 的方式来管理 Grafana Cloud Kubernetes Monitoring 方案所需的资源
- 2. 在受控环境中修改 Grafana Agent 的配置与资源会更容易
- 1. 在 Git 仓库中创建一个文件夹（本文中我们创建一个名为 kubernetes-monitoring 的文件夹）
- 自从去年 Grafana Cloud 中的 Kubernetes Monitoring 发布以来，我们陆续引入了高度可定制的仪表盘以及强大的分析特性

## 导读

自从去年 Grafana Cloud 中的 [Kubernetes Monitoring 发布](https://grafana.com/blog/2022/07/13/introducing-kubernetes-monitoring-in-grafana-cloud/?pg=how-to-use-argo-cd-to-configure-kubernetes-monitoring-in-grafana-cloud&plcmt=in-text)以来，我们陆续引入了高度可定制的仪表盘以及强大的[分析特性](https://grafana.com/blog/2022/10/25/how-to-monitor-the-health-and-resource-usage-of-kubernetes-nodes-in-grafana-cloud/?pg=how-to-use-argo-cd-to-configure-kubernetes-monitoring-in-grafana-cloud&plcmt=in-text)。我们也一直着力让你在集群舰队（fleet）中监控与[管理资源利用率](https://grafana.com/blog/2023/03/03/how-to-optimize-resource-utilization-with-kubernetes-monitoring-for-grafana-cloud/?pg=how-to-use-argo-cd-to-configure-kubernetes-monitoring-in-grafana-cloud&plcmt=in-text)变得更简单、更高效。（全文分 9 个小节展开。）

---

但在使用 Kubernetes Monitoring 时，有什么简单办法能把资源*添加*到集群里？ArgoCD 已成为实现 GitOps 工作流的既定工具，它简化了部署与管理 Kubernetes 资源的过程。如果你正用 [Argo CD](https://argoproj.github.io/cd/) 管理 Kubernetes 部署，就可以轻松让 Grafana Cloud 的 Kubernetes Monitoring 方案与你的集群协同工作。

本文我们将带你走一遍如何用 Argo CD 在 Grafana Cloud 中配置 Kubernetes Monitoring。

> 💡 **译注**：**GitOps** 的核心是把「集群应该长什么样」写成声明式清单放进 Git，再由一个控制器持续把集群实际状态收敛到 Git 中声明的状态。Argo CD 就是这类控制器：它 watch Git 仓库，一旦发现漂移（drift）就自动同步。这对可观测性组件尤其有价值——agent 的 ConfigMap、StatefulSet、DaemonSet、RBAC 全都变成可评审、可回滚、可审计的代码。

## 什么是 Argo CD？

Argo CD 是一个声明式的开源 GitOps 持续交付工具，帮助把应用部署到 Kubernetes 集群的过程自动化。它提供了一种集中、标准化的方式来管理大型复杂环境中的 Kubernetes 资源。借助 Argo CD，用户可以通过 Git 仓库轻松管理自己的 Kubernetes 资源与应用，从而实现版本控制与可审计性。

Argo CD 的关键特性与能力包括：可手动或自动地把应用部署到 Kubernetes 集群；把应用状态自动同步到当前版本的声明式配置；提供 Web 用户界面与命令行界面；以及检测并修复配置漂移（configuration drift）。它还具备基于角色的访问控制（RBAC），支持多集群管理、与多种提供方的单点登录（SSO），并支持触发动作的 webhook。

## 为什么要把 Argo CD 与 Grafana Cloud 的 Kubernetes Monitoring 搭配使用？

Grafana Cloud 中的 Kubernetes Monitoring 通过以下几点简化对 Kubernetes 舰队的监控：

- 部署 Grafana Agent，并带有实用的默认值来采集指标，从而有助于 Cardinality 管理（cardinality management）。
- 提供定制查询以采集有用的日志。
- 提供预配置的仪表盘、告警规则与记录规则，供用户接入现有基础设施。

但在 Grafana Cloud 中部署 Kubernetes Monitoring 所需资源仍有一些手工工作。用户必须复制配置并运行命令，这些内容在 Grafana Cloud 中都有说明。虽然做起来足够简单，但这个过程很快就会变得容易出错，尤其是在更大、更复杂、多个团队可能跨多个集群部署资源的环境中。而且每处改动都必须人工验证并部署到每个集群。

因此，像 Argo CD 这样的 GitOps 工具能帮助自动化 Kubernetes 资源部署。Argo CD 采用声明式的 GitOps 方式来管理 Kubernetes 资源，实现跨多个集群的自动化、标准化部署。这种方式不仅节省时间，还降低了部署出错与配置不一致的风险。

用 Argo CD 部署 Kubernetes Monitoring 有三个关键优势：

1. 你会用基于 GitOps 的方式来管理 Grafana Cloud Kubernetes Monitoring 方案所需的资源。
2. 在受控环境中修改 Grafana Agent 的配置与资源会更容易。
3. Git 仓库将作为 Kubernetes 资源的唯一事实来源（single source of truth）来维护。

## 用 Grafana Cloud 配置 Argo CD 的前置条件

开始之前，请确认以下条件已满足：

- Argo CD 已在你的 Kubernetes 集群中安装并运行
- 有一个 Git 仓库用于存放配置文件
- 有一个 Grafana Cloud 账号（你现在就可以[免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！）

## 指标与事件：部署 Grafana Agent 的 ConfigMap 与 StatefulSet

### 创建 Grafana Agent ConfigMap

*注意：默认抓取间隔设为 60s。抓取间隔低于 60s 可能导致成本上升（DPM > 1）。了解更多请参见我们的* *[active series 与 DPM 文档](https://grafana.com/docs/grafana-cloud/fundamentals/active-series-and-dpm/?pg=blog&plcmt=body-txt)**。*

把 `${NAMESPACE}` 替换为你的命名空间，`${METRICS_USERNAME}` 替换为 Prometheus Instance ID，`${PROMETHEUS_URL}` 替换为该 Prometheus 实例的 push endpoint URL，`${LOGS_USERNAME}` 替换为 Loki Username，`${LOKI_URL}` 替换为该 Loki 实例的 push endpoint URL，`${GRAFANA_CLOUD_API_KEY}` 替换为你的 Grafana Cloud API Key。

把下面的脚本粘贴到你的 shell 中运行，创建指标用的 Agent ConfigMap 配置文件。

```
cat >> metrics.yaml <<'EOF'
apiVersion: v1
kind: ConfigMap
metadata:
 name: grafana-agent
 namespace: ${NAMESPACE}
data:
 agent.yaml: |
   metrics:
     wal_directory: /var/lib/agent/wal
     global:
       scrape_interval: 60s
       external_labels:
         cluster: cloud
     configs:
     - name: integrations
       remote_write:
       - url: ${PROMETHEUS_URL}
         basic_auth:
           username:${METRICS_USERNAME}
           password:${GRAFANA_CLOUD_API_KEY}
       scrape_configs:
       - bearer_token_file: /var/run/secrets/kubernetes.io/serviceaccount/token
         job_name: integrations/kubernetes/cadvisor
         kubernetes_sd_configs:
             - role: node
         metric_relabel_configs:
             - source_labels: [__name__]
               regex: container_fs_writes_bytes_total|container_memory_working_set_bytes|kube_statefulset_metadata_generation|kubelet_pod_worker_duration_seconds_bucket|container_memory_rss|kube_pod_owner|cluster:namespace:pod_cpu:active:kube_pod_container_resource_requests|container_cpu_cfs_periods_total|kubelet_pleg_relist_interval_seconds_bucket|kube_statefulset_status_update_revision|container_fs_writes_total|kube_pod_container_resource_requests|kube_deployment_metadata_generation|kubelet_certificate_manager_server_ttl_seconds|kube_node_status_allocatable|kubelet_running_pod_count|volume_manager_total_volumes|kube_pod_container_resource_limits|kube_persistentvolumeclaim_resource_requests_storage_bytes|rest_client_requests_total|kubelet_volume_stats_inodes_used|kube_job_status_start_time|node_namespace_pod_container:container_cpu_usage_seconds_total:sum_irate|container_memory_cache|node_namespace_pod_container:container_memory_swap|container_fs_reads_bytes_total|kube_horizontalpodautoscaler_status_current_replicas|kubelet_pod_start_duration_seconds_count|cluster:namespace:pod_cpu:active:kube_pod_container_resource_limits|namespace_workload_pod|kubelet_running_containers|kubernetes_build_info|kube_node_status_condition|node_namespace_pod_container:container_memory_cache|kubelet_cgroup_manager_duration_seconds_bucket|kube_pod_status_phase|container_network_transmit_packets_dropped_total|kubelet_runtime_operations_errors_total|kube_statefulset_status_current_revision|container_memory_swap|kubelet_volume_stats_capacity_bytes|process_cpu_seconds_total|kube_daemonset_status_desired_number_scheduled|kube_deployment_status_replicas_available|machine_memory_bytes|kube_node_info|kubelet_running_pods|kubelet_server_expiration_renew_errors|container_cpu_usage_seconds_total|namespace_workload_pod:kube_pod_owner:relabel|container_network_transmit_packets_total|go_goroutines|kube_pod_container_status_waiting_reason|kube_horizontalpodautoscaler_spec_min_replicas|kube_job_failed|kube_horizontalpodautoscaler_spec_max_replicas|kube_daemonset_status_current_number_scheduled|namespace_memory:kube_pod_container_resource_requests:sum|kubelet_node_name|kube_statefulset_replicas|namespace_cpu:kube_pod_container_resource_limits:sum|cluster:namespace:pod_memory:active:kube_pod_container_resource_requests|kube_statefulset_status_observed_generation|container_network_transmit_bytes_total|kubelet_volume_stats_available_bytes|kubelet_certificate_manager_client_ttl_seconds|kubelet_runtime_operations_total|node_namespace_pod_container:container_memory_rss|kubelet_pleg_relist_duration_seconds_bucket|storage_operation_errors_total|kubelet_certificate_manager_client_expiration_renew_errors|kube_pod_info|process_resident_memory_bytes|kubelet_pleg_relist_duration_seconds_count|kube_daemonset_status_number_misscheduled|container_network_receive_packets_dropped_total|node_filesystem_size_bytes|kube_statefulset_status_replicas_ready|kube_deployment_status_replicas_updated|kube_deployment_status_observed_generation|kube_deployment_spec_replicas|kube_statefulset_status_replicas_updated|node_quantile:kubelet_pleg_relist_duration_seconds:histogram_quantile|kube_namespace_status_phase|node_namespace_pod_container:container_memory_working_set_bytes|kubelet_pod_start_duration_seconds_bucket|cluster:namespace:pod_memory:active:kube_pod_container_resource_limits|kubelet_volume_stats_inodes|kube_daemonset_status_updated_number_scheduled|kube_replicaset_owner|container_network_receive_bytes_total|namespace_cpu:kube_pod_container_resource_requests:sum|container_fs_reads_total|kube_node_status_capacity|kube_node_spec_taint|storage_operation_duration_seconds_count|kubelet_pod_worker_duration_seconds_count|kube_resourcequota|node_filesystem_avail_bytes|kubelet_cgroup_manager_duration_seconds_count|kube_horizontalpodautoscaler_status_desired_replicas|namespace_memory:kube_pod_container_resource_limits:sum|container_cpu_cfs_throttled_periods_total|kubelet_node_config_error|kube_job_status_active|kube_daemonset_status_number_available|kube_statefulset_status_replicas|container_network_receive_packets_total|kube_pod_status_reason|kubelet_running_container_count|kube_namespace_status_phase|container_cpu_usage_seconds_total|kube_pod_status_phase|kube_pod_start_time|kube_pod_container_status_restarts_total|kube_pod_container_info|kube_pod_container_status_waiting_reason|kube_daemonset.*|kube_replicaset.*|kube_statefulset.*|kube_job.*|kube_node.*|node_namespace_pod_container:container_cpu_usage_seconds_total:sum_irate|cluster:namespace:pod_cpu:active:kube_pod_container_resource_requests|namespace_cpu:kube_pod_container_resource_requests:sum|node_cpu.*|node_memory.*|node_filesystem.*
               action: keep
         relabel_configs:
             - replacement: kubernetes.default.svc.cluster.local:443
               target_label: __address__
             - regex: (.+)
               replacement: /api/v1/nodes/${1}/proxy/metrics/cadvisor
               source_labels:
                 - __meta_kubernetes_node_name
               target_label: __metrics_path__
         scheme: https
         tls_config:
             ca_file: /var/run/secrets/kubernetes.io/serviceaccount/ca.crt
             insecure_skip_verify: false
             server_name: kubernetes
       - bearer_token_file: /var/run/secrets/kubernetes.io/serviceaccount/token
         job_name: integrations/kubernetes/kubelet
         kubernetes_sd_configs:
             - role: node
         metric_relabel_configs:
             - source_labels: [__name__]
               regex: container_fs_writes_bytes_total|container_memory_working_set_bytes|kube_statefulset_metadata_generation|kubelet_pod_worker_duration_seconds_bucket|container_memory_rss|kube_pod_owner|cluster:namespace:pod_cpu:active:kube_pod_container_resource_requests|container_cpu_cfs_periods_total|kubelet_pleg_relist_interval_seconds_bucket|kube_statefulset_status_update_revision|container_fs_writes_total|kube_pod_container_resource_requests|kube_deployment_metadata_generation|kubelet_certificate_manager_server_ttl_seconds|kube_node_status_allocatable|kubelet_running_pod_count|volume_manager_total_volumes|kube_pod_container_resource_limits|kube_persistentvolumeclaim_resource_requests_storage_bytes|rest_client_requests_total|kubelet_volume_stats_inodes_used|kube_job_status_start_time|node_namespace_pod_container:container_cpu_usage_seconds_total:sum_irate|container_memory_cache|node_namespace_pod_container:container_memory_swap|container_fs_reads_bytes_total|kube_horizontalpodautoscaler_status_current_replicas|kubelet_pod_start_duration_seconds_count|cluster:namespace:pod_cpu:active:kube_pod_container_resource_limits|namespace_workload_pod|kubelet_running_containers|kubernetes_build_info|kube_node_status_condition|node_namespace_pod_container:container_memory_cache|kubelet_cgroup_manager_duration_seconds_bucket|kube_pod_status_phase|container_network_transmit_packets_dropped_total|kubelet_runtime_operations_errors_total|kube_statefulset_status_current_revision|container_memory_swap|kubelet_volume_stats_capacity_bytes|process_cpu_seconds_total|kube_daemonset_status_desired_number_scheduled|kube_deployment_status_replicas_available|machine_memory_bytes|kube_node_info|kubelet_running_pods|kubelet_server_expiration_renew_errors|container_cpu_usage_seconds_total|namespace_workload_pod:kube_pod_owner:relabel|container_network_transmit_packets_total|go_goroutines|kube_pod_container_status_waiting_reason|kube_horizontalpodautoscaler_spec_min_replicas|kube_job_failed|kube_horizontalpodautoscaler_spec_max_replicas|kube_daemonset_status_current_number_scheduled|namespace_memory:kube_pod_container_resource_requests:sum|kubelet_node_name|kube_statefulset_replicas|namespace_cpu:kube_pod_container_resource_limits:sum|cluster:namespace:pod_memory:active:kube_pod_container_resource_requests|kube_statefulset_status_observed_generation|container_network_transmit_bytes_total|kubelet_volume_stats_available_bytes|kubelet_certificate_manager_client_ttl_seconds|kubelet_runtime_operations_total|node_namespace_pod_container:container_memory_rss|kubelet_pleg_relist_duration_seconds_bucket|storage_operation_errors_total|kubelet_certificate_manager_client_expiration_renew_errors|kube_pod_info|process_resident_memory_bytes|kubelet_pleg_relist_duration_seconds_count|kube_daemonset_status_number_misscheduled|container_network_receive_packets_dropped_total|node_filesystem_size_bytes|kube_statefulset_status_replicas_ready|kube_deployment_status_replicas_updated|kube_deployment_status_observed_generation|kube_deployment_spec_replicas|kube_statefulset_status_replicas_updated|node_quantile:kubelet_pleg_relist_duration_seconds:histogram_quantile|kube_namespace_status_phase|node_namespace_pod_container:container_memory_working_set_bytes|kubelet_pod_start_duration_seconds_bucket|cluster:namespace:pod_memory:active:kube_pod_container_resource_limits|kubelet_volume_stats_inodes|kube_daemonset_status_updated_number_scheduled|kube_replicaset_owner|container_network_receive_bytes_total|namespace_cpu:kube_pod_container_resource_requests:sum|container_fs_reads_total|kube_node_status_capacity|kube_node_spec_taint|storage_operation_duration_seconds_count|kubelet_pod_worker_duration_seconds_count|kube_resourcequota|node_filesystem_avail_bytes|kubelet_cgroup_manager_duration_seconds_count|kube_horizontalpodautoscaler_status_desired_replicas|namespace_memory:kube_pod_container_resource_limits:sum|container_cpu_cfs_throttled_periods_total|kubelet_node_config_error|kube_job_status_active|kube_daemonset_status_number_available|kube_statefulset_status_replicas|container_network_receive_packets_total|kube_pod_status_reason|kubelet_running_container_count|kube_namespace_status_phase|container_cpu_usage_seconds_total|kube_pod_status_phase|kube_pod_start_time|kube_pod_container_status_restarts_total|kube_pod_container_info|kube_pod_container_status_waiting_reason|kube_daemonset.*|kube_replicaset.*|kube_statefulset.*|kube_job.*|kube_node.*|node_namespace_pod_container:container_cpu_usage_seconds_total:sum_irate|cluster:namespace:pod_cpu:active:kube_pod_container_resource_requests|namespace_cpu:kube_pod_container_resource_requests:sum|node_cpu.*|node_memory.*|node_filesystem.*
               action: keep
         relabel_configs:
             - replacement: kubernetes.default.svc.cluster.local:443
               target_label: __address__
             - regex: (.+)
               replacement: /api/v1/nodes/${1}/proxy/metrics
               source_labels:
                 - __meta_kubernetes_node_name
               target_label: __metrics_path__
         scheme: https
         tls_config:
             ca_file: /var/run/secrets/kubernetes.io/serviceaccount/ca.crt
             insecure_skip_verify: false
             server_name: kubernetes
       - job_name: integrations/kubernetes/kube-state-metrics
         kubernetes_sd_configs:
             - role: pod
         metric_relabel_configs:
             - source_labels: [__name__]
               regex: container_fs_writes_bytes_total|container_memory_working_set_bytes|kube_statefulset_metadata_generation|kubelet_pod_worker_duration_seconds_bucket|container_memory_rss|kube_pod_owner|cluster:namespace:pod_cpu:active:kube_pod_container_resource_requests|container_cpu_cfs_periods_total|kubelet_pleg_relist_interval_seconds_bucket|kube_statefulset_status_update_revision|container_fs_writes_total|kube_pod_container_resource_requests|kube_deployment_metadata_generation|kubelet_certificate_manager_server_ttl_seconds|kube_node_status_allocatable|kubelet_running_pod_count|volume_manager_total_volumes|kube_pod_container_resource_limits|kube_persistentvolumeclaim_resource_requests_storage_bytes|rest_client_requests_total|kubelet_volume_stats_inodes_used|kube_job_status_start_time|node_namespace_pod_container:container_cpu_usage_seconds_total:sum_irate|container_memory_cache|node_namespace_pod_container:container_memory_swap|container_fs_reads_bytes_total|kube_horizontalpodautoscaler_status_current_replicas|kubelet_pod_start_duration_seconds_count|cluster:namespace:pod_cpu:active:kube_pod_container_resource_limits|namespace_workload_pod|kubelet_running_containers|kubernetes_build_info|kube_node_status_condition|node_namespace_pod_container:container_memory_cache|kubelet_cgroup_manager_duration_seconds_bucket|kube_pod_status_phase|container_network_transmit_packets_dropped_total|kubelet_runtime_operations_errors_total|kube_statefulset_status_current_revision|container_memory_swap|kubelet_volume_stats_capacity_bytes|process_cpu_seconds_total|kube_daemonset_status_desired_number_scheduled|kube_deployment_status_replicas_available|machine_memory_bytes|kube_node_info|kubelet_running_pods|kubelet_server_expiration_renew_errors|container_cpu_usage_seconds_total|namespace_workload_pod:kube_pod_owner:relabel|container_network_transmit_packets_total|go_goroutines|kube_pod_container_status_waiting_reason|kube_horizontalpodautoscaler_spec_min_replicas|kube_job_failed|kube_horizontalpodautoscaler_spec_max_replicas|kube_daemonset_status_current_number_scheduled|namespace_memory:kube_pod_container_resource_requests:sum|kubelet_node_name|kube_statefulset_replicas|namespace_cpu:kube_pod_container_resource_limits:sum|cluster:namespace:pod_memory:active:kube_pod_container_resource_requests|kube_statefulset_status_observed_generation|container_network_transmit_bytes_total|kubelet_volume_stats_available_bytes|kubelet_certificate_manager_client_ttl_seconds|kubelet_runtime_operations_total|node_namespace_pod_container:container_memory_rss|kubelet_pleg_relist_duration_seconds_bucket|storage_operation_errors_total|kubelet_certificate_manager_client_expiration_renew_errors|kube_pod_info|process_resident_memory_bytes|kubelet_pleg_relist_duration_seconds_count|kube_daemonset_status_number_misscheduled|container_network_receive_packets_dropped_total|node_filesystem_size_bytes|kube_statefulset_status_replicas_ready|kube_deployment_status_replicas_updated|kube_deployment_status_observed_generation|kube_deployment_spec_replicas|kube_statefulset_status_replicas_updated|node_quantile:kubelet_pleg_relist_duration_seconds:histogram_quantile|kube_namespace_status_phase|node_namespace_pod_container:container_memory_working_set_bytes|kubelet_pod_start_duration_seconds_bucket|cluster:namespace:pod_memory:active:kube_pod_container_resource_limits|kubelet_volume_stats_inodes|kube_daemonset_status_updated_number_scheduled|kube_replicaset_owner|container_network_receive_bytes_total|namespace_cpu:kube_pod_container_resource_requests:sum|container_fs_reads_total|kube_node_status_capacity|kube_node_spec_taint|storage_operation_duration_seconds_count|kubelet_pod_worker_duration_seconds_count|kube_resourcequota|node_filesystem_avail_bytes|kubelet_cgroup_manager_duration_seconds_count|kube_horizontalpodautoscaler_status_desired_replicas|namespace_memory:kube_pod_container_resource_limits:sum|container_cpu_cfs_throttled_periods_total|kubelet_node_config_error|kube_job_status_active|kube_daemonset_status_number_available|kube_statefulset_status_replicas|container_network_receive_packets_total|kube_pod_status_reason|kubelet_running_container_count|kube_namespace_status_phase|container_cpu_usage_seconds_total|kube_pod_status_phase|kube_pod_start_time|kube_pod_container_status_restarts_total|kube_pod_container_info|kube_pod_container_status_waiting_reason|kube_daemonset.*|kube_replicaset.*|kube_statefulset.*|kube_job.*|kube_node.*|node_namespace_pod_container:container_cpu_usage_seconds_total:sum_irate|cluster:namespace:pod_cpu:active:kube_pod_container_resource_requests|namespace_cpu:kube_pod_container_resource_requests:sum|node_cpu.*|node_memory.*|node_filesystem.*
               action: keep
         relabel_configs:
             - action: keep
               regex: kube-state-metrics
               source_labels:
                 - __meta_kubernetes_pod_label_app_kubernetes_io_name
       - bearer_token_file: /var/run/secrets/kubernetes.io/serviceaccount/token
         job_name: integrations/node_exporter
         kubernetes_sd_configs:
             - namespaces:
                 names:
                     - default
               role: pod
         metric_relabel_configs:
             - source_labels: [__name__]
               regex: container_fs_writes_bytes_total|container_memory_working_set_bytes|kube_statefulset_metadata_generation|kubelet_pod_worker_duration_seconds_bucket|container_memory_rss|kube_pod_owner|cluster:namespace:pod_cpu:active:kube_pod_container_resource_requests|container_cpu_cfs_periods_total|kubelet_pleg_relist_interval_seconds_bucket|kube_statefulset_status_update_revision|container_fs_writes_total|kube_pod_container_resource_requests|kube_deployment_metadata_generation|kubelet_certificate_manager_server_ttl_seconds|kube_node_status_allocatable|kubelet_running_pod_count|volume_manager_total_volumes|kube_pod_container_resource_limits|kube_persistentvolumeclaim_resource_requests_storage_bytes|rest_client_requests_total|kubelet_volume_stats_inodes_used|kube_job_status_start_time|node_namespace_pod_container:container_cpu_usage_seconds_total:sum_irate|container_memory_cache|node_namespace_pod_container:container_memory_swap|container_fs_reads_bytes_total|kube_horizontalpodautoscaler_status_current_replicas|kubelet_pod_start_duration_seconds_count|cluster:namespace:pod_cpu:active:kube_pod_container_resource_limits|namespace_workload_pod|kubelet_running_containers|kubernetes_build_info|kube_node_status_condition|node_namespace_pod_container:container_memory_cache|kubelet_cgroup_manager_duration_seconds_bucket|kube_pod_status_phase|container_network_transmit_packets_dropped_total|kubelet_runtime_operations_errors_total|kube_statefulset_status_current_revision|container_memory_swap|kubelet_volume_stats_capacity_bytes|process_cpu_seconds_total|kube_daemonset_status_desired_number_scheduled|kube_deployment_status_replicas_available|machine_memory_bytes|kube_node_info|kubelet_running_pods|kubelet_server_expiration_renew_errors|container_cpu_usage_seconds_total|namespace_workload_pod:kube_pod_owner:relabel|container_network_transmit_packets_total|go_goroutines|kube_pod_container_status_waiting_reason|kube_horizontalpodautoscaler_spec_min_replicas|kube_job_failed|kube_horizontalpodautoscaler_spec_max_replicas|kube_daemonset_status_current_number_scheduled|namespace_memory:kube_pod_container_resource_requests:sum|kubelet_node_name|kube_statefulset_replicas|namespace_cpu:kube_pod_container_resource_limits:sum|cluster:namespace:pod_memory:active:kube_pod_container_resource_requests|kube_statefulset_status_observed_generation|container_network_transmit_bytes_total|kubelet_volume_stats_available_bytes|kubelet_certificate_manager_client_ttl_seconds|kubelet_runtime_operations_total|node_namespace_pod_container:container_memory_rss|kubelet_pleg_relist_duration_seconds_bucket|storage_operation_errors_total|kubelet_certificate_manager_client_expiration_renew_errors|kube_pod_info|process_resident_memory_bytes|kubelet_pleg_relist_duration_seconds_count|kube_daemonset_status_number_misscheduled|container_network_receive_packets_dropped_total|node_filesystem_size_bytes|kube_statefulset_status_replicas_ready|kube_deployment_status_replicas_updated|kube_deployment_status_observed_generation|kube_deployment_spec_replicas|kube_statefulset_status_replicas_updated|node_quantile:kubelet_pleg_relist_duration_seconds:histogram_quantile|kube_namespace_status_phase|node_namespace_pod_container:container_memory_working_set_bytes|kubelet_pod_start_duration_seconds_bucket|cluster:namespace:pod_memory:active:kube_pod_container_resource_limits|kubelet_volume_stats_inodes|kube_daemonset_status_updated_number_scheduled|kube_replicaset_owner|container_network_receive_bytes_total|namespace_cpu:kube_pod_container_resource_requests:sum|container_fs_reads_total|kube_node_status_capacity|kube_node_spec_taint|storage_operation_duration_seconds_count|kubelet_pod_worker_duration_seconds_count|kube_resourcequota|node_filesystem_avail_bytes|kubelet_cgroup_manager_duration_seconds_count|kube_horizontalpodautoscaler_status_desired_replicas|namespace_memory:kube_pod_container_resource_limits:sum|container_cpu_cfs_throttled_periods_total|kubelet_node_config_error|kube_job_status_active|kube_daemonset_status_number_available|kube_statefulset_status_replicas|container_network_receive_packets_total|kube_pod_status_reason|kubelet_running_container_count|kube_namespace_status_phase|container_cpu_usage_seconds_total|kube_pod_status_phase|kube_pod_start_time|kube_pod_container_status_restarts_total|kube_pod_container_info|kube_pod_container_status_waiting_reason|kube_daemonset.*|kube_replicaset.*|kube_statefulset.*|kube_job.*|kube_node.*|node_namespace_pod_container:container_cpu_usage_seconds_total:sum_irate|cluster:namespace:pod_cpu:active:kube_pod_container_resource_requests|namespace_cpu:kube_pod_container_resource_requests:sum|node_cpu.*|node_memory.*|node_filesystem.*
               action: keep
         relabel_configs:
             - action: keep
               regex: prometheus-node-exporter.*
               source_labels:
                 - __meta_kubernetes_pod_label_app_kubernetes_io_name
             - action: replace
               source_labels:
                 - __meta_kubernetes_pod_node_name
               target_label: instance
             - action: replace
               source_labels:
                 - __meta_kubernetes_namespace
               target_label: namespace
         tls_config:
             ca_file: /var/run/secrets/kubernetes.io/serviceaccount/ca.crt
             insecure_skip_verify: false

   integrations:
     eventhandler:
       cache_path: /var/lib/agent/eventhandler.cache
       logs_instance: integrations
   logs:
     configs:
     - name: integrations
       clients:
       - url: ${GRAFANA_CLOUD_API_KEY}
         basic_auth:
           username: ${LOGS_USERNAME}
           password: ${LOKI_URL}
         external_labels:
           cluster: cloud
           job: integrations/kubernetes/eventhandler
       positions:
         filename: /tmp/positions.yaml
       target_config:
         sync_period: 10s
```

这个 ConfigMap 让 Grafana Agent StatefulSet 抓取你集群中的 cadvisor、kubelet 与 kube-state-metrics 端点。它还配置 Grafana Agent 从集群控制平面采集 Kubernetes 事件，并把它们送到你的 Grafana Cloud Loki 实例。了解更多关于配置 Grafana Agent 的内容，请参见 [Grafana Agent 配置参考文档](https://grafana.com/docs/agent/latest/configuration/?pg=how-to-use-argo-cd-to-configure-kubernetes-monitoring-in-grafana-cloud&plcmt=in-text)。

### 创建 Grafana Agent StatefulSet

把 `${NAMESPACE}` 替换为你的命名空间，然后把下面的脚本粘贴到 shell 中运行，创建指标用 Grafana Agent StatefulSet 的配置文件。

```
cat >> metrics-agent.yaml <<'EOF'
apiVersion: v1
kind: ServiceAccount
metadata:
 name: grafana-agent
 namespace: ${NAMESPACE}
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
 name: grafana-agent
rules:
- apiGroups:
 - ""
 resources:
 - nodes
 - nodes/proxy
 - services
 - endpoints
 - pods
 - events
 verbs:
 - get
 - list
 - watch
- nonResourceURLs:
 - /metrics
 verbs:
 - get
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
 name: grafana-agent
roleRef:
 apiGroup: rbac.authorization.k8s.io
 kind: ClusterRole
 name: grafana-agent
subjects:
- kind: ServiceAccount
 name: grafana-agent
 namespace: ${NAMESPACE}
---
apiVersion: v1
kind: Service
metadata:
 labels:
   name: grafana-agent
 name: grafana-agent
 namespace: ${NAMESPACE}
spec:
 clusterIP: None
 ports:
 - name: grafana-agent-http-metrics
   port: 80
   targetPort: 80
 selector:
   name: grafana-agent
---
apiVersion: apps/v1
kind: StatefulSet
metadata:
 name: grafana-agent
 namespace: ${NAMESPACE}
spec:
 replicas: 1
 selector:
   matchLabels:
     name: grafana-agent
 serviceName: grafana-agent
 template:
   metadata:
     labels:
       name: grafana-agent
   spec:
     containers:
     - args:
       - -config.expand-env=true
       - -config.file=/etc/agent/agent.yaml
       - -enable-features=integrations-next
       - -server.http.address=0.0.0.0:80
       env:
       - name: HOSTNAME
         valueFrom:
           fieldRef:
             fieldPath: spec.nodeName
       image: grafana/agent:v0.32.1
       imagePullPolicy: IfNotPresent
       name: grafana-agent
       ports:
       - containerPort: 80
         name: http-metrics
       volumeMounts:
       - mountPath: /var/lib/agent
         name: agent-wal
       - mountPath: /etc/agent
         name: grafana-agent
     serviceAccountName: grafana-agent
     volumes:
     - configMap:
         name: grafana-agent
       name: grafana-agent
 updateStrategy:
   type: RollingUpdate
 volumeClaimTemplates:
 - apiVersion: v1
   kind: PersistentVolumeClaim
   metadata:
     name: agent-wal
     namespace: ${NAMESPACE}
   spec:
     accessModes:
     - ReadWriteOnce
     resources:
       requests:
         storage: 5Gi
```

### Kube-state-metrics

kube-state-metrics 监听集群中的 Kubernetes 资源，并暴露可被 Grafana Agent 抓取的 Prometheus 指标。了解更多请参见 [kube-state-metrics 文档。](https://github.com/kubernetes/kube-state-metrics)

把 `${Argo CD_NAMESPACE}` 替换为部署 Argo CD 的命名空间，`${NAMESPACE}` 替换为你想要部署 Kubernetes Monitoring 资源的命名空间。然后把下面的脚本粘贴到 shell 中运行，创建 kube-state-metrics 的 Argo CD application 配置文件。

```
cat >> node-exporter.yaml <<'EOF'
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
 name: nodeexporter
 namespace: ${Argo CD_NAMESPACE}
spec:
 destination:
   name: ''
   namespace: ${NAMESPACE}
   server: 'https://kubernetes.default.svc'
 source:
   path: ''
   repoURL: 'https://prometheus-community.github.io/helm-charts'
   targetRevision: 4.16.0
   chart: prometheus-node-exporter
 sources: []
 project: default
 syncPolicy:
   automated:
     prune: true
     selfHeal: true
   retry:
     limit: 2
     backoff:
       duration: 5s
       maxDuration: 3m0s
       factor: 2
   syncOptions:
     - CreateNamespace=true
```

### Node\_exporter

Node\_exporter 用于从集群中每个节点采集主机指标，并以 Prometheus 指标形式暴露。

把 `${Argo CD_NAMESPACE}` 替换为部署 Argo CD 的命名空间，`${NAMESPACE}` 替换为你想要部署 Kubernetes Monitoring 资源的命名空间。然后把下面的脚本粘贴到 shell 中运行，创建 node\_exporter 的 Argo CD application 配置文件。

```
cat >> logs.yaml <<'EOF'
apiVersion: v1
kind: ConfigMap
metadata:
 name: grafana-agent-logs
 namespace: ${NAMESPACE}
data:
 agent.yaml: |
   metrics:
     wal_directory: /tmp/grafana-agent-wal
     global:
       scrape_interval: 60s
       external_labels:
         cluster: cloud
     configs:
     - name: integrations
       remote_write:
       - url: ${PROMETHEUS_URL}
         basic_auth:
           username: ${METRICS_USERNAME}
           password: ${GRAFANA_CLOUD_API_KEY}
   integrations:
     prometheus_remote_write:
     - url: ${PROMETHEUS_URL}
       basic_auth:
         username: ${METRICS_USERNAME}
         password: ${GRAFANA_CLOUD_API_KEY}

   logs:
     configs:
     - name: integrations
       clients:
       - url: ${LOKI_URL}
         basic_auth:
           username: ${LOGS_USERNAME}
           password: ${GRAFANA_CLOUD_API_KEY}
         external_labels:
           cluster: cloud
       positions:
         filename: /tmp/positions.yaml
       target_config:
         sync_period: 10s
       scrape_configs:
       - job_name: integrations/kubernetes/pod-logs
         kubernetes_sd_configs:
           - role: pod
         pipeline_stages:
           - docker: {}
         relabel_configs:
           - source_labels:
               - __meta_kubernetes_pod_node_name
             target_label: __host__
           - action: replace
             replacement: $1
             separator: /
             source_labels:
               - __meta_kubernetes_namespace
               - __meta_kubernetes_pod_name
             target_label: job
           - action: replace
             source_labels:
               - __meta_kubernetes_namespace
             target_label: namespace
           - action: replace
             source_labels:
               - __meta_kubernetes_pod_name
             target_label: pod
           - action: replace
             source_labels:
               - __meta_kubernetes_pod_container_name
             target_label: container
           - replacement: /var/log/pods/*$1/*.log
             separator: /
             source_labels:
               - __meta_kubernetes_pod_uid
               - __meta_kubernetes_pod_container_name
             target_label: __path__
```

## 日志：部署 Grafana Agent 的 ConfigMap 与 DaemonSet

### 创建 Grafana Agent ConfigMap

把 `${NAMESPACE}` 替换为你的命名空间，`${METRICS_USERNAME}` 替换为 Prometheus Instance ID，`${PROMETHEUS_URL}` 替换为该 Prometheus 实例的 push endpoint URL，`${LOGS_USERNAME}` 替换为 Loki Username，`${LOKI_URL}` 替换为该 Loki 实例的 push endpoint URL，`${GRAFANA_CLOUD_API_KEY}` 替换为你的 Grafana Cloud API Key。

把下面的脚本粘贴到你的 shell 中运行，创建日志用 Agent ConfigMap 的配置文件。

```
cat >> logs-agent.yaml <<'EOF'
apiVersion: v1
kind: ServiceAccount
metadata:
 name: grafana-agent-logs
 namespace: ${NAMESPACE}
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
 name: grafana-agent-logs
rules:
- apiGroups:
 - ""
 resources:
 - nodes
 - nodes/proxy
 - services
 - endpoints
 - pods
 - events
 verbs:
 - get
 - list
 - watch
- nonResourceURLs:
 - /metrics
 verbs:
 - get
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
 name: grafana-agent-logs
roleRef:
 apiGroup: rbac.authorization.k8s.io
 kind: ClusterRole
 name: grafana-agent-logs
subjects:
- kind: ServiceAccount
 name: grafana-agent-logs
 namespace: default
---
apiVersion: apps/v1
kind: DaemonSet
metadata:
 name: grafana-agent-logs
 namespace: ${NAMESPACE}
spec:
 minReadySeconds: 10
 selector:
   matchLabels:
     name: grafana-agent-logs
 template:
   metadata:
     labels:
       name: grafana-agent-logs
   spec:
     containers:
     - args:
       - -config.expand-env=true
       - -config.file=/etc/agent/agent.yaml
       - -server.http.address=0.0.0.0:80
       env:
       - name: HOSTNAME
         valueFrom:
           fieldRef:
             fieldPath: spec.nodeName
       image: grafana/agent:v0.32.1
       imagePullPolicy: IfNotPresent
       name: grafana-agent-logs
       ports:
       - containerPort: 80
         name: http-metrics
       securityContext:
         privileged: true
         runAsUser: 0
       volumeMounts:
       - mountPath: /etc/agent
         name: grafana-agent-logs
       - mountPath: /var/log
         name: varlog
       - mountPath: /var/lib/docker/containers
         name: varlibdockercontainers
         readOnly: true
     serviceAccountName: grafana-agent-logs
     tolerations:
     - effect: NoSchedule
       operator: Exists
     volumes:
     - configMap:
         name: grafana-agent-logs
       name: grafana-agent-logs
     - hostPath:
         path: /var/log
       name: varlog
     - hostPath:
         path: /var/lib/docker/containers
       name: varlibdockercontainers
 updateStrategy:
   type: RollingUpdate
```

### 创建 Grafana Agent DaemonSet

把 `${NAMESPACE}` 替换为你的命名空间，然后把下面的脚本粘贴到 shell 中运行，创建日志用 Grafana Agent DaemonSet 的配置文件。

```
cat <<'EOF' | kubectl apply -f -
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
 name: kubernetes-monitoring
 namespace: ${Argo CD_NAMESPACE}
spec:
 destination:
   name: ''
   namespace: ${NAMESPACE}
   server: 'https://kubernetes.default.svc'
 source:
   path: kubernetes-monitoring
   repoURL: '${GIT_REPO_URL}'
   targetRevision: HEAD
   directory:
     recurse: true
 sources: []
 project: default
 syncPolicy:
   automated:
     prune: true
     selfHeal: true
   retry:
     limit: 3
     backoff:
       duration: 5s
       maxDuration: 3m0s
       factor: 2
   syncOptions:
     - CreateNamespace=true
```

## 设置 Git 仓库

理想的做法是：对 Git 仓库 `main` 分支所做的改动能自动同步到 Kubernetes 中。为此，请按以下步骤操作：

1. 在 Git 仓库中创建一个文件夹（本文中我们创建一个名为 `kubernetes-monitoring` 的文件夹）。
2. 把前面各步骤产生的所有清单文件（metrics.yaml、metrics-agent.yaml、kube-state-metrics.yaml、node-exporter.yaml、logs.yaml 与 logs-agent.yaml）推送到这个新建的文件夹中。

## 设置 Argo CD application

在 Argo CD 的 Web 界面中，点击 **New App** 按钮。为应用起个名字，例如 **grafana-kubernetes-monitoring**，选择你想要的项目名（如果没有，就选 `default`），并把同步策略选为 `automatic`。勾选 **Prune Resources** 与 **Self Heal** 选项，以确保 Git 仓库中的配置始终在 Kubernetes 集群内得到维持。同时勾选 **Auto-Create Namespace** 选项与 **Retry** 相关选项。

在 Source 下，填入 Git 仓库的 URL 以及 revision（默认是 `HEAD`）。把 path 设为该文件夹（`kubernetes-monitoring`）。

在 **Destination** 下，填入你的集群 URL。如果就是部署 Argo CD 的那个集群，请使用 <https://kubernetes.default.svc>，并填写用于创建 application 资源的命名空间。该命名空间应与 Argo CD 所在的命名空间相同。

勾选 **Directory Recurse**，当配置文件位于嵌套文件夹中时它很有用。

最后，点击 **Create** 按钮创建 application。

你也可以运行下面的命令来创建 Argo CD application，它会监听 Git 仓库文件夹的变动。请务必把 `${GIT_REPO_URL}` 替换为你的 Git 仓库 URL；`${Argo CD_NAMESPACE}` 替换为部署 Argo CD 的命名空间；`${NAMESPACE}` 替换为你希望部署 Kubernetes Monitoring 资源的命名空间。

application 创建完成后，Git 仓库中定义的 Kubernetes 清单就会被自动部署。

## 安装预构建的 Grafana 仪表盘与告警

*注意：你必须具备 Admin 角色才能在 Grafana Cloud 中安装仪表盘与告警。*

进入你的 Grafana Cloud 实例，在导航菜单中选择 **Monitoring** 下的 **Kubernetes**。

打开配置页，点击 **Install dashboards and alert rules**。

配置此时已经完成，因此你现在就可以开始查看仪表盘了。

一旦集群的指标与日志被采集进 Grafana Cloud，你就可以：

- **用单一 UI 轻松浏览你的 Kubernetes 部署。** 从集群视图开始，借助预配置的 Grafana 仪表盘逐层下钻到具体的 Kubernetes pod。
- **使用节点可观测性。** 了解节点健康状况，以及 pod 密度与节点日志。
- **使用集群效率仪表盘。** 理解你的资源使用情况，并用这些信息做容量规划、优化成本与效率。
- **对集群了如指掌。** 使用预配置的 Grafana 告警来监控你的舰队。

## 用 Grafana Cloud 监控 Kubernetes 集群的下一步

熟悉了新的 Argo CD 配置之后，你可以继续用 Grafana Cloud 中的 Kubernetes Monitoring 扩展你的可观测性策略。

你可以利用 Kubernetes Monitoring 方案中可用的最新集成，例如 Cert Manager、CockroachDB 等。要配置抓取应用 pod 的指标，可参考[我们的详细文档](https://grafana.com/docs/grafana-cloud/kubernetes-monitoring/other-methods/scrape-app-pod-metrics/?pg=how-to-use-argo-cd-to-configure-kubernetes-monitoring-in-grafana-cloud&plcmt=in-text)。虽然 Kubernetes Monitoring 目前覆盖指标与日志，但要想获得关于数据事务、请求耗时与瓶颈的完整时间线，使用 trace 同样重要。你可以配置应用[发送 trace](https://grafana.com/docs/grafana-cloud/data-configuration/traces/set-up-and-use-tempo/?pg=how-to-use-argo-cd-to-configure-kubernetes-monitoring-in-grafana-cloud&plcmt=in-text) 给 Grafana Agent，再配置它把这些追踪数据送到 Grafana Cloud 的托管 tracing 实例。

*上手 [Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt) 最简单的方式就是使用 Grafana Cloud。我们提供慷慨的永久免费额度，并为各种使用场景准备了方案。* *今天就[免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

下图示意本方案的整体结构与数据流向：

```
           Git 仓库（唯一事实来源）
           ┌────────────────────────────────┐
           │ kubernetes-monitoring/         │
           │  · metrics.yaml (ConfigMap)    │
           │  · metrics-agent.yaml (STS)    │
           │  · kube-state-metrics.yaml     │
           │  · node-exporter.yaml          │
           │  · logs.yaml     (ConfigMap)   │
           │  · logs-agent.yaml (DaemonSet) │
           └───────────────┬────────────────┘
                           │ Argo CD 持续同步（prune + selfHeal）
                           ▼
   ┌────────────────────────────────────────────────────────────┐
   │ Kubernetes 集群                                            │
   │  ┌──────────────────────────┐  ┌─────────────────────────┐ │
   │  │ Grafana Agent STS        │  │ Grafana Agent DaemonSet │ │
   │  │ 抓 cadvisor / kubelet /  │  │ 抓 /var/log/containers  │ │
   │  │ kube-state-metrics，     │  │ 与 /var/lib/docker/     │ │
   │  │ 并采集 K8s 事件          │  │ containers 下的日志     │ │
   │  └───────────┬──────────────┘  └───────────┬─────────────┘ │
   └──────────────┼─────────────────────────────┼───────────────┘
                  │ remote_write（metrics+events）│ push（logs）
                  ▼                              ▼
   ┌────────────────────────────────────────────────────────────┐
   │ Grafana Cloud：Prometheus 实例  +  Loki 实例               │
   │   → 预置仪表盘（集群 / 节点 / 效率）+ 预置告警规则         │
   └────────────────────────────────────────────────────────────┘
```

StatefulSet 负责指标与事件，DaemonSet 负责每个节点上的容器日志，两条管道各自独立写入 Grafana Cloud。

---

## 总结

**关键结论**

- 3. Git 仓库将作为 Kubernetes 资源的唯一事实来源（single source of truth）来维护
- 1. 你会用基于 GitOps 的方式来管理 Grafana Cloud Kubernetes Monitoring 方案所需的资源
- 2. 在受控环境中修改 Grafana Agent 的配置与资源会更容易

**行文脉络**

- 什么是 Argo CD？
- 为什么要把 Argo CD 与 Grafana Cloud 的 Kubernetes Monitoring 搭配使用？
- 用 Grafana Cloud 配置 Argo CD 的前置条件
- 指标与事件：部署 Grafana Agent 的 ConfigMap 与 StatefulSet
- 日志：部署 Grafana Agent 的 ConfigMap 与 DaemonSet
- 设置 Git 仓库
- 设置 Argo CD application
- 安装预构建的 Grafana 仪表盘与告警

*（本段由正文结构与核心要点自动整理。）*
