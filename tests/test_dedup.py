from gulf_radar.dedup import deduplicate, same_project
from gulf_radar.models import Project, SourceRef


def project(name, **kwargs):
    data = dict(
        id=kwargs.pop("id", name.lower().replace(" ", "-")),
        project_name=name,
        country=kwargs.pop("country", "Saudi Arabia"),
        city=None,
        industrial_zone=None,
        owner_developer=None,
        epc_contractor=None,
        package=None,
        package_awardee=None,
        stage="awarded",
        steel_tonnage_tonnes=None,
        investment_value=None,
        investment_usd=None,
        sector=None,
        summary=None,
        source_url="https://example.com/" + name.replace(" ", "-"),
        source_date="2024-01-01",
        sources=[],
    )
    data.update(kwargs)
    return Project(**data)


def test_amiral_variants_merge_and_phases_do_not():
    amiral = project("Amiral complex", source_date="2023-06-24", stage="awarded", source_url="https://example.com/a")
    amiral_long = project(
        "Amiral petrochemical complex",
        source_date="2023-06-24",
        stage="under construction",
        source_url="https://example.com/b",
        investment_value="$11 billion",
    )
    assert same_project(amiral, amiral_long)
    assert not same_project(
        project("Jafurah phase two development"),
        project("Jafurah phase three development"),
    )
    assert same_project(
        project("Jafurah phase two development"),
        project("Jafurah phase 2 expansion"),
    )


def test_distinct_gulf_projects_stay_separate():
    assert not same_project(project("Duqm Refinery", country="Oman"), project("Marafiq Duqm utilities", country="Oman"))
    assert not same_project(project("Jafurah phase two development"), project("Master Gas System phase three"))
    assert not same_project(
        project("NEOM Green Hydrogen plant"),
        project("HYPORT Duqm", country="Oman"),
    )
    assert not same_project(
        project("Aramco Jafurah phase two", id="a"),
        project("Aramco Master Gas System phase three", id="b"),
    )


def test_merge_keeps_newer_stage_and_fills_nulls():
    early = project(
        "Amiral complex",
        stage="awarded",
        source_date="2022-12-15",
        source_url="https://example.com/early",
        sources=[SourceRef(url="https://example.com/early", title="FID")],
        steel_tonnage_tonnes=None,
        package_awardee=None,
    )
    later = project(
        "Amiral petrochemical complex",
        stage="under construction",
        source_date="2023-06-24",
        source_url="https://example.com/later",
        sources=[SourceRef(url="https://example.com/later", title="EPC")],
        package_awardee="Hyundai Engineering & Construction",
        investment_value="$11 billion",
    )
    merged = deduplicate([early, later])
    assert len(merged) == 1
    record = merged[0]
    assert record.stage == "under construction"
    assert record.package_awardee == "Hyundai Engineering & Construction"
    assert record.investment_value == "$11 billion"
    assert record.project_name == "Amiral petrochemical complex"
    assert {source.url for source in record.sources} == {
        "https://example.com/early",
        "https://example.com/later",
    }
    assert record.id == early.id


def test_tonnage_conflict_is_kept_not_averaged():
    first = project("Bahri Bonded Zone", steel_tonnage_tonnes=1000, source_date="2024-02-01", source_url="https://example.com/1")
    second = project("Bahri Bonded Zone warehouse", steel_tonnage_tonnes=1400, source_date="2024-05-01", source_url="https://example.com/2")
    merged = deduplicate([first, second])
    assert len(merged) == 1
    assert merged[0].tonnage_conflict is True
    assert merged[0].steel_tonnage_tonnes == 1400
    assert "conflict" in (merged[0].notes or "").lower()


def test_same_short_name_merges():
    assert same_project(
        project("NEOM Green Hydrogen plant"),
        project("NEOM Green Hydrogen plant", source_url="https://example.com/other"),
    )


def test_country_mismatch_blocks_merge():
    assert not same_project(
        project("Marsa LNG", country="Oman"),
        project("Marsa LNG", country="Saudi Arabia"),
    )
