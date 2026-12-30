package engines

import (
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync"
	"testing"
	"time"
)

func TestREMNANTPCFHeadersAndChunksFlushProgressively(t *testing.T) {
	body := strings.Repeat("remnant-pcf-body-", 128)
	firstChunk := body[:len(body)/2]
	secondChunk := body[len(firstChunk):]
	headers := make(http.Header)
	headers.Set("Content-Type", "application/octet-stream")
	headers.Set("Content-Length", fmt.Sprint(len(body)))
	originResponse := &http.Response{StatusCode: http.StatusOK, Header: headers}
	pcf := NewPCF(originResponse, int64(len(body)), int64(len(body)))
	if pcf == nil {
		t.Fatal("expected a PCF session")
	}
	var closeOnce sync.Once
	closePCF := func() { closeOnce.Do(pcf.Close) }
	defer closePCF()

	attached := make(chan struct{}, 2)
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		// Match OPC's singleflight capture -> REMNANT observer -> network writer chain.
		capture := &sfResponseCapture{inner: w}
		clientWriter := remnantPCFClient(nil, capture, r.URL.Query().Get("role"))
		PrepareResponseWriter(clientWriter, originResponse.StatusCode, originResponse.Header, nil)
		attached <- struct{}{}
		if err := pcf.AddClient(clientWriter); err != nil {
			t.Errorf("PCF client failed: %v", err)
		}
	}))
	defer server.Close()

	client := &http.Client{Timeout: 5 * time.Second}
	responses := make(chan *http.Response, 2)
	requestErrors := make(chan error, 2)
	for _, role := range []string{"leader", "follower"} {
		go func(role string) {
			resp, err := client.Get(server.URL + "?role=" + role)
			if err != nil {
				requestErrors <- err
				return
			}
			responses <- resp
		}(role)
	}

	for i := 0; i < 2; i++ {
		select {
		case <-attached:
		case err := <-requestErrors:
			t.Fatalf("client did not attach: %v", err)
		case <-time.After(2 * time.Second):
			t.Fatal("both clients did not attach to the PCF session")
		}
	}

	clientResponses := make([]*http.Response, 0, 2)
	for i := 0; i < 2; i++ {
		select {
		case resp := <-responses:
			if resp.StatusCode != http.StatusOK {
				t.Fatalf("unexpected status: %s", resp.Status)
			}
			clientResponses = append(clientResponses, resp)
		case err := <-requestErrors:
			t.Fatalf("response headers were not delivered: %v", err)
		case <-time.After(2 * time.Second):
			t.Fatal("PCF headers were not flushed before body release")
		}
	}

	type bodyResult struct {
		body []byte
		err  error
	}
	firstBytes := make(chan byte, 2)
	bodyResults := make(chan bodyResult, 2)
	bodyErrors := make(chan error, 2)
	for _, resp := range clientResponses {
		go func(resp *http.Response) {
			defer resp.Body.Close()
			first := []byte{0}
			n, err := resp.Body.Read(first)
			if err != nil {
				bodyErrors <- err
				return
			}
			firstBytes <- first[0]
			rest, err := io.ReadAll(resp.Body)
			if err != nil {
				bodyResults <- bodyResult{err: err}
				return
			}
			bodyResults <- bodyResult{body: append(first[:n], rest...)}
		}(resp)
	}

	// No client may receive even the first body byte before the origin gate opens.
	select {
	case b := <-firstBytes:
		t.Fatalf("body byte %q arrived before origin release", b)
	case err := <-bodyErrors:
		t.Fatalf("body read failed before origin release: %v", err)
	case result := <-bodyResults:
		t.Fatalf("body read completed before origin release: %d bytes", len(result.body))
	case <-time.After(100 * time.Millisecond):
	}

	if n, err := pcf.Write([]byte(firstChunk)); err != nil || n != len(firstChunk) {
		t.Fatalf("write first PCF chunk: wrote %d/%d bytes, error=%v", n, len(firstChunk), err)
	}
	for i := 0; i < 2; i++ {
		select {
		case <-firstBytes:
		case err := <-bodyErrors:
			t.Fatalf("recipient did not receive first chunk: %v", err)
		case <-time.After(2 * time.Second):
			t.Fatal("first PCF body chunk was not flushed before the next chunk")
		}
	}
	select {
	case result := <-bodyResults:
		t.Fatalf("body completed before second chunk release: %d bytes", len(result.body))
	case err := <-bodyErrors:
		t.Fatalf("recipient body read failed before second chunk: %v", err)
	case <-time.After(100 * time.Millisecond):
	}

	if n, err := pcf.Write([]byte(secondChunk)); err != nil || n != len(secondChunk) {
		t.Fatalf("write second PCF chunk: wrote %d/%d bytes, error=%v", n, len(secondChunk), err)
	}
	closePCF()

	for i := 0; i < 2; i++ {
		select {
		case result := <-bodyResults:
			if result.err != nil {
				t.Fatalf("recipient body read failed: %v", result.err)
			}
			if string(result.body) != body {
				t.Fatalf("recipient body mismatch: got %d bytes, want %d", len(result.body), len(body))
			}
		case err := <-bodyErrors:
			t.Fatalf("recipient body read failed: %v", err)
		case <-time.After(2 * time.Second):
			t.Fatal("recipient body did not complete after origin release")
		}
	}
}
