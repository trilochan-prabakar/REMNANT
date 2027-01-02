package engines

import (
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"runtime"
	"strings"
	"sync"
	"testing"
)

func TestREMNANTPCFResponseHeadersAreRecipientIsolated(t *testing.T) {
	leaderResponse := &http.Response{
		StatusCode: http.StatusOK,
		Header:     make(http.Header, 8192),
		Body:       io.NopCloser(strings.NewReader("stream-body")),
		Trailer:    http.Header{"X-Stream-Trailer": []string{"preserved"}},
	}
	leaderResponse.Header.Set("Content-Range", "bytes 0-7/8")
	leaderResponse.Header.Set("X-Response-Snapshot", "before-pcf")
	for i := 0; i < 8192; i++ {
		leaderResponse.Header.Set(fmt.Sprintf("X-Seed-%05d", i), "v")
	}

	pcf := NewPCF(leaderResponse, -1, 1<<20)
	if pcf == nil {
		t.Fatal("expected a PCF session")
	}
	// Explicitly release the PCF lifecycle and source body even though this
	// test only inspects response snapshots and never attaches a reader.
	defer pcf.Close()
	defer leaderResponse.Body.Close()
	firstRecipient := pcf.GetResp()
	secondRecipient := pcf.GetResp()
	if firstRecipient == nil || secondRecipient == nil {
		t.Fatal("PCF returned a nil response")
	}
	if firstRecipient == leaderResponse || secondRecipient == leaderResponse {
		t.Fatal("PCF recipient aliases leader response pointer")
	}
	if firstRecipient == secondRecipient {
		t.Fatal("PCF recipients share response pointer")
	}
	if firstRecipient.Body != leaderResponse.Body {
		t.Fatal("response snapshot must preserve the shared stream body")
	}
	if got := firstRecipient.Trailer.Get("X-Stream-Trailer"); got != "preserved" {
		t.Fatalf("response snapshot lost trailer metadata: %q", got)
	}

	// Mutate the original leader response after PCF creation. The recipient
	// snapshots must not observe either map-key or value-slice changes.
	leaderResponse.Header.Set("X-Leader-Only", "leader")
	leaderResponse.Header["X-Response-Snapshot"][0] = "mutated-leader"
	if got := firstRecipient.Header.Get("X-Leader-Only"); got != "" {
		t.Fatalf("first recipient observed leader map mutation: %q", got)
	}
	if got := secondRecipient.Header.Get("X-Response-Snapshot"); got != "before-pcf" {
		t.Fatalf("second recipient observed leader slice mutation: %q", got)
	}

	// Each recipient owns its own header map. Drive the actual response-writer
	// merge path concurrently while mutating only the other recipient/original
	// map; this tests the ownership contract without handing a shared map to
	// PrepareResponseWriter.
	start := make(chan struct{})
	var wg sync.WaitGroup
	wg.Add(3)

	mergeRecipient := func(resp *http.Response) {
		defer wg.Done()
		<-start
		for i := 0; i < 24; i++ {
			recorder := httptest.NewRecorder()
			PrepareResponseWriter(recorder, resp.StatusCode, resp.Header, nil)
			runtime.Gosched()
		}
	}
	go mergeRecipient(firstRecipient)
	go mergeRecipient(secondRecipient)
	go func() {
		defer wg.Done()
		<-start
		for i := 0; i < 96; i++ {
			leaderResponse.Header.Del("Content-Range")
			leaderResponse.Header.Set("Content-Range", fmt.Sprintf("bytes %d-%d/8192", i, i+7))
			leaderResponse.Header.Set("X-Leader-Sequence", fmt.Sprint(i))
			runtime.Gosched()
		}
	}()
	close(start)
	wg.Wait()

	if got := firstRecipient.Header.Get("Content-Range"); got != "bytes 0-7/8" {
		t.Fatalf("first recipient Header changed with leader: %q", got)
	}
	if got := secondRecipient.Header.Get("Content-Range"); got != "bytes 0-7/8" {
		t.Fatalf("second recipient Header changed with leader: %q", got)
	}
	firstRecipient.Header.Set("X-Recipient-Marker", "first")
	if got := secondRecipient.Header.Get("X-Recipient-Marker"); got != "" {
		t.Fatalf("recipient Header is shared: second saw %q", got)
	}
	firstRecipient.Header["X-Response-Snapshot"][0] = "mutated-first"
	if got := secondRecipient.Header.Get("X-Response-Snapshot"); got != "before-pcf" {
		t.Fatalf("recipient header value slices are shared: second saw %q", got)
	}
}
