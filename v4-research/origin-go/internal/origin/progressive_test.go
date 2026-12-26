package origin

import (
	"bytes"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"testing"
	"time"
)

func postGateAction(t *testing.T, controlURL, experimentID, action string) {
	t.Helper()
	req, err := http.NewRequest(http.MethodPost,
		fmt.Sprintf("%s/v1/control/experiments/%s/%s", controlURL, experimentID, action), nil)
	if err != nil {
		t.Fatal(err)
	}
	resp, err := http.DefaultClient.Do(req)
	if err != nil {
		t.Fatal(err)
	}
	defer resp.Body.Close()
	if resp.StatusCode != http.StatusOK {
		body, _ := io.ReadAll(resp.Body)
		t.Fatalf("%s returned %s: %s", action, resp.Status, body)
	}
}

func TestT1HeadersAreVisibleWhileBodyRemainsGated(t *testing.T) {
	s, events := fixture(t)
	configure(t, s, Config{
		ExperimentID: "t1", TrialID: "trial-1", ScenarioID: "T1",
		Chunks: []string{"body-after-header-barrier"}, HoldBody: true,
	})
	data := httptest.NewServer(s.DataHandler())
	defer data.Close()
	control := httptest.NewServer(s.ControlHandler(""))
	defer control.Close()

	req, err := http.NewRequest(http.MethodGet, data.URL+"/v1/response?experiment_id=t1", nil)
	if err != nil { t.Fatal(err) }
	req.Header.Set("X-Remnant-Request-ID", "runner-test-t1")
	resp, err := http.DefaultClient.Do(req)
	if err != nil {
		t.Fatal(err)
	}
	defer resp.Body.Close()
	if resp.StatusCode != http.StatusOK {
		t.Fatalf("unexpected status: %s", resp.Status)
	}
	waitEvent(t, events, "origin_headers_flushed")

	bodyResult := make(chan []byte, 1)
	errorResult := make(chan error, 1)
	go func() {
		body, readErr := io.ReadAll(resp.Body)
		if readErr != nil {
			errorResult <- readErr
			return
		}
		bodyResult <- body
	}()

	select {
	case body := <-bodyResult:
		t.Fatalf("body escaped before T1 release: %q", body)
	case err := <-errorResult:
		t.Fatalf("body read failed before T1 release: %v", err)
	case <-time.After(75 * time.Millisecond):
		// Headers are observable, but the response body is still held.
	}

	postGateAction(t, control.URL, "t1", "release-body")

	select {
	case body := <-bodyResult:
		if !bytes.Equal(body, []byte("body-after-header-barrier")) {
			t.Fatalf("unexpected body after release: %q", body)
		}
	case err := <-errorResult:
		t.Fatalf("body read failed after T1 release: %v", err)
	case <-time.After(2 * time.Second):
		t.Fatal("body did not complete after T1 release")
	}

	var headersSeq, flushedSeq, releaseSeq, completeSeq uint64
	for _, event := range events.Snapshot(0, 100) {
		switch event.EventType {
		case "origin_request_received":
			if event.Payload["runner_request_id"] != "runner-test-t1" { t.Fatalf("T1 runner request ID not correlated: %#v", event.Payload) }
		case "origin_headers_sent":
			headersSeq = event.Sequence
		case "origin_headers_flushed":
			flushedSeq = event.Sequence
		case "body_gate_released":
			releaseSeq = event.Sequence
		case "origin_body_completed":
			completeSeq = event.Sequence
		}
	}
	if !(headersSeq > 0 && headersSeq < flushedSeq && flushedSeq < releaseSeq && releaseSeq < completeSeq) {
		t.Fatalf("invalid T1 event order: headers=%d flushed=%d release=%d complete=%d",
			headersSeq, flushedSeq, releaseSeq, completeSeq)
	}
}

func TestT2FirstChunkIsObservableBeforeLaterChunksAreReleased(t *testing.T) {
	s, events := fixture(t)
	configure(t, s, Config{
		ExperimentID: "t2", TrialID: "trial-1", ScenarioID: "T2",
		Chunks: []string{"first-", "second-", "third"}, GateAfterFirstChunk: true,
	})
	data := httptest.NewServer(s.DataHandler())
	defer data.Close()
	control := httptest.NewServer(s.ControlHandler(""))
	defer control.Close()

	req, err := http.NewRequest(http.MethodGet, data.URL+"/v1/response?experiment_id=t2", nil)
	if err != nil { t.Fatal(err) }
	req.Header.Set("X-Remnant-Request-ID", "runner-test-t2")
	resp, err := http.DefaultClient.Do(req)
	if err != nil {
		t.Fatal(err)
	}
	defer resp.Body.Close()
	if resp.StatusCode != http.StatusOK {
		t.Fatalf("unexpected status: %s", resp.Status)
	}

	first := make([]byte, len("first-"))
	if _, err := io.ReadFull(resp.Body, first); err != nil {
		t.Fatalf("read first chunk: %v", err)
	}
	if string(first) != "first-" {
		t.Fatalf("unexpected first chunk: %q", first)
	}
	waitEvent(t, events, "origin_chunk_sent")

	secondResult := make(chan []byte, 1)
	secondError := make(chan error, 1)
	go func() {
		second := make([]byte, len("second-"))
		if _, readErr := io.ReadFull(resp.Body, second); readErr != nil {
			secondError <- readErr
			return
		}
		secondResult <- second
	}()

	select {
	case second := <-secondResult:
		t.Fatalf("second chunk escaped before T2 release: %q", second)
	case err := <-secondError:
		t.Fatalf("second chunk read failed before T2 release: %v", err)
	case <-time.After(75 * time.Millisecond):
		// The first chunk is available; the second remains behind the barrier.
	}

	postGateAction(t, control.URL, "t2", "release-chunk")
	select {
	case second := <-secondResult:
		if string(second) != "second-" {
			t.Fatalf("unexpected second chunk: %q", second)
		}
	case err := <-secondError:
		t.Fatalf("second chunk read failed after T2 release: %v", err)
	case <-time.After(2 * time.Second):
		t.Fatal("second chunk did not arrive after T2 release")
	}

	waitForEventCount(t, events, "origin_chunk_sent", 2)
	postGateAction(t, control.URL, "t2", "release-chunk")
	third := make([]byte, len("third"))
	if _, err := io.ReadFull(resp.Body, third); err != nil {
		t.Fatalf("read third chunk after second release: %v", err)
	}
	if string(third) != "third" {
		t.Fatalf("unexpected third chunk: %q", third)
	}
	if _, err := io.ReadAll(resp.Body); err != nil {
		t.Fatalf("finish response body: %v", err)
	}

	var firstChunkSeq, firstReleaseSeq, secondChunkSeq uint64
	releaseCount := 0
	for _, event := range events.Snapshot(0, 100) {
		switch event.EventType {
		case "origin_request_received":
			if event.Payload["runner_request_id"] != "runner-test-t2" { t.Fatalf("T2 runner request ID not correlated: %#v", event.Payload) }
		case "origin_chunk_sent":
			var index int
			switch value := event.Payload["chunk_index"].(type) {
			case int:
				index = value
			case float64:
				index = int(value)
			default:
				continue
			}
			if index == 0 {
				firstChunkSeq = event.Sequence
			}
			if index == 1 {
				secondChunkSeq = event.Sequence
			}
		case "chunk_gate_released":
			releaseCount++
			if releaseCount == 1 {
				firstReleaseSeq = event.Sequence
			}
		}
	}
	if !(firstChunkSeq > 0 && firstChunkSeq < firstReleaseSeq && firstReleaseSeq < secondChunkSeq) {
		t.Fatalf("invalid T2 event order: first=%d release=%d second=%d",
			firstChunkSeq, firstReleaseSeq, secondChunkSeq)
	}
}

func waitForEventCount(t *testing.T, events *Recorder, eventType string, want int) {
	t.Helper()
	deadline := time.Now().Add(2 * time.Second)
	for time.Now().Before(deadline) {
		count := 0
		for _, event := range events.Snapshot(0, 100) {
			if event.EventType == eventType {
				count++
			}
		}
		if count >= want {
			return
		}
		time.Sleep(time.Millisecond)
	}
	t.Fatalf("timed out waiting for %d %s events", want, eventType)
}
