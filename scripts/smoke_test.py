"""Run with Python after starting the localhost app."""

import json
import sys
from urllib.request import Request, urlopen

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8020").rstrip("/")


def api(path, data=None):
    body = None if data is None else json.dumps(data).encode()
    request = Request(BASE + path, body, {"Content-Type": "application/json"})
    with urlopen(request, timeout=42) as response:
        return json.load(response)


def main():
    index = api("/api/health")
    assert index["app"] == "scheme-compass-maharashtra"
    assert index["chunks"] == index["vectors"] and index["vectors"] > 0
    for language in ("en", "hi", "mr"):
        records = api("/api/schemes?language=" + language)
        assert len(records) == index["schemes"]
        profile = {"district": "Nashik", "age": 68, "interests": ["farming", "pension"]}
        matches = api("/api/recommendations?language=" + language, profile)
        assert {"pmkisan", "vayoshree"} <= {item["scheme"]["id"] for item in matches}
    for answer, status in [(True, "potential"), (False, "not_met"), (None, "unknown")]:
        result = api("/api/eligibility/ujjwala", {"answers": [True, answer, True]})
        assert result["state"] == status
    examples = [("en", "How much does PM-KISAN pay per year?"),
                ("hi", "पीएम-किसान में सालाना कितनी राशि मिलती है?"),
                ("mr", "पीएम-किसानमध्ये वर्षाला किती रक्कम मिळते?")]
    for language, question in examples:
        reply = api("/api/ask", {"language": language, "question": question})
        assert reply["status"] in {"answered", "evidence_only"}
        assert reply["sources"][0]["scheme_id"] == "pmkisan"
        assert reply["sources"][0]["language"] == language
    deadline = api("/api/ask", {"language": "en", "question": "What is the current Ujjwala deadline?"})
    assert deadline["status"] == "deadline_unknown" and deadline["portal"]
    print(f"Passed for {index['schemes']} schemes and {index['vectors']} vectors.")


if __name__ == "__main__":
    main()
