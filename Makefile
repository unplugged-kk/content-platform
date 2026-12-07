.PHONY: help doctor status test test-contracts lint \
        migrate-all verify-all \
        dev-contentforge dev-video-factory dev-reel-factory dev-aios dev-ceh \
        test-contentforge test-video-factory test-reel-factory test-aios test-ceh

help: ## List available root platform targets
	@grep -E '^[a-zA-Z0-9_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-22s\033[0m %s\n", $$1, $$2}'

doctor: ## Check local polyglot toolchains (git, python3, uv, node, go, ffmpeg, docker)
	@bash tools/doctor.sh

status: ## Show migration presence and git status across components
	@echo "=== content-platform component status ==="
	@for p in apps/ceh services/aios apps/video-factory apps/reel-factory apps/contentforge; do \
		if [ -d "$$p" ]; then printf "  [IMPORTED]    %s\n" "$$p"; else printf "  [NOT IMPORTED] %s\n" "$$p"; fi; \
	done
	@echo ""
	@git status -sb

# ---------- Migration ----------

migrate-all: ## Run history-preserving subtree imports in dependency order
	@bash tools/migrate-all.sh

verify-all: ## Verify git parity and native test suites for all imported apps
	@bash tools/verify-migration.sh all

# ---------- Contracts ----------

test-contracts: ## Run language-neutral JSON schema & contract compatibility tests
	@python3 -m unittest discover -s tests/contracts -v

# ---------- Per-App Test Delegators ----------

test-ceh: ## Run CEH native pytest suite
	@test -d apps/ceh || { echo "apps/ceh not yet imported"; exit 1; }
	@cd apps/ceh && uv run pytest -q

test-aios: ## Run AIOS Go test suite (requires Postgres 17 via services/aios make dev-db)
	@test -d services/aios || { echo "services/aios not yet imported"; exit 1; }
	@$(MAKE) -C services/aios test

test-video-factory: ## Run Video Factory native Python + Node adapter tests
	@test -d apps/video-factory || { echo "apps/video-factory not yet imported"; exit 1; }
	@cd apps/video-factory && python3 -m pytest tests -q -rs && node --test contentos/adapters/v1/*.test.mjs

test-reel-factory: ## Run Reel Factory native pytest suite & frontend TypeScript build
	@test -d apps/reel-factory || { echo "apps/reel-factory not yet imported"; exit 1; }
	@cd apps/reel-factory && uv run pytest -v && (cd frontend && npm run build)

test-contentforge: ## Run ContentForge TypeScript check & hermetic unit tests
	@test -d apps/contentforge || { echo "apps/contentforge not yet imported"; exit 1; }
	@cd apps/contentforge && npm run check && npm run test:unit

test: test-contracts ## Run contract tests + tests for every currently imported component
	@if [ -d apps/ceh ]; then $(MAKE) test-ceh; fi
	@if [ -d services/aios ]; then $(MAKE) test-aios; fi
	@if [ -d apps/video-factory ]; then $(MAKE) test-video-factory; fi
	@if [ -d apps/reel-factory ]; then $(MAKE) test-reel-factory; fi
	@if [ -d apps/contentforge ]; then $(MAKE) test-contentforge; fi

lint: ## Run static checks across scripts and imported components
	@bash -n tools/*.sh
	@if [ -d services/aios ]; then $(MAKE) -C services/aios vet; fi
	@if [ -d apps/contentforge ]; then cd apps/contentforge && npm run check; fi

# ---------- Per-App Dev Delegators ----------

dev-contentforge: ## Start ContentForge dev server
	@cd apps/contentforge && npm run dev

dev-video-factory: ## Start Video Factory local Creator Studio (:4310)
	@cd apps/video-factory && ./contentos.sh dashboard

dev-reel-factory: ## Start Reel Factory FastAPI backend (:8000)
	@cd apps/reel-factory && uv run uvicorn reel_factory.api.main:app --reload --port 8000

dev-aios: ## Start AIOS control plane (:8080)
	@$(MAKE) -C services/aios run

dev-ceh: ## Show CEH registry status
	@cd apps/ceh && uv run ceh status
