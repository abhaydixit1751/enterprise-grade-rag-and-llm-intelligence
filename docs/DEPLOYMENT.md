# Deployment

## Local Development

```bash
cp .env.example .env
# Start infrastructure
docker-compose up -d postgres redis qdrant kafka minio

# Backend
cd apps/api
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000

# Frontend
cd apps/web
npm install
npm run dev

# Worker
cd apps/worker
python -m app.main
```

## Full Docker Compose

```bash
cp .env.example .env
# Set required secrets
docker-compose up --build -d
```

Services will be available at:
- http://localhost:3000 — Frontend
- http://localhost:8000 — API + Swagger docs
- http://localhost:8080 — Kafka UI
- http://localhost:9001 — MinIO Console
- http://localhost:3003 — Grafana

## Kubernetes

```bash
# Apply namespace and secrets
kubectl create namespace enterprise-rag
kubectl create secret generic enterprise-rag-secrets \
  --from-literal=APP_SECRET_KEY=<secret> \
  --from-literal=JWT_SECRET_KEY=<secret> \
  --from-literal=OPENAI_API_KEY=<key> \
  -n enterprise-rag

# Apply manifests
kubectl apply -f infrastructure/kubernetes/ -n enterprise-rag

# Verify
kubectl get pods -n enterprise-rag
kubectl get svc -n enterprise-rag
```

## AWS (Terraform)

> **WARNING**: This creates paid AWS resources. Review the plan before applying.

```bash
cd infrastructure/terraform

# Initialize
terraform init

# Plan (review before applying)
terraform plan -var="db_password=CHANGE_ME" -var="jwt_secret_key=CHANGE_ME" -var="app_secret_key=CHANGE_ME"

# Apply (requires explicit confirmation)
terraform apply
```

After provisioning:
1. Push Docker images to ECR (see CI/CD pipeline)
2. Update ECS task definitions with new image tags
3. Run migrations against RDS: `alembic upgrade head`

## Rollback

Docker Compose:
```bash
docker-compose down
git checkout <previous-tag>
docker-compose up -d
```

ECS:
```bash
aws ecs update-service --cluster <cluster> --service api --task-definition <previous-revision>
```

## Health Checks

- API health: `GET /health` → `{"status": "healthy"}`
- API readiness: `GET /ready` → `{"status": "ready"}` (checks DB)
- Prometheus metrics: `GET /metrics`
