package engine

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"sort"

	"github.com/unplugged-kk/aios/internal/runtime"
)

// CanonicalizationVersion pins how an approval is hashed. Changing the algorithm means a new version.
const CanonicalizationVersion = "v1"

// Canonicalize returns deterministic JSON: object keys sorted, no insignificant whitespace.
func Canonicalize(v any) ([]byte, error) {
	raw, err := json.Marshal(v)
	if err != nil {
		return nil, err
	}
	var generic any
	if err := json.Unmarshal(raw, &generic); err != nil {
		return nil, err
	}
	return marshalCanonical(generic)
}

func marshalCanonical(v any) ([]byte, error) {
	switch t := v.(type) {
	case map[string]any:
		keys := make([]string, 0, len(t))
		for k := range t {
			keys = append(keys, k)
		}
		sort.Strings(keys)
		buf := []byte("{")
		for i, k := range keys {
			if i > 0 {
				buf = append(buf, ',')
			}
			kb, err := json.Marshal(k)
			if err != nil {
				return nil, err
			}
			vb, err := marshalCanonical(t[k])
			if err != nil {
				return nil, err
			}
			buf = append(buf, kb...)
			buf = append(buf, ':')
			buf = append(buf, vb...)
		}
		return append(buf, '}'), nil
	case []any:
		buf := []byte("[")
		for i, item := range t {
			if i > 0 {
				buf = append(buf, ',')
			}
			vb, err := marshalCanonical(item)
			if err != nil {
				return nil, err
			}
			buf = append(buf, vb...)
		}
		return append(buf, ']'), nil
	default:
		return json.Marshal(v)
	}
}

func sha256hex(b []byte) string {
	sum := sha256.Sum256(b)
	return hex.EncodeToString(sum[:])
}

// HashPayload hashes the exact bytes shown to the human.
func HashPayload(version string, payload json.RawMessage) (string, error) {
	if version != CanonicalizationVersion {
		return "", fmt.Errorf("unsupported canonicalization version %q", version)
	}
	var generic any
	if err := json.Unmarshal(payload, &generic); err != nil {
		return "", err
	}
	canon, err := marshalCanonical(generic)
	if err != nil {
		return "", err
	}
	return sha256hex(canon), nil
}

// HashAction hashes the executable identity, argv, scopes and limits - what would actually run.
func HashAction(version string, a runtime.Action) (string, error) {
	if version != CanonicalizationVersion {
		return "", fmt.Errorf("unsupported canonicalization version %q", version)
	}
	normalized := runtime.Action{
		Executable:     a.Executable,
		Argv:           append([]string{}, a.Argv...),
		Cwd:            a.Cwd,
		WriteScope:     append([]string{}, a.WriteScope...),
		NetworkScope:   append([]string{}, a.NetworkScope...),
		EnvKeyNames:    append([]string{}, a.EnvKeyNames...),
		ResourceLimits: a.ResourceLimits,
	}
	sort.Strings(normalized.WriteScope)
	sort.Strings(normalized.NetworkScope)
	sort.Strings(normalized.EnvKeyNames)
	canon, err := Canonicalize(normalized)
	if err != nil {
		return "", err
	}
	return sha256hex(canon), nil
}
