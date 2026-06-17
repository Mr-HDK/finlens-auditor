from app.services.document_analysis import heuristic_analysis


def test_heuristic_analysis_extracts_amounts_dates_and_type():
    text = "Factura DOC 189 Date 12/07/2024 Amount 23.990,00 AOA recibo"
    result = heuristic_analysis(text)

    assert result["document_type"] == "invoice"
    assert result["dates"] == ["12/07/2024"]
    assert any(item["currency"] == "AOA" and item["value"] == 23990.0 for item in result["amounts"])
    assert result["currency_guess"] == "AOA"
