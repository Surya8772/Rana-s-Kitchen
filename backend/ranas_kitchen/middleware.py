class SecurityHeadersMiddleware:
    """Attach strict CSP, Referrer-Policy, and Permissions-Policy headers."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if "Content-Security-Policy" not in response:
            # Allow Razorpay Checkout and inline styles/scripts needed by Django templates.
            response["Content-Security-Policy"] = (
                "default-src 'self'; "
                "script-src 'self' 'unsafe-inline' https://checkout.razorpay.com; "
                "style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data: blob:; "
                "connect-src 'self' https://api.razorpay.com; "
                "frame-src https://api.razorpay.com https://checkout.razorpay.com; "
                "object-src 'none'; "
                "base-uri 'self'; "
                "frame-ancestors 'none'"
            )
        response.setdefault("Referrer-Policy", "same-origin")
        response.setdefault(
            "Permissions-Policy", "camera=(), microphone=(), geolocation=()"
        )
        response.setdefault("X-Content-Type-Options", "nosniff")
        return response
