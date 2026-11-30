import time
import uuid
import logging

logger = logging.getLogger("safecache.gateway")


class GatewayLoggingMiddleware:
    """
    High-performance Pure ASGI Gateway Middleware:
    1. Attaches a unique Request-ID (X-Request-ID) to each request and response headers.
    2. Measures total request latency (X-Process-Time-Ms).
    3. Emits structured access logs for audit and monitoring.
    4. Free of BaseHTTPMiddleware buffering deadlocks.
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        # Extract or generate Request-ID
        headers = dict(scope.get("headers", []))
        request_id = headers.get(b"x-request-id", b"").decode("latin1")
        if not request_id:
            request_id = str(uuid.uuid4())

        # Store in scope state
        scope.setdefault("state", {})
        scope["state"]["request_id"] = request_id

        path = scope.get("path", "")
        method = scope.get("method", "")
        start_time = time.perf_counter()

        logger.info(f"Incoming request {request_id}: {method} {path}")

        async def send_wrapper(message):
            if message["type"] == "http.response.start":
                duration_ms = (time.perf_counter() - start_time) * 1000
                status_code = message.get("status", 200)

                # Inject response headers
                res_headers = list(message.get("headers", []))
                res_headers.append((b"x-request-id", request_id.encode("latin1")))
                res_headers.append((b"x-process-time-ms", f"{duration_ms:.2f}".encode("latin1")))
                message["headers"] = res_headers

                logger.info(f"Completed request {request_id}: {status_code} in {duration_ms:.2f}ms")

            await send(message)

        await self.app(scope, receive, send_wrapper)
