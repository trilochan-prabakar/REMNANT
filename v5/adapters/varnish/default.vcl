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
    # Preserve the built-in VCL cacheability and Authorization/Cookie safeguards.
}

sub vcl_backend_response {
    # Do not force TTL or override Cache-Control, Set-Cookie, or Vary.
    # The controlled origin supplies explicit cache policy per scenario.
}

sub vcl_deliver {
    # No response mutation: recipient-visible bytes remain the oracle's ground truth.
}
