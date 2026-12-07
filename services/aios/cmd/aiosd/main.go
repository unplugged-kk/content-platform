// aiosd is the Kishore Agent OS control plane (Phase 2 first slice).
// It starts without any provider credentials: runtime health is reported, never required.
package main

import (
	"context"
	"errors"
	"flag"
	"log/slog"
	"net/http"
	"os"
	"os/signal"
	"syscall"
	"time"

	"github.com/unplugged-kk/aios/internal/api"
	"github.com/unplugged-kk/aios/internal/engine"
	"github.com/unplugged-kk/aios/internal/runtime"
	"github.com/unplugged-kk/aios/internal/runtime/fake"
	"github.com/unplugged-kk/aios/internal/runtime/piadapter"
	"github.com/unplugged-kk/aios/internal/store"
)

func main() {
	dsn := flag.String("dsn", envOr("AIOS_DATABASE_URL", "postgres://aios:aios@127.0.0.1:55433/aios_test?sslmode=disable"), "Postgres DSN")
	addr := flag.String("addr", envOr("AIOS_LISTEN_ADDR", "127.0.0.1:8080"), "listen address")
	grace := flag.Duration("grace", 2*time.Second, "cancellation grace period before force kill")
	policy := flag.String("policy-version", "policy-v1", "policy version recorded on approvals")
	fakeDir := flag.String("fake-dir", "", "enable the deterministic fake runtime with this state directory")
	fakeScript := flag.String("fake-script", "ok", "default fake script: ok | approval")
	noReconcile := flag.Bool("no-reconcile", false, "skip startup reconciliation")
	flag.Parse()

	log := slog.New(slog.NewTextHandler(os.Stdout, &slog.HandlerOptions{Level: slog.LevelInfo}))

	ctx, stop := signal.NotifyContext(context.Background(), syscall.SIGINT, syscall.SIGTERM)
	defer stop()

	st, err := store.Open(ctx, *dsn)
	if err != nil {
		log.Error("open store", "err", err)
		os.Exit(1)
	}
	defer st.Close()

	if err := st.Migrate(ctx); err != nil {
		log.Error("migrate", "err", err)
		os.Exit(1)
	}

	eng := engine.New(st, engine.Options{GracePeriod: *grace, PolicyVersion: *policy})
	eng.Register(piadapter.New())
	if *fakeDir != "" {
		fx, ferr := fake.New(*fakeDir)
		if ferr != nil {
			log.Error("fake runtime", "err", ferr)
			os.Exit(1)
		}
		fx.Auto = true
		switch *fakeScript {
		case "approval":
			fx.Default = fake.Script{Steps: []fake.Step{
				{Kind: fake.StepApproval, Name: "send email"},
				{Kind: fake.StepLog, Name: "after approval"},
			}, Action: &runtime.Action{Executable: "/usr/bin/mail", Argv: []string{"--to", "va@example.test"}}}
		default:
			fx.Default = fake.Script{Steps: []fake.Step{{Kind: fake.StepLog, Name: "working"}, {Kind: fake.StepDone, Name: "finished"}}}
		}
		eng.Register(fx)
	}

	if !*noReconcile {
		reattached, lost, expired, rerr := eng.Reconcile(ctx)
		if rerr != nil {
			log.Error("reconcile", "err", rerr)
		} else {
			log.Info("reconciled", "reattached", reattached, "lost", lost, "expired_approvals", expired)
		}
	}

	pubStop := make(chan struct{})
	host, _ := os.Hostname()
	go api.PublishOutbox(ctx, st, host, log, pubStop)

	srv := &http.Server{Addr: *addr, Handler: api.New(eng, st, log).Handler(), ReadHeaderTimeout: 10 * time.Second}
	go func() {
		log.Info("listening", "addr", *addr)
		if err := srv.ListenAndServe(); err != nil && !errors.Is(err, http.ErrServerClosed) {
			log.Error("serve", "err", err)
			stop()
		}
	}()

	<-ctx.Done()
	close(pubStop)
	shutdownCtx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	_ = srv.Shutdown(shutdownCtx)
	log.Info("stopped")
}

func envOr(k, def string) string {
	if v := os.Getenv(k); v != "" {
		return v
	}
	return def
}
