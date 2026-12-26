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

    # The runner uses synthetic Authorization profiles. Preserve a boolean
    # marker, then remove the credential before forwarding or logging.
    # This deliberately overrides the built-in unconditional Authorization
    # bypass only so the backend response can be checked against RFC 9111 §3.5.
    if (req.http.Authorization) {
        set req.http.X-Remnant-Auth-Present = "1";
        unset req.http.Authorization;
    }
}

sub vcl_backend_response {
    # RFC 9111 §3.5: a shared cache may store an Authorization response only
    # when the response explicitly permits it (public, s-maxage, or
    # must-revalidate). Without such permission, bypass storage.
    if (bereq.http.X-Remnant-Auth-Present == "1" &&
        beresp.http.Cache-Control !~ "(public|s-maxage|must-revalidate)") {
        return (pass);
    }

    # Do not force TTL or override Cache-Control, Set-Cookie, or Vary.
    # Built-in VCL retains the normal private/no-store and Vary handling.
}

sub vcl_deliver {
    # No response mutation: recipient-visible bytes remain the oracle's ground truth.
    unset resp.http.X-Remnant-Auth-Present;
}
