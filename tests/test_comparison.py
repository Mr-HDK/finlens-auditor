from app.services.comparison import apply_source_truth_comparison


def test_source_truth_comparison_flags_missing_evidence_date():
    results = [
        {
            "document": {"id": "e1", "file_name": "invoice.txt", "role": "evidence"},
            "analysis": {
                "amounts": [{"raw": "23.00 AOA", "currency": "AOA", "value": 23.0}],
                "dates": [],
                "findings": [],
            },
        },
        {
            "document": {"id": "s1", "file_name": "contract.txt", "role": "source_truth"},
            "analysis": {
                "amounts": [{"raw": "100.00 AOA", "currency": "AOA", "value": 100.0}],
                "dates": ["01/01/2024", "31/12/2024"],
                "findings": [],
            },
        },
    ]

    summary = apply_source_truth_comparison(results)

    assert summary["enabled"] is True
    assert results[0]["analysis"]["comparison"]["enabled"] is True
    assert any(
        finding["category"] == "comparison" and finding["title"] == "Date non comparable"
        for finding in results[0]["analysis"]["findings"]
    )
