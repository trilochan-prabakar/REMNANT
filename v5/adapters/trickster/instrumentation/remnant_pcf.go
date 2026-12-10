// Package engines instrumentation overlay for REMNANT's pinned Trickster v2.2.0 build.
// This file is copied into pkg/proxy/engines only by Dockerfile.instrumented.
package engines

import (
	"crypto/sha256"
	"encoding/hex"
	"io"

	"github.com/trickstercache/trickster/v2/pkg/observability/logging"
	"github.com/trickstercache/trickster/v2/pkg/observability/logging/logger"
)

func remnantPCFKeyHash(key string) string {
	keyHash := sha256.Sum256([]byte(key))
	return hex.EncodeToString(keyHash[:16])
}

func remnantPCFFieldsWithFlightHash(pr *proxyRequest, role, flightHash string) logging.Pairs {
	if pr == nil {
		return logging.Pairs{}
	}
	if flightHash == "" {
		flightHash = remnantPCFKeyHash(pr.key)
	}
	return logging.Pairs{
		"remnant_role":           role,
		"remnant_flight_id_hash": flightHash,
		"remnant_request_id":     pr.Header.Get("X-Remnant-Request-ID"),
		"remnant_recipient_id":   pr.Header.Get("X-Remnant-Recipient"),
		"remnant_experiment_id":  pr.URL.Query().Get("experiment_id"),
	}
}

func remnantPCFFields(pr *proxyRequest, role string) logging.Pairs {
	return remnantPCFFieldsWithFlightHash(pr, role, "")
}

// remnantPCFEventWithFlightHash records lifecycle observations using a stable
// flight identifier captured before Trickster mutates the request cache key.
func remnantPCFEventWithFlightHash(pr *proxyRequest, event, role string, extra logging.Pairs, flightHash string) {
	fields := remnantPCFFieldsWithFlightHash(pr, role, flightHash)
	fields["remnant_event"] = event
	for key, value := range extra {
		fields[key] = value
	}
	logger.InfoSynchronous("remnant_pcf_observation", fields)
}

// remnantPCFEvent records lifecycle observations using synthetic correlation
// labels and a one-way truncated hash of the internal cache key. It never logs
// credentials or the raw cache key.
func remnantPCFEvent(pr *proxyRequest, event, role string, extra logging.Pairs) {
	remnantPCFEventWithFlightHash(pr, event, role, extra, "")
}

// remnantPCFClient wraps a response writer with metadata that is observed from
// inside ProgressiveCollapseForwarder.AddClient, after the PCF increments its
// active-client count. The wrapper delegates all writes unchanged.
func remnantPCFClientWithFlightHash(pr *proxyRequest, writer io.Writer, role, flightHash string) io.Writer {
	return remnantPCFClientWriter{
		Writer: writer,
		fields: remnantPCFFieldsWithFlightHash(pr, role, flightHash),
	}
}

func remnantPCFClient(pr *proxyRequest, writer io.Writer, role string) io.Writer {
	return remnantPCFClientWithFlightHash(pr, writer, role, "")
}

type remnantPCFClientWriter struct {
	io.Writer
	fields logging.Pairs
}

func (w remnantPCFClientWriter) remnantPCFAttachStarted() {
	fields := logging.Pairs{
		"remnant_event": "pcf_client_registered",
	}
	for key, value := range w.fields {
		fields[key] = value
	}
	logger.InfoSynchronous("remnant_pcf_observation", fields)
}
