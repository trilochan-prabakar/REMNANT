// Package engines instrumentation overlay for REMNANT's pinned Trickster v2.2.0 build.
package engines

import (
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"io"
	"net/http"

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

func remnantPCFEventWithFlightHash(pr *proxyRequest, event, role string, extra logging.Pairs, flightHash string) {
	fields := remnantPCFFieldsWithFlightHash(pr, role, flightHash)
	fields["remnant_event"] = event
	for key, value := range extra {
		fields[key] = value
	}
	logger.InfoSynchronous("remnant_pcf_observation", fields)
}

func remnantPCFEvent(pr *proxyRequest, event, role string, extra logging.Pairs) {
	remnantPCFEventWithFlightHash(pr, event, role, extra, "")
}

// remnantPCFClient preserves ResponseWriter behavior and exposes the underlying
// writer chain to http.ResponseController. PCF headers are flushed before body data.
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

func (w remnantPCFClientWriter) Header() http.Header {
	if rw, ok := w.Writer.(http.ResponseWriter); ok {
		return rw.Header()
	}
	return make(http.Header)
}

func (w remnantPCFClientWriter) WriteHeader(code int) {
	if rw, ok := w.Writer.(http.ResponseWriter); ok {
		rw.WriteHeader(code)
	}
}

func (w remnantPCFClientWriter) Unwrap() http.ResponseWriter {
	if rw, ok := w.Writer.(http.ResponseWriter); ok {
		return rw
	}
	return nil
}

func (w remnantPCFClientWriter) FlushError() error {
	rw, ok := w.Writer.(http.ResponseWriter)
	if !ok {
		return errors.New("underlying response writer does not support flushing")
	}
	return http.NewResponseController(rw).Flush()
}

func (w remnantPCFClientWriter) remnantPCFAttachStarted() error {
	if err := w.FlushError(); err != nil {
		return err
	}
	fields := logging.Pairs{
		"remnant_event":        "pcf_client_registered",
		"remnant_header_flush": "success",
	}
	for key, value := range w.fields {
		fields[key] = value
	}
	logger.InfoSynchronous("remnant_pcf_observation", fields)
	return nil
}

 // remnantPCFChunkWritten makes each newly available PCF chunk visible to the
 // attached client instead of waiting for net/http's response buffer to fill.
 func (w remnantPCFClientWriter) remnantPCFChunkWritten(n int) error {
 	if err := w.FlushError(); err != nil {
 		fields := logging.Pairs{
 			"remnant_event": "pcf_client_chunk_flush_failed",
 			"chunk_bytes": n,
 			"flush_error": err.Error(),
 		}
 		for key, value := range w.fields {
 			fields[key] = value
 		}
 		logger.InfoSynchronous("remnant_pcf_observation", fields)
 		return err
 	}
 	fields := logging.Pairs{
 		"remnant_event": "pcf_client_chunk_flushed",
 		"chunk_bytes": n,
 	}
 	for key, value := range w.fields {
 		fields[key] = value
 	}
 	logger.InfoSynchronous("remnant_pcf_observation", fields)
 	return nil
 }
