# Kubernetes Shared-Volume ML Model Serving Architecture

A robust, production-grade architecture for serving machine learning models on Kubernetes using a shared PersistentVolume. This pattern decouples heavy offline model synchronization (handled by a background Kubernetes `Job`) from online serving (handled by a multi-replica Flask `Deployment` mounting the volume in read-only mode).

---

## Architecture Overview

```text
+-------------------------------------------------------+
|                 Kubernetes Cluster                    |
|                                                       |
|   +------------------+         +------------------+   |
|   |  Model Sync Job  |         | Serving Pod 1    |   |
|   |  (Writer Pod)    |         | (Read-Only)      |   |
|   +--------+---------+         +--------+---------+   |
|            |                            |             |
|            v                            v             |
|   +----------------------------------------------+    |
|   |           Shared PersistentVolume            |    |
|   |         (/mnt/models/v1, LATEST)             |    |
|   +----------------------------------------------+    |
|                                         ^             |
|                                         |             |
|                                +--------+---------+   |
|                                | Serving Pod 2    |   |
|                                | (Read-Only)      |   |
|                                +------------------+   |
+-------------------------------------------------------+
```

1. **The Writer (`Job`)**: Periodically spins up, mounts the shared volume with write permissions, downloads or generates new model artifacts into a timestamped directory (e.g., `/mnt/models/v2`), and updates the atomic `LATEST` pointer.
2. **The Readers (`Deployment`)**: Multiple Flask serving replicas mount the exact same volume concurrently in **read-only mode**. They load the active model version dynamically based on the `LATEST` pointer without downtime or restart loops.

---

## Repository Structure

```text
k8s-shared-volume-serving/
├── app/
│   ├── requirements.txt
│   └── server.py
├── manifests/
│   └── base/
│       ├── pvc-rwx.yaml         # PersistentVolumeClaim (RWX for prod, RWO for local kind)
│       ├── deployment.yaml      # Multi-replica Flask serving deployment
│       └── sync-job.yaml        # Background model sync writer job
├── scripts/
│   └── test_write.py            # Writer script for creating model artifacts & LATEST pointer
├── Dockerfile                   # Root container build definition
└── README.md
```

---

## Prerequisites

Ensure you have the following installed locally:
* **Docker Desktop** (running)
* **kubectl** (Kubernetes CLI)
* **kind** (Kubernetes in Docker)

---

## Step-by-Step Reproduction Guide

### 1. Create a Local Kind Cluster
Spin up a local single-node Kubernetes cluster:
```bash
kind create cluster --name shared-volume-demo
kubectl cluster-info
```

### 2. Deploy Local Storage Provisioner (For Local Kind Testing)
Because local environments require a local storage provisioner to bind PersistentVolumeClaims, deploy the Rancher local-path provisioner and mark it as default:
```bash
kubectl apply -f https://raw.githubusercontent.com/rancher/local-path-provisioner/v0.0.28/deploy/local-path-storage.yaml
kubectl annotate storageclass local-path storageclass.kubernetes.io/is-default-class="true" --overwrite
```

### 3. Build and Load the Container Image
Build your application Docker image from the repository root and load it directly into your Kind cluster:
```bash
docker build -t k8s-shared-volume-serving:latest .
kind load docker-image k8s-shared-volume-serving:latest --name shared-volume-demo
```

### 4. Create the Namespace and PersistentVolumeClaim
Apply the namespace and the storage claim:
```bash
kubectl create namespace ml-serving
kubectl apply -f manifests/base/pvc-rwx.yaml -n ml-serving
```
*Verification:* Run `kubectl get pvc -n ml-serving` and confirm the STATUS is **Bound**.

### 5. Run the Background Writer Job
Trigger the sync job to populate the shared volume with mock model artifacts and update the `LATEST` pointer:
```bash
kubectl apply -f manifests/base/sync-job.yaml -n ml-serving
```
*Verification:* Check job completion status and logs:
```bash
kubectl get jobs -n ml-serving
kubectl logs job/model-sync-job -n ml-serving
```

### 6. Deploy the Multi-Replica Serving Application
Once the writer job finishes and populates the volume, deploy your multi-replica serving pods (mounting the volume in read-only mode):
```bash
kubectl apply -f manifests/base/deployment.yaml -n ml-serving
```
*Verification:* Confirm all serving replicas are running:
```bash
kubectl get pods -n ml-serving
```

### 7. Test the Live Serving Endpoints
Test live traffic by port-forwarding traffic to one of the serving replicas:
```bash
kubectl port-forward deployment/large-model-server 8080:8080 -n ml-serving
```
In a separate terminal window, query your health and startup endpoints:
```bash
curl http://localhost:8080/health/startup
```

---

## Production Considerations

* **Storage Backend**: In cloud production environments (GCP, AWS, Azure), replace the local path provisioner with true network-attached shared filesystems supporting **ReadWriteMany (RWX)**—such as Google Cloud Filestore, AWS EFS, or Azure Files.
* **Atomic Updates**: Always write new model artifacts to a unique subdirectory first, then atomically update the symlink or text file pointer (`LATEST`) so serving pods never read partially written files.