import json

import pytest

from gulf_radar.models import (
    Project,
    coerce_tonnage,
    coerce_usd,
    extraction_schema,
    normalize_country,
    normalize_stage,
    steel_label,
    validate_project,
)


def test_schema_is_strict_and_covers_tonnage():
    schema = extraction_schema()
    assert schema["additionalProperties"] is False
    assert "steel_tonnage_tonnes" in schema["required"]
    assert schema["properties"]["steel_tonnage_tonnes"]["type"] == ["number", "null"]
    assert "under construction" in schema["properties"]["stage"]["enum"]
    json.dumps(schema)


def test_undisclosed_and_blank_tonnage_are_null():
    assert coerce_tonnage(None) is None
    assert coerce_tonnage("Undisclosed") is None
    assert coerce_tonnage("n/a") is None
    assert coerce_tonnage("") is None
    assert coerce_tonnage("about 5,000 tonnes") is None
    assert coerce_tonnage("6000") == 6000
    assert coerce_tonnage(-3) is None


def test_usd_coercion_does_not_parse_prose():
    assert coerce_usd("$11 billion") is None
    assert coerce_usd(11_000_000_000) == 11_000_000_000
    assert coerce_usd("191255000") == 191255000


def test_country_and_stage_aliases():
    assert normalize_country("KSA") == "Saudi Arabia"
    assert normalize_country("Sultanate of Oman") == "Oman"
    assert normalize_stage("under_construction") == "under construction"
    assert normalize_stage("operational") == "operating"


def test_steel_label():
    assert steel_label(None) == "Undisclosed"
    assert steel_label(6000) == "6,000 t"


def test_validate_rejects_bad_stage_and_missing_url():
    project = Project(
        id="x",
        project_name="Example",
        country="Saudi Arabia",
        city=None,
        industrial_zone=None,
        owner_developer=None,
        epc_contractor=None,
        package=None,
        package_awardee=None,
        stage="rumoured",
        steel_tonnage_tonnes=None,
        investment_value=None,
        investment_usd=None,
        sector=None,
        summary=None,
        source_url="not-a-url",
        source_date="2024-01-01",
    )
    errors = validate_project(project)
    assert any("stage" in error for error in errors)
    assert any("source_url" in error for error in errors)


def test_negative_tonnage_fails_validation():
    project = Project(
        id="x",
        project_name="Example",
        country=None,
        city=None,
        industrial_zone=None,
        owner_developer=None,
        epc_contractor=None,
        package="EPC",
        package_awardee=None,
        stage="awarded",
        steel_tonnage_tonnes=-1,
        investment_value=None,
        investment_usd=None,
        sector=None,
        summary=None,
        source_url="https://example.com/item",
        source_date=None,
    )
    with pytest.raises(ValueError):
        from gulf_radar.models import validation_error

        validation_error(project)
