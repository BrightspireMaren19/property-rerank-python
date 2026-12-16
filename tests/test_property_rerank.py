import json

from src.property_rerank import InfraiReranker, SearchRequest


class FakeHeaders:
    def get(self, name):
        return None


class FakeResponse:
    status = 200
    headers = FakeHeaders()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return json.dumps({
            "ok": True,
            "data": {"results": ["kitchen leak", "lease renewal", "smoke alarm"]},
            "error": None,
            "metadata": {},
        }).encode("utf-8")


def test_maintenance_query_puts_matching_request_first():
    captured = {}

    def opener(request):
        captured["method"] = request.get_method()
        captured["body"] = json.loads(request.data.decode("utf-8"))
        return FakeResponse()

    result = InfraiReranker("test-key", opener=opener).rerank(
        SearchRequest("tenant-104", "water leak in the kitchen", ["lease", "leak", "alarm"])
    )

    assert result[0] == "kitchen leak"
    assert captured["method"] == "POST"
    assert captured["body"]["query"] == "water leak in the kitchen"
    assert captured["body"]["vendor"] == "cohere"
