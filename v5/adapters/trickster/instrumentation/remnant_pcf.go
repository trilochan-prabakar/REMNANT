// Package engines instrumentation overlay for REMNANT's pinned Trickster v2.2.0 build.
// This file is copied into pkg/proxy/engines only by Dockerfile.instrumented.
package engines

import (
	"crypto/sha256"
	"encoding/hex"

	"github.com/trickstercache/trickster/v2/pkg/observability/logging"
	"github.com/trickstercache/trickster/v2/pkg/observability/logging/logger"
)

// remnantPCFEvent records direct observations at the PCF session/AddClient call
// sites. It intentionally records only synthetic correlation labels and a
// one-way truncated hash of the internal cache key; it never logs credentials
// or the raw cache key.
func remnantPCFEvent(pr *proxyRequest, event, role string, extra logging.Pairs) {
	if pr == nil {
		return
	}
	keyHash := sha256.Sum256([]byte(pr.key))
	fields := logging.Pairs{
		"remnant_event":          event,
		"remnant_role":           role,
		"remnant_flight_id_hash": hex.EncodeToString(keyHash[:16]),
		"remnant_request_id":     pr.Header.Get("X-Remnant-Request-ID"),
		"remnant_recipient_id":   pr.Header.Get("X-Remnant-Recipient"),
		"remnant_experiment_id":  pr.URL.Query().Get("experiment_id"),
	}
	for key, value := range extra {
		fields[key] = value
	}
	logger.InfoSynchronous("remnant_pcf_observation", fields)
}
