"""
Minimal HTTP API client wrapper.
Contains intentional issues for demo/testing purposes.
"""
import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


class APIClient:
    """Simple HTTP client that wraps urllib."""

    def __init__(self, base_url: str, timeout: int = 30):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.headers = {"Content-Type": "application/json"}

    def get(self, endpoint: str, params: dict = None) -> dict:
        """Make a GET request.

        BUG: no try/except — URLError and HTTPError propagate unhandled.
        """
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        if params:
            url += "?" + urlencode(params)

        req = Request(url, headers=self.headers)
        response = urlopen(req, timeout=self.timeout)   # BUG: unguarded
        return json.loads(response.read().decode())

    def post(self, endpoint: str, data: dict) -> dict:
        """Make a POST request.

        BUG: data could be None → json.dumps(None) succeeds but the server
        receives a null body; also, URLError (connection errors) not caught.
        """
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        body = json.dumps(data).encode("utf-8")        # BUG: no None check
        req = Request(url, data=body, headers=self.headers, method="POST")
        try:
            response = urlopen(req, timeout=self.timeout)
            return json.loads(response.read().decode())
        except HTTPError as exc:
            return {"error": str(exc), "code": exc.code}
        # BUG: URLError (network failures) silently propagates

    def set_auth_token(self, token: str) -> None:
        """Attach a Bearer token to all subsequent requests.

        BUG: token is not validated — None or empty string accepted silently.
        """
        self.headers["Authorization"] = f"Bearer {token}"  # BUG: no validation

    def build_url(self, endpoint: str, **kwargs) -> str:
        """Build a URL by substituting {key} placeholders.

        BUG: values are not URL-encoded, so path-traversal sequences like
        '../admin' are inserted verbatim.
        """
        url = f"{self.base_url}/{endpoint}"
        for key, value in kwargs.items():
            url = url.replace(f"{{{key}}}", str(value))   # BUG: no encoding
        return url
