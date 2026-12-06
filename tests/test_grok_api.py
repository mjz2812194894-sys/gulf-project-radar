import json
from types import SimpleNamespace

from gulf_radar.grok import extract_payload
from gulf_radar.models import EXTRACTION_FIELDS, extraction_schema


class _Completions:
    def __init__(self):
        self.kwargs = None

    def create(self, **kwargs):
        self.kwargs = kwargs
        body = {field: None for field in EXTRACTION_FIELDS}
        body["project_name"] = "Example plant"
        message = SimpleNamespace(content=json.dumps(body))
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])


class _Client:
    def __init__(self):
        self.completions = _Completions()
        self.chat = SimpleNamespace(completions=self.completions)


def test_extraction_calls_openai_compatible_json_schema():
    client = _Client()
    raw = extract_payload(client, "Title", "A plant in Jubail.", "https://example.com/a")
    parsed = json.loads(raw)
    assert parsed["project_name"] == "Example plant"
    sent = client.completions.kwargs
    assert sent["response_format"]["type"] == "json_schema"
    schema = sent["response_format"]["json_schema"]["schema"]
    assert schema == extraction_schema()
    assert schema["properties"]["steel_tonnage_tonnes"]["type"] == ["number", "null"]
    assert sent["messages"][0]["role"] == "system"
    assert "Never infer tonnage" in sent["messages"][0]["content"]
