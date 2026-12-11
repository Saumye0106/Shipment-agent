// ─── Shipment Agent — Jenkins CI/CD Pipeline ────────────────────────────────
// Stages:
//   1. Checkout        – pull latest code from GitHub
//   2. Backend Tests   – pytest (Team Beta's tests)
//   3. Frontend Tests  – vitest unit tests
//   4. Build Images    – docker build for frontend + backend
//   5. Integration     – docker-compose up, smoke test /health
//   6. Push (optional) – push images to registry on main branch
// ─────────────────────────────────────────────────────────────────────────────

pipeline {
    agent any

    environment {
        REGISTRY     = "ghcr.io/saumye0106"
        IMAGE_FE     = "${REGISTRY}/shipment-agent-frontend"
        IMAGE_BE     = "${REGISTRY}/shipment-agent-backend"
        COMPOSE_FILE = "docker-compose.yml"
    }

    stages {

        stage("Checkout") {
            steps {
                checkout scm
                sh "git log -1 --oneline"
            }
        }

        // ── Backend (Team Beta) tests ────────────────────────────────────────
        stage("Backend: Lint & Test") {
            steps {
                dir("backend") {
                    sh """
                        python3 -m venv .venv
                        . .venv/bin/activate
                        pip install -r requirements.txt --quiet
                        pytest --tb=short -q
                    """
                }
            }
        }

        // ── Frontend (Team Alpha) tests ──────────────────────────────────────
        stage("Frontend: Lint & Test") {
            steps {
                dir("frontend") {
                    sh """
                        npm ci --silent
                        npm run lint
                        npm run test
                    """
                }
            }
        }

        // ── Build Docker images ──────────────────────────────────────────────
        stage("Build Images") {
            steps {
                sh """
                    docker compose -f ${COMPOSE_FILE} build --no-cache
                """
            }
        }

        // ── Integration smoke test ───────────────────────────────────────────
        stage("Integration Smoke Test") {
            steps {
                sh """
                    # Start stack with mock APIs (no real keys needed)
                    MOCK_PRICING=true MOCK_CONGESTION=true \
                    docker compose -f ${COMPOSE_FILE} up -d

                    # Wait for backend health check
                    for i in \$(seq 1 20); do
                        curl -sf http://localhost:8000/health && break || sleep 3
                    done

                    # Quick end-to-end POST /ship test
                    curl -sf -X POST http://localhost:8000/ship \
                         -H 'Content-Type: application/json' \
                         -d '{"query":"Ship 100 kg from Dubai to Rotterdam in 7 days under 5000"}' \
                    | python3 -c "
import sys, json
r = json.load(sys.stdin)
assert 'selected_route' in r, 'Missing selected_route'
assert 'cost_breakdown' in r, 'Missing cost_breakdown'
assert 'reasoning' in r, 'Missing reasoning'
print('✅ Smoke test passed')
"
                """
            }
            post {
                always {
                    sh "docker compose -f ${COMPOSE_FILE} down -v || true"
                }
            }
        }

        // ── Push to registry on main branch ─────────────────────────────────
        stage("Push Images") {
            when {
                branch "main"
            }
            steps {
                withCredentials([usernamePassword(
                    credentialsId: "ghcr-credentials",
                    usernameVariable: "GHCR_USER",
                    passwordVariable: "GHCR_TOKEN"
                )]) {
                    sh """
                        echo "\$GHCR_TOKEN" | docker login ghcr.io -u "\$GHCR_USER" --password-stdin
                        docker compose -f ${COMPOSE_FILE} push
                    """
                }
            }
        }
    }

    post {
        failure {
            // Notify team on Discord (configure webhook in Jenkins credentials)
            echo "❌ Pipeline failed — notify team via Discord"
        }
        success {
            echo "✅ All stages passed"
        }
        always {
            // Clean dangling images to save disk
            sh "docker image prune -f || true"
        }
    }
}
