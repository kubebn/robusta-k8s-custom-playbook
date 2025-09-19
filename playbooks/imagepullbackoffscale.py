import enum
import logging
from enum import Flag
from typing import List

from hikaru.model.rel_1_26 import ContainerStatus, PodStatus
from robusta.api import (
    BaseBlock,
    Finding,
    FindingSeverity,
    FindingSource,
    PodEvent,
    PodFindingSubject,
    RateLimitParams,
    action,
    get_image_pull_backoff_enrichment
)
from robusta.core.playbooks.pod_utils.imagepull_utils import (
    get_image_pull_backoff_container_statuses,
    get_pod_issue_message_and_reason,
)

from robusta.core.reporting import MarkdownBlock
from kubernetes import client, config
from kubernetes.client.rest import ApiException

# Load the in-cluster configuration
config.load_incluster_config()

# Create an instance of the Kubernetes API client
api_instance = client.AppsV1Api()

def get_image_pull_backoff_container_statuses(status: PodStatus) -> List[ContainerStatus]:
    return [
        container_status
        for container_status in status.containerStatuses
        if container_status.state.waiting is not None and container_status.state.waiting.reason == "ImagePullBackOff"
    ]

@action
def image_pull_backoff_reporter_scaler(event: PodEvent, action_params: RateLimitParams):
    """
    Notify when an ImagePullBackoff occurs and determine the reason why.
    """
    # Extract pod. Terminate if not found
    pod = event.get_pod()
    if pod is None:
        return

    # Check if image pull backoffs occurred. Terminate if not
    image_pull_backoff_container_statuses = get_image_pull_backoff_container_statuses(pod.status)
    if len(image_pull_backoff_container_statuses) == 0:
        logging.info("No image pull backoff found.")
        return

    # Extract pod name and namespace
    pod_name = pod.metadata.name
    namespace = pod.metadata.namespace
    # Get the ReplicaSet name from the owner references of the Pod
    replica_set_name = pod.metadata.ownerReferences[0].name

    # Use the Kubernetes API to get the ReplicaSet and extract the Deployment name
    try:
        replica_set = api_instance.read_namespaced_replica_set(replica_set_name, namespace)
        deployment_name = replica_set.metadata.owner_references[0].name
    except ApiException as e:
        logging.error(f"Exception when calling AppsV1Api->read_namespaced_replica_set: {e}")
        return

    # Scale the Deployment to 0
    try:
        api_instance.patch_namespaced_deployment_scale(
            name=deployment_name,
            namespace=namespace,
            body=client.V1Scale(spec=client.V1ScaleSpec(replicas=0))
        )
        # Add label to the Deployment
        api_instance.patch_namespaced_deployment(
            name=deployment_name,
            namespace=namespace,
            body=client.V1Deployment(
                metadata=client.V1ObjectMeta(
                  annotations={"compute.custom_robusta.com/robusta": "scale-down-due-to-ImagePullBackOff-inactivity"}
                )
            )
        )
    except ApiException as e:
        logging.error(f"Exception when calling AppsV1Api->patch_namespaced_deployment_scale: {e}")
        return
    
    enrichment = get_image_pull_backoff_enrichment(pod)

    finding = Finding(
        title=f"Failed to pull at least one image in pod {pod_name} in namespace {namespace}.",
        source=FindingSource.KUBERNETES_API_SERVER,
        severity=FindingSeverity.HIGH,
        aggregation_key="image_pull_backoff_reporter",
        subject=PodFindingSubject(pod),
    )
    finding.add_enrichment(enrichment.blocks)
    message, reason = get_pod_issue_message_and_reason(pod)
    if reason:
        finding.add_enrichment([MarkdownBlock(f"{reason}: {message}")])
    event.add_finding(finding)
    event.add_enrichment([MarkdownBlock(f"Pods of Deployment *{deployment_name}* were in ImagePullBackOff state for 1 hour. Robusta scaled that Deployment to 0.")])
    logging.info(f"Scaled deployment - *{deployment_name}* in namespace - *{namespace}* to 0.")