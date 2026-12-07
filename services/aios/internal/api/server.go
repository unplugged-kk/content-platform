// Package api is the Phase 2 HTTP surface: tasks, runs, events (SSE with seq replay), approvals,
// the executor gate, and health. No UI beyond a minimal health page.
package api

import (
	"context"
	"encoding/json"
	"fmt"
	"log/slog"
	"net/http"
	"strconv"
	"time"

	"github.com/unplugged-kk/aios/internal/engine"
	"github.com/unplugged-kk/aios/internal/runtime"
	"github.com/unplugged-kk/aios/internal/store"
)

type Server struct {
	eng *engine.Engine
	st  *store.Store
	log *slog.Logger
	mux *http.ServeMux
}

func New(eng *engine.Engine, st *store.Store, log *slog.Logger) *Server {
	if log == nil {
		log = slog.Default()
	}
	s := &Server{eng: eng, st: st, log: log, mux: http.NewServeMux()}
	s.routes()
	return s
}

func (s *Server) Handler() http.Handler { return s.mux }

func (s *Server) routes() {
	s.mux.HandleFunc("POST /api/tasks", s.createTask)
	s.mux.HandleFunc("GET /api/tasks/{id}", s.getTask)
	s.mux.HandleFunc("POST /api/tasks/{id}/plan", s.planTask)
	s.mux.HandleFunc("POST /api/tasks/{id}/runs", s.startRun)
	s.mux.HandleFunc("GET /api/runs/{id}", s.getRun)
	s.mux.HandleFunc("GET /api/runs/{id}/events", s.events)
	s.mux.HandleFunc("POST /api/runs/{id}/cancel", s.cancelRun)
	s.mux.HandleFunc("POST /api/runs/{id}/approvals", s.requestApproval)
	s.mux.HandleFunc("GET /api/approvals", s.listApprovals)
	s.mux.HandleFunc("GET /api/approvals/{id}", s.getApproval)
	s.mux.HandleFunc("POST /api/approvals/{id}/decision", s.decideApproval)
	s.mux.HandleFunc("POST /api/approvals/{id}/authorize", s.authorize)
	s.mux.HandleFunc("GET /api/health", s.healthJSON)
	s.mux.HandleFunc("GET /health", s.healthPage)
}

func writeJSON(w http.ResponseWriter, code int, v any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(code)
	_ = json.NewEncoder(w).Encode(v)
}

func errJSON(w http.ResponseWriter, code int, msg string) {
	writeJSON(w, code, map[string]string{"error": msg})
}

func (s *Server) createTask(w http.ResponseWriter, r *http.Request) {
	var body struct {
		Objective string `json:"objective"`
	}
	if err := json.NewDecoder(r.Body).Decode(&body); err != nil || body.Objective == "" {
		errJSON(w, 400, "objective is required")
		return
	}
	task, err := s.eng.CreateTask(r.Context(), body.Objective)
	if err != nil {
		errJSON(w, 500, err.Error())
		return
	}
	writeJSON(w, 201, task)
}

func (s *Server) getTask(w http.ResponseWriter, r *http.Request) {
	task, err := s.st.GetTask(r.Context(), r.PathValue("id"))
	if err != nil {
		errJSON(w, 404, err.Error())
		return
	}
	writeJSON(w, 200, task)
}

func (s *Server) planTask(w http.ResponseWriter, r *http.Request) {
	var body struct {
		Plan json.RawMessage `json:"plan"`
	}
	if err := json.NewDecoder(r.Body).Decode(&body); err != nil {
		errJSON(w, 400, "plan is required")
		return
	}
	task, err := s.eng.Plan(r.Context(), r.PathValue("id"), body.Plan)
	if err != nil {
		errJSON(w, 409, err.Error())
		return
	}
	writeJSON(w, 200, task)
}

func (s *Server) startRun(w http.ResponseWriter, r *http.Request) {
	var body struct {
		AgentID string          `json:"agent_id"`
		Runtime string          `json:"runtime"`
		Action  *runtime.Action `json:"action,omitempty"`
	}
	if err := json.NewDecoder(r.Body).Decode(&body); err != nil || body.AgentID == "" || body.Runtime == "" {
		errJSON(w, 400, "agent_id and runtime are required")
		return
	}
	run, err := s.eng.StartRun(r.Context(), r.PathValue("id"), body.AgentID, body.Runtime, body.Action)
	if err != nil {
		errJSON(w, 409, err.Error())
		return
	}
	writeJSON(w, 201, run)
}

func (s *Server) getRun(w http.ResponseWriter, r *http.Request) {
	run, err := s.st.GetRun(r.Context(), r.PathValue("id"))
	if err != nil {
		errJSON(w, 404, err.Error())
		return
	}
	writeJSON(w, 200, run)
}

// events streams committed events. `after` replays from a cursor; delivery is at-least-once and the
// client is expected to dedupe on (run_id, seq).
func (s *Server) events(w http.ResponseWriter, r *http.Request) {
	runID := r.PathValue("id")
	after, _ := strconv.ParseInt(r.URL.Query().Get("after"), 10, 64)
	flusher, ok := w.(http.Flusher)
	if !ok {
		errJSON(w, 500, "streaming unsupported")
		return
	}
	w.Header().Set("Content-Type", "text/event-stream")
	w.Header().Set("Cache-Control", "no-cache")
	w.Header().Set("Connection", "keep-alive")
	w.WriteHeader(200)
	flusher.Flush()

	ticker := time.NewTicker(100 * time.Millisecond)
	defer ticker.Stop()
	for {
		events, err := s.st.EventsAfter(r.Context(), runID, after, 200)
		if err != nil {
			fmt.Fprintf(w, "event: error\ndata: %q\n\n", err.Error())
			flusher.Flush()
			return
		}
		for _, ev := range events {
			payload, _ := json.Marshal(ev)
			fmt.Fprintf(w, "id: %d\nevent: %s\ndata: %s\n\n", ev.Seq, ev.Type, payload)
			after = ev.Seq
		}
		if len(events) > 0 {
			flusher.Flush()
		}
		if run, err := s.st.GetRun(r.Context(), runID); err == nil {
			switch run.State {
			case "succeeded", "failed", "cancelled":
				if len(events) == 0 {
					return
				}
			}
		}
		select {
		case <-r.Context().Done():
			return
		case <-ticker.C:
		}
	}
}

func (s *Server) cancelRun(w http.ResponseWriter, r *http.Request) {
	state, err := s.eng.Cancel(r.Context(), r.PathValue("id"))
	if err != nil {
		errJSON(w, 409, err.Error())
		return
	}
	writeJSON(w, 200, map[string]string{"state": state})
}

func (s *Server) requestApproval(w http.ResponseWriter, r *http.Request) {
	var body struct {
		Kind        string          `json:"kind"`
		ActionClass string          `json:"action_class"`
		RuleID      string          `json:"rule_id"`
		Reason      string          `json:"reason"`
		Payload     json.RawMessage `json:"payload"`
		Action      runtime.Action  `json:"action"`
		TTLSeconds  int             `json:"ttl_seconds"`
	}
	if err := json.NewDecoder(r.Body).Decode(&body); err != nil || body.Kind == "" || body.ActionClass == "" {
		errJSON(w, 400, "kind and action_class are required")
		return
	}
	if body.RuleID == "" {
		body.RuleID = "policy-v1/default"
	}
	ap, err := s.eng.RequestApproval(r.Context(), r.PathValue("id"), body.Kind, body.ActionClass, body.Payload, body.Action, body.RuleID, body.Reason)
	if err != nil {
		errJSON(w, 409, err.Error())
		return
	}
	writeJSON(w, 201, ap)
}

func (s *Server) listApprovals(w http.ResponseWriter, r *http.Request) {
	items, err := s.st.PendingApprovals(r.Context())
	if err != nil {
		errJSON(w, 500, err.Error())
		return
	}
	writeJSON(w, 200, items)
}

func (s *Server) getApproval(w http.ResponseWriter, r *http.Request) {
	ap, err := s.st.GetApproval(r.Context(), r.PathValue("id"))
	if err != nil {
		errJSON(w, 404, err.Error())
		return
	}
	writeJSON(w, 200, ap)
}

func (s *Server) decideApproval(w http.ResponseWriter, r *http.Request) {
	var body struct {
		Decision string `json:"decision"`
		By       string `json:"by"`
		Note     string `json:"note"`
	}
	if err := json.NewDecoder(r.Body).Decode(&body); err != nil {
		errJSON(w, 400, "decision is required")
		return
	}
	if body.By == "" {
		body.By = "kishore"
	}
	ap, err := s.eng.Decide(r.Context(), r.PathValue("id"), body.Decision, body.By, body.Note)
	if err != nil {
		errJSON(w, 409, err.Error())
		return
	}
	writeJSON(w, 200, ap)
}

// authorize is the executor gate. It re-derives both hashes from the request and refuses on any
// mismatch, expiry or missing decision. Nothing else may authorise a side effect.
func (s *Server) authorize(w http.ResponseWriter, r *http.Request) {
	var body struct {
		Action  runtime.Action  `json:"action"`
		Payload json.RawMessage `json:"payload"`
	}
	if err := json.NewDecoder(r.Body).Decode(&body); err != nil {
		errJSON(w, 400, "action and payload are required")
		return
	}
	ap, err := s.eng.Authorize(r.Context(), r.PathValue("id"), body.Action, body.Payload)
	if err != nil {
		errJSON(w, 403, err.Error())
		return
	}
	writeJSON(w, 200, map[string]any{"authorized": true, "approval": ap})
}

func (s *Server) healthJSON(w http.ResponseWriter, r *http.Request) {
	counts, err := s.st.OutboxCounts(r.Context())
	if err != nil {
		errJSON(w, 500, err.Error())
		return
	}
	writeJSON(w, 200, map[string]any{
		"runtimes": s.eng.Health(r.Context()),
		"outbox":   counts,
		"time":     time.Now().UTC(),
	})
}

func (s *Server) healthPage(w http.ResponseWriter, r *http.Request) {
	health := s.eng.Health(r.Context())
	counts, _ := s.st.OutboxCounts(r.Context())
	w.Header().Set("Content-Type", "text/html; charset=utf-8")
	fmt.Fprintf(w, `<!doctype html><html><head><meta charset="utf-8"><title>Kishore Agent OS - health</title>
<style>body{background:#101010;color:#f2f2f2;font:14px ui-monospace,Menlo,monospace;margin:2rem}
h1{font-size:1.1rem;color:#00d992}table{border-collapse:collapse}td,th{padding:.3rem .8rem;border-bottom:1px solid #3d3a39;text-align:left}
.ready{color:#30d158}.unauthenticated,.missing,.broken{color:#ff453a}</style></head><body>
<h1>Kishore Agent OS - control plane health</h1><p>%s</p>
<table><tr><th>runtime</th><th>state</th><th>detail</th><th>providers</th></tr>`, time.Now().UTC().Format(time.RFC3339))
	for id, h := range health {
		fmt.Fprintf(w, `<tr><td>%s</td><td class="%s">%s</td><td>%s</td><td>`, id, h.State, h.State, h.Detail)
		for _, p := range h.Providers {
			fmt.Fprintf(w, `%s=%s `, p.Provider, p.State)
		}
		fmt.Fprint(w, `</td></tr>`)
	}
	fmt.Fprint(w, `</table><p>outbox: `)
	for k, v := range counts {
		fmt.Fprintf(w, `%s=%d `, k, v)
	}
	fmt.Fprint(w, `</p></body></html>`)
}

// PublishOutbox drains the transactional outbox. In this slice delivery means "handed to the event
// sink"; SSE reads committed events directly, so the sink is a log line and the replay cursor.
func PublishOutbox(ctx context.Context, st *store.Store, owner string, log *slog.Logger, stop <-chan struct{}) {
	ticker := time.NewTicker(200 * time.Millisecond)
	defer ticker.Stop()
	for {
		select {
		case <-stop:
			return
		case <-ctx.Done():
			return
		case <-ticker.C:
			items, err := st.ClaimOutbox(ctx, owner, 50)
			if err != nil {
				log.Error("outbox claim", "err", err)
				continue
			}
			for _, it := range items {
				if err := st.MarkOutboxDone(ctx, it.ID); err != nil {
					log.Error("outbox done", "err", err, "id", it.ID)
					continue
				}
				log.Info("event published", "run", it.RunID, "seq", it.Seq, "type", it.Type, "attempt", it.Attempt)
			}
		}
	}
}
