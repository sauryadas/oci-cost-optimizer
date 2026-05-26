"""
OCI API wrappers — thin layer over the OCI SDK.
Reuses the ~/.oci/config auth pattern from oci-mcp-server.
"""
import oci
import os
from typing import Optional


def get_config() -> dict:
    config_file = os.environ.get("OCI_CLI_CONFIG_FILE", "~/.oci/config")
    profile = os.environ.get("OCI_CLI_PROFILE", "DEFAULT")
    return oci.config.from_file(config_file, profile)


def get_tenancy_id() -> str:
    return get_config()["tenancy"]


def list_compartments(include_root: bool = True) -> list[dict]:
    config = get_config()
    identity = oci.identity.IdentityClient(config)
    tenancy_id = config["tenancy"]

    compartments = []
    if include_root:
        tenancy = identity.get_tenancy(tenancy_id).data
        compartments.append({
            "id": tenancy_id,
            "name": tenancy.name,
            "lifecycle_state": "ACTIVE",
        })

    response = identity.list_compartments(
        tenancy_id,
        compartment_id_in_subtree=True,
        lifecycle_state="ACTIVE",
    )
    for c in response.data:
        compartments.append({
            "id": c.id,
            "name": c.name,
            "lifecycle_state": c.lifecycle_state,
        })
    return compartments


def list_instances(compartment_id: str) -> list[dict]:
    config = get_config()
    compute = oci.core.ComputeClient(config)
    instances = []
    try:
        response = compute.list_instances(compartment_id=compartment_id)
        for i in response.data:
            if i.lifecycle_state not in ("TERMINATED", "TERMINATING"):
                instances.append({
                    "id": i.id,
                    "display_name": i.display_name,
                    "shape": i.shape,
                    "lifecycle_state": i.lifecycle_state,
                    "compartment_id": compartment_id,
                    "time_created": str(i.time_created),
                    "preemptible": i.preemptible_instance_config is not None,
                    "defined_tags": dict(i.defined_tags or {}),
                    "freeform_tags": dict(i.freeform_tags or {}),
                    "availability_domain": i.availability_domain,
                })
    except Exception:
        pass
    return instances


def list_oke_clusters(compartment_id: str) -> list[dict]:
    config = get_config()
    ce = oci.container_engine.ContainerEngineClient(config)
    clusters = []
    try:
        response = ce.list_clusters(compartment_id=compartment_id)
        for c in response.data:
            if c.lifecycle_state not in ("DELETED", "DELETING"):
                node_pools = []
                try:
                    np_response = ce.list_node_pools(
                        compartment_id=compartment_id, cluster_id=c.id
                    )
                    for np in np_response.data:
                        node_pools.append({
                            "id": np.id,
                            "name": np.name,
                            "node_shape": np.node_shape,
                            "size": np.node_config_details.size if np.node_config_details else None,
                        })
                except Exception:
                    pass
                clusters.append({
                    "id": c.id,
                    "name": c.name,
                    "lifecycle_state": c.lifecycle_state,
                    "kubernetes_version": c.kubernetes_version,
                    "compartment_id": compartment_id,
                    "node_pools": node_pools,
                })
    except Exception:
        pass
    return clusters


def list_buckets(compartment_id: str) -> list[dict]:
    config = get_config()
    os_client = oci.object_storage.ObjectStorageClient(config)
    buckets = []
    try:
        namespace = os_client.get_namespace().data
        response = os_client.list_buckets(namespace_name=namespace, compartment_id=compartment_id)
        for b in response.data:
            buckets.append({
                "name": b.name,
                "namespace": namespace,
                "compartment_id": compartment_id,
                "time_created": str(b.time_created),
                "storage_tier": b.storage_tier,
                "defined_tags": dict(b.defined_tags or {}),
                "freeform_tags": dict(b.freeform_tags or {}),
            })
    except Exception:
        pass
    return buckets


def get_instance_shape_details(shape_name: str, compartment_id: str) -> Optional[dict]:
    """Get OCPU/memory info for a shape."""
    config = get_config()
    compute = oci.core.ComputeClient(config)
    try:
        shapes = compute.list_shapes(compartment_id=compartment_id).data
        for s in shapes:
            if s.shape == shape_name:
                return {
                    "shape": s.shape,
                    "ocpus": s.ocpus,
                    "memory_in_gbs": s.memory_in_gbs,
                    "is_flexible": s.shape.endswith(".Flex"),
                }
    except Exception:
        pass
    return None
