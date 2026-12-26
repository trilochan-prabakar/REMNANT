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
}

sub vcl_backend_response {
    # Make the intended progressive behavior explicit for this diagnostic arm.
    set beresp.do_stream = true;

    if (bereq.http.X-Remnant-Auth-Present == "1" &&
        beresp.http.Cache-Control !~ "(public|s-maxage|must-revalidate)") {
        return (pass);
    }
}

sub vcl_deliver {
    # Expose Varnish's own delivery-time streaming decision for this response.
    if (resp.is_streaming) {
        set resp.http.X-Remnant-Diag-Streaming = "true";
    } else {
        set resp.http.X-Remnant-Diag-Streaming = "false";
    }
    unset resp.http.X-Remnant-Auth-Present;
}
