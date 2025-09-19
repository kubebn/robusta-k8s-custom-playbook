# Robusta ImagePullBackOff Auto-Scaler

This repository contains a custom Robusta playbook that automatically scales deployments to 0 replicas when their pods are stuck in `ImagePullBackOff` state for an extended period. This helps optimize cluster resource utilization by preventing failed deployments from consuming resources indefinitely.

## 🎯 Purpose

When Kubernetes deployments fail to pull container images, they enter an `ImagePullBackOff` state and continue attempting to restart pods indefinitely. These failed pods consume cluster resources (CPU requests, memory requests, and node capacity) without providing any value. This playbook automatically identifies such deployments and scales them down to 0 replicas after they've been in this state for 12 hours, freeing up cluster resources.

## 🔧 How It Works

The playbook monitors pod events and:

1. **Detects ImagePullBackOff Events**: Listens for pods entering `ImagePullBackOff` state
2. **Identifies Parent Deployment**: Traces the pod back to its parent deployment via ReplicaSet
3. **Scales Down Deployment**: Automatically scales the deployment to 0 replicas
4. **Adds Annotation**: Marks the deployment with a custom annotation for tracking
5. **Reports Action**: Sends a notification about the scaling action

## 📁 Project Structure

```
.
├── README.md                                    # This file
├── pyproject.toml                              # Poetry configuration
├── values.yaml                                 # Robusta Helm values
└── intapp_playbooks/
    └── imagepullbackoffscale.py               # Main playbook implementation
```

## 🚀 Features

- **Automatic Detection**: Monitors all namespaces for ImagePullBackOff events
- **Smart Scaling**: Only scales deployments that are genuinely stuck
- **Audit Trail**: Adds annotations to scaled deployments for tracking
- **Detailed Reporting**: Provides comprehensive findings with enrichment data
- **Resource Optimization**: Frees up cluster resources from failed deployments

## 📋 Prerequisites

- Kubernetes cluster with Robusta installed
- Appropriate RBAC permissions for deployment scaling
- Robusta CLI for deployment

## 🛠️ Installation

1. **Clone this repository**:
   ```bash
   git clone <repository-url>
   cd robusta-imagepullbackoff-scaler
   ```

2. **Install dependencies**:
   ```bash
   poetry install
   ```

3. **Deploy to your cluster**:
   ```bash
   robusta playbook push
   ```

4. **Configure Robusta** with the provided `values.yaml` or integrate the playbook into your existing Robusta configuration.

## ⚙️ Configuration

The playbook is configured through the `values.yaml` file. Key configuration options include:

- **Rate Limiting**: Controlled via `RateLimitParams` to prevent excessive scaling actions
- **Monitoring Scope**: Configure which resources to monitor in the kubewatch section
- **Resource Limits**: Set appropriate CPU and memory limits for the Robusta runner

## 🔍 Monitoring & Observability

The playbook provides detailed monitoring capabilities:

- **Finding Reports**: Creates high-severity findings for each scaling action
- **Enrichment Data**: Includes detailed information about why the scaling occurred
- **Annotations**: Adds tracking annotations to scaled deployments
- **Logging**: Comprehensive logging for debugging and audit purposes

## 🏷️ Deployment Annotations

Scaled deployments receive the following annotation:
```yaml
annotations:
  compute.custom_robusta.com/robusta: "scale-down-due-to-ImagePullBackOff-inactivity"
```

This annotation helps identify deployments that were automatically scaled down and can be used for:
- Audit trails
- Automated recovery processes
- Monitoring dashboards
- Alerting rules

## 🔧 Customization

### Adjusting the Timeout

To modify the 12-hour timeout, you can:

1. **Add a timer-based trigger** in your Robusta configuration
2. **Implement custom logic** in the playbook to track pod creation time
3. **Use Kubernetes annotations** to store timing information
