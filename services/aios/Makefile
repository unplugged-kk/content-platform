# Kishore Agent OS - Phase 2 slice
DSN ?= postgres://aios:aios@127.0.0.1:55433/aios_test?sslmode=disable
DEV_DSN ?= postgres://aios:aios@127.0.0.1:55433/aios_dev?sslmode=disable
ADDR ?= 127.0.0.1:8080

.PHONY: build vet test test-v dev-db run e2e clean

build:
	go build -o bin/aiosd ./cmd/aiosd

vet:
	go vet ./...

test:
	AIOS_TEST_DSN="$(DSN)" go test -count=1 ./...

test-v:
	AIOS_TEST_DSN="$(DSN)" go test -count=1 -v ./...

# A throwaway Postgres for this machine. Nothing is installed globally.
dev-db:
	docker run -d --name aios-pg -e POSTGRES_USER=aios -e POSTGRES_PASSWORD=aios \
		-e POSTGRES_DB=aios_test -p 55433:5432 postgres:17-alpine || true
	@sleep 8
	PGPASSWORD=aios psql -h 127.0.0.1 -p 55433 -U aios -d aios_test -tAc \
		"select 1 from pg_database where datname='aios_dev'" | grep -q 1 || \
		PGPASSWORD=aios psql -h 127.0.0.1 -p 55433 -U aios -d aios_test -c "create database aios_dev"

run: build
	AIOS_DATABASE_URL="$(DEV_DSN)" ./bin/aiosd -addr $(ADDR) -fake-dir /tmp/aios-fake -fake-script approval

e2e: build
	AIOS_DATABASE_URL="$(DEV_DSN)" ./bin/aiosd -addr $(ADDR) -fake-dir /tmp/aios-fake -fake-script approval & \
		sleep 2; ./scripts/e2e.sh http://$(ADDR)

clean:
	rm -rf bin
