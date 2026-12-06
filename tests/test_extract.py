from gulf_radar.collectors.base import RawItem
from gulf_radar.extract import apply_evidence_guards, extraction_to_project, parse_json_object


def _item(text, url="https://example.com/story"):
    return RawItem(
        id="raw-1",
        source_type="news",
        source_name="Example",
        title="Warehouse award",
        url=url,
        published="2024-02-27",
        text=text,
    )


def test_parse_json_accepts_fenced_payload():
    payload = """```json
    {"project_name": "Example", "stage": "awarded"}
    ```"""
    data = parse_json_object(payload)
    assert data["project_name"] == "Example"


def test_area_does_not_survive_as_steel_tonnage():
    text = "The pre-engineered building covers about 37,000 square meters at Jeddah Islamic Port. No weight is given."
    cleaned = apply_evidence_guards(
        text,
        {"steel_tonnage_tonnes": 5000, "investment_usd": 10_000_000, "notes": None},
    )
    assert cleaned["steel_tonnage_tonnes"] is None
    assert cleaned["investment_usd"] is None
    assert "discarded" in cleaned["notes"]


def test_explicit_steel_weight_is_kept():
    text = "The contract covers 6,000 metric tons of pre-engineered steel buildings."
    cleaned = apply_evidence_guards(text, {"steel_tonnage_tonnes": 6000, "investment_usd": None, "notes": None})
    assert cleaned["steel_tonnage_tonnes"] == 6000


def test_riyal_figure_does_not_become_usd_and_source_url_is_the_item():
    item = _item(
        "Investment of 196 million Omani riyals for utilities in Duqm. No steel tonnage is stated.",
        url="https://www.fm.gov.om/en/1640/",
    )
    project = extraction_to_project(
        item,
        {
            "project_name": "Marafiq Duqm utilities",
            "country": "Oman",
            "city": "Duqm",
            "industrial_zone": None,
            "owner_developer": "Marafiq",
            "epc_contractor": None,
            "package": None,
            "package_awardee": None,
            "stage": "operating",
            "steel_tonnage_tonnes": 800,
            "investment_value": "196 million Omani riyals",
            "investment_usd": 509_000_000,
            "sector": "Utilities",
            "summary": "Utilities project.",
            "progress_note": None,
            "notes": None,
        },
    )
    assert project.steel_tonnage_tonnes is None
    assert project.investment_usd is None
    assert project.investment_value == "196 million Omani riyals"
    assert project.source_url == "https://www.fm.gov.om/en/1640/"
    assert project.stage == "operating"


def test_stated_dollar_amount_is_kept():
    item = _item("EPC contracts for the $11 billion Amiral complex in Jubail were awarded.")
    project = extraction_to_project(
        item,
        {
            "project_name": "Amiral petrochemical complex",
            "country": "KSA",
            "city": "Jubail",
            "industrial_zone": None,
            "owner_developer": "Aramco and TotalEnergies",
            "epc_contractor": None,
            "package": "EPC",
            "package_awardee": None,
            "stage": "under construction",
            "steel_tonnage_tonnes": None,
            "investment_value": "$11 billion",
            "investment_usd": 11_000_000_000,
            "sector": "Petrochemicals",
            "summary": "Awarded.",
            "progress_note": None,
            "notes": None,
        },
    )
    assert project.country == "Saudi Arabia"
    assert project.investment_usd == 11_000_000_000
    assert project.steel_tonnage_tonnes is None
