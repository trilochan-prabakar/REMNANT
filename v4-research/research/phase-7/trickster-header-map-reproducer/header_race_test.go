package remnant

import (
	"fmt"
	"net/http"
	"runtime"
	"sync"
	"testing"
)

type pcfResponse struct{ response *http.Response }

func (p *pcfResponse) GetResp() *http.Response { return p.response }

// prepareResponseWriter mirrors the iteration in Trickster's headers.Merge
// and is called with the original shared response header map, as in
// PrepareResponseWriter.
func prepareResponseWriter(dst, src http.Header, ready chan<- struct{}, goSignal <-chan struct{}) {
	close(ready)
	<-goSignal
	for key, values := range src {
		if len(values) == 0 {
			continue
		}
		dst[key] = append([]string(nil), values...)
		runtime.Gosched()
	}
}

// prepareResponseNoRange mirrors the ordinary non-range mutation in
// proxy_request.go: prepareResponse() calls resp.Header.Del("Content-Range").
func prepareResponseNoRange(resp *http.Response) {
	resp.Header.Del("Content-Range")
}

func TestSharedPCFResponseHeaderMergeRacesWithNoRangePrepareResponse(t *testing.T) {
	shared := make(http.Header, 1<<16)
	shared.Set("Content-Range", "bytes 0-7/8")
	for i := 0; i < (1<<16)-1; i++ {
		shared[fmt.Sprintf("X-Seed-%05d", i)] = []string{"v"}
	}
	pcf := &pcfResponse{response: &http.Response{StatusCode: http.StatusOK, Header: shared}}

	followerResp := pcf.GetResp()
	leaderResp := pcf.GetResp()
	if followerResp != leaderResp || followerResp.Header.Get("Content-Range") == "" {
		t.Fatal("test setup did not preserve the shared PCF response/header alias")
	}

	// These are separate request-local locks, matching newProxyRequest's
	// per-request mapLock allocation in the pinned source.
	var followerMapLock sync.Mutex
	var leaderMapLock sync.Mutex
	ready := make(chan struct{})
	goSignal := make(chan struct{})
	followerDone := make(chan struct{})
	leaderDone := make(chan struct{})

	go func() {
		defer close(followerDone)
		followerMapLock.Lock()
		prepareResponseWriter(make(http.Header), followerResp.Header, ready, goSignal)
		followerMapLock.Unlock()
	}()
	<-ready
	go func() {
		defer close(leaderDone)
		leaderMapLock.Lock()
		close(goSignal)
		prepareResponseNoRange(leaderResp)
		leaderMapLock.Unlock()
	}()

	<-leaderDone
	<-followerDone
}
