vcl 4.1;

backend default {
    .host = "origin";
    .port = "8088";
    .connect_timeout = 2s;
    .first_byte_timeout = 30s;
    .between_bytes_timeout = 30s;
}

sub vcl_recv {
    if (req.url == "/healthz") {
        return (pass);
    }
    if (req.http.Authorization) {
        set req.http.X-Remnant-Auth-Present = "1";
        unset req.http.Authorization;
    }
    # Diagnostic arm: bypass object lookup/storage while preserving Varnish
    # backend fetch and client response delivery for the progressive gate.
    return (pass);
}

sub vcl_backend_response {
    set beresp.do_stream = true;
}

sub vcl_deliver {
    if (resp.is_streaming) {
        set resp.http.X-Remnant-Diag-Streaming = "true";
    } else {
        set resp.http.X-Remnant-Diag-Streaming = "false";
    }
    unset resp.http.X-Remnant-Auth-Present;
}
