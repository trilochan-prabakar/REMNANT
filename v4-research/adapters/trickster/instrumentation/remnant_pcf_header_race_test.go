package engines

import (
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"reflect"
	"runtime"
	"strings"
	"sync"
	"testing"
)

func TestREMNANTPCFResponseHeadersAreRecipientIsolated(t *testing.T) {
	leaderResponse := &http.Response{StatusCode: http.StatusOK, Header: make(http.Header, 8192), Body: io.NopCloser(strings.NewReader("stream-body")), Trailer: http.Header{"X-Stream-Trailer": []string{"preserved"}}}
	leaderResponse.Header.Set("Content-Range", "bytes 0-7/8")
	leaderResponse.Header.Set("X-Response-Snapshot", "before-pcf")
	for i := 0; i < 8192; i++ {
		leaderResponse.Header.Set(fmt.Sprintf("X-Seed-%05d", i), "v")
	}

	pcf := NewPCF(leaderResponse, -1, 1<<20)
	if pcf == nil {
		t.Fatal("expected a PCF session")
	}
	firstRecipient := pcf.GetResp()
	secondRecipient := pcf.GetResp()
	if firstRecipient == nil || secondRecipient == nil {
		t.Fatal("PCF returned a nil response")
	}
	if reflect.ValueOf(firstRecipient.Header).Pointer() == reflect.ValueOf(leaderResponse.Header).Pointer() ||
		reflect.ValueOf(secondRecipient.Header).Pointer() == reflect.ValueOf(leaderResponse.Header).Pointer() ||
		reflect.ValueOf(firstRecipient.Header).Pointer() == reflect.ValueOf(secondRecipient.Header).Pointer() {
		t.Fatal("PCF recipient Header maps are not independently cloned")
	}
	thirdRecipient := pcf.GetResp()
	if thirdRecipient == nil || thirdRecipient.Body != leaderResponse.Body || thirdRecipient.Trailer.Get("X-Stream-Trailer") != "preserved" {
		t.Fatal("response clone did not preserve the streamed body or trailer metadata")
	}
	// Trailer metadata remains shared so net/http can publish final trailer values
	// to all recipients after the shared streaming body completes.
	thirdRecipient.Trailer.Set("X-Recipient-Trailer", "shared-stream-trailer")
	if got := leaderResponse.Trailer.Get("X-Recipient-Trailer"); got != "shared-stream-trailer" {
		t.Fatalf("shared streaming trailer update was not visible to leader: %q", got)
	}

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
			// Mirrors proxy_request.go's normal non-range Header.Del mutation.
			leaderResponse.Header.Del("Content-Range")
			leaderResponse.Header.Set("Content-Range", fmt.Sprintf("bytes %d-%d/8192", i, i+7))
			leaderResponse.Header.Set("X-Leader-Sequence", fmt.Sprint(i))
			runtime.Gosched()
		}
	}()

	close(start)
	wg.Wait()

	if firstRecipient == leaderResponse || secondRecipient == leaderResponse {
		t.Fatal("PCF recipient still aliases leader response pointer")
	}
	if firstRecipient == secondRecipient {
		t.Fatal("PCF recipients share response pointer")
	}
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
}
