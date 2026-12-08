// Package runtime defines the one contract every agent runtime implements.
// Adapters report events; they never decide task state. The control plane owns transitions.
package runtime

import (
	"context"
	"errors"
	"time"
)

// Health states a runtime or provider may report.
const (
	StateReady       = "ready"
	StateMissing     = "missing"
	StateUnauth      = "unauthenticated"
	StateRateLimited = "rate_limited"
	StateBroken      = "broken"
)

var (
	ErrGone        = errors.New("runtime handle is gone")
	ErrUnsupported = errors.New("runtime does not support this operation")
)

type Meta struct {
	ID           string   `json:"id"`
	Name         string   `json:"name"`
	Version      string   `json:"version"`
	Binary       string   `json:"binary"`
	ConfigPath   string   `json:"config_path"`
	Capabilities []string `json:"capabilities"`
}

type ProviderHealth struct {
	Provider  string    `json:"provider"`
	State     string    `json:"state"`
	Models    []string  `json:"models,omitempty"`
	Detail    string    `json:"detail,omitempty"`
	CheckedAt time.Time `json:"checked_at"`
}

type Health struct {
	State     string           `json:"state"`
	CheckedAt time.Time        `json:"checked_at"`
	Detail    string           `json:"detail,omitempty"`
	Providers []ProviderHealth `json:"providers,omitempty"`
}

// Action is a side effect that requires an approval before it may run.
type Action struct {
	Executable     string         `json:"executable"`
	Argv           []string       `json:"argv"`
	Cwd            string         `json:"cwd"`
	WriteScope     []string       `json:"write_scope,omitempty"`
	NetworkScope   []string       `json:"network_scope,omitempty"`
	EnvKeyNames    []string       `json:"env_key_names,omitempty"`
	ResourceLimits map[string]any `json:"resource_limits,omitempty"`
}

type Limits struct {
	WallClock  time.Duration `json:"wall_clock"`
	MaxCostUSD float64       `json:"max_cost_usd"`
}

type RunInput struct {
	RunID        string   `json:"run_id"`
	AgentID      string   `json:"agent_id"`
	Objective    string   `json:"objective"`
	SystemPrompt string   `json:"system_prompt,omitempty"`
	Cwd          string   `json:"cwd"`
	Models       []string `json:"models,omitempty"`
	Action       *Action  `json:"action,omitempty"`
	Limits       Limits   `json:"limits"`
}

type Handle struct {
	Runtime  string `json:"runtime"`
	NativeID string `json:"native_id"`
	RunDir   string `json:"run_dir,omitempty"`
}

type Event struct {
	Type    string         `json:"type"`
	Payload map[string]any `json:"payload,omitempty"`
	// Key is the producer's stable identity for this event. Two deliveries with the same key are
	// the same event and must not be stored twice. Empty means "no dedupe identity".
	Key string `json:"key,omitempty"`
}

// Runtime is implemented once per installed CLI plus the deterministic fake.
type Runtime interface {
	Meta() Meta
	Health(ctx context.Context) Health
	Launch(ctx context.Context, in RunInput) (Handle, error)
	// Stream blocks until the run ends, emitting events in order. It must stop on ctx cancellation.
	Stream(ctx context.Context, h Handle, emit func(Event) error) error
	Cancel(ctx context.Context, h Handle) error
	// Resume releases a run waiting on an approval decision.
	Resume(ctx context.Context, h Handle, approvalID string, approved bool) error
	// Reattach reconnects to a run that survived a control-plane restart.
	Reattach(ctx context.Context, h Handle) error
	// Kill force-terminates a run that ignored cancellation.
	Kill(ctx context.Context, h Handle) error
}
