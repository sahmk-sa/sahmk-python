"""Sector names and the other fields, in the shape the live API sends them."""

from sahmk.models import Company, CompareResponse, Event, SectorsResponse


def test_company_reads_the_sector_name():
    company = Company.from_dict(
        {
            "symbol": "2222",
            "sector_name": "Energy",
            "sector_name_ar": "الطاقة",
            "market_id": "TASI",
            "security_type": "Common Stock",
            "isin": "SA14TG012N13",
        }
    )
    assert company.sector == company.sector_name == "Energy"
    assert company.sector_name_ar == "الطاقة"
    assert company.market_id == "TASI"
    assert company.security_type == "Common Stock"
    assert company.isin == "SA14TG012N13"
    assert company.industry is None


def test_sectors_read_both_names():
    sectors = SectorsResponse.from_dict(
        {
            "sectors": [
                {"sector_name": "Banks", "sector_name_ar": "البنوك", "num_stocks": 10},
                {"sector_name": "Other"},
            ]
        }
    ).sectors
    assert (sectors[0].name, sectors[0].name_en) == ("البنوك", "Banks")
    assert (sectors[0].sector_name, sectors[0].sector_name_ar) == ("Banks", "البنوك")
    assert (sectors[1].name, sectors[1].name_en) == ("Other", "Other")


def test_compare_rows_read_the_sector_name():
    row = CompareResponse.from_dict(
        {"results": [{"symbol": "1120", "sector_name": "Banks", "sector_name_ar": "البنوك", "market_id": "TASI"}]}
    ).rows[0]
    assert row.sector == row.sector_name == "Banks"
    assert row.sector_name_ar == "البنوك"
    assert row.market_id == "TASI"


def test_event_reads_the_event_date():
    assert Event.from_dict({"symbol": "2222", "event_date": "2026-12-31"}).event_date == "2026-12-31"
