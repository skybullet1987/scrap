from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class MunicipalPortal:
    """Verified live Canadian *.bidsandtenders.ca portal metadata."""

    subdomain: str
    organization: str
    province: str
    agency_type: str


# 55 live-verified Canadian municipal, regional, and school-board *.bidsandtenders.ca portals
VERIFIED_PORTALS: tuple[MunicipalPortal, ...] = (
    # Ontario Municipalities
    MunicipalPortal('oakville', 'Town of Oakville', 'ON', 'Municipality'),
    MunicipalPortal('hamilton', 'City of Hamilton', 'ON', 'Municipality'),
    MunicipalPortal('mississauga', 'City of Mississauga', 'ON', 'Municipality'),
    MunicipalPortal('brampton', 'City of Brampton', 'ON', 'Municipality'),
    MunicipalPortal('london', 'City of London', 'ON', 'Municipality'),
    MunicipalPortal('vaughan', 'City of Vaughan', 'ON', 'Municipality'),
    MunicipalPortal('markham', 'City of Markham', 'ON', 'Municipality'),
    MunicipalPortal('burlington', 'City of Burlington', 'ON', 'Municipality'),
    MunicipalPortal('kitchener', 'City of Kitchener', 'ON', 'Municipality'),
    MunicipalPortal('waterloo', 'City of Waterloo', 'ON', 'Municipality'),
    MunicipalPortal('guelph', 'City of Guelph', 'ON', 'Municipality'),
    MunicipalPortal('barrie', 'City of Barrie', 'ON', 'Municipality'),
    MunicipalPortal('oshawa', 'City of Oshawa', 'ON', 'Municipality'),
    MunicipalPortal('richmondhill', 'City of Richmond Hill', 'ON', 'Municipality'),
    MunicipalPortal('whitby', 'Town of Whitby', 'ON', 'Municipality'),
    MunicipalPortal('ajax', 'Town of Ajax', 'ON', 'Municipality'),
    MunicipalPortal('pickering', 'City of Pickering', 'ON', 'Municipality'),
    MunicipalPortal('newmarket', 'Town of Newmarket', 'ON', 'Municipality'),
    MunicipalPortal('aurora', 'Town of Aurora', 'ON', 'Municipality'),
    MunicipalPortal('milton', 'Town of Milton', 'ON', 'Municipality'),
    MunicipalPortal('brantford', 'City of Brantford', 'ON', 'Municipality'),
    MunicipalPortal('stcatharines', 'City of St. Catharines', 'ON', 'Municipality'),
    MunicipalPortal('thunderbay', 'City of Thunder Bay', 'ON', 'Municipality'),
    MunicipalPortal('greatersudbury', 'City of Greater Sudbury', 'ON', 'Municipality'),
    MunicipalPortal('haltonhills', 'Town of Halton Hills', 'ON', 'Municipality'),
    MunicipalPortal('caledon', 'Town of Caledon', 'ON', 'Municipality'),
    MunicipalPortal('clarington', 'Municipality of Clarington', 'ON', 'Municipality'),
    MunicipalPortal('belleville', 'City of Belleville', 'ON', 'Municipality'),
    MunicipalPortal('cornwall', 'City of Cornwall', 'ON', 'Municipality'),
    MunicipalPortal('sarnia', 'City of Sarnia', 'ON', 'Municipality'),
    MunicipalPortal('chatham-kent', 'Municipality of Chatham-Kent', 'ON', 'Municipality'),
    MunicipalPortal('welland', 'City of Welland', 'ON', 'Municipality'),
    MunicipalPortal('niagarafalls', 'City of Niagara Falls', 'ON', 'Municipality'),
    # Ontario Regional & County Governments
    MunicipalPortal('york', 'Regional Municipality of York', 'ON', 'Regional Government'),
    MunicipalPortal('peelregion', 'Regional Municipality of Peel', 'ON', 'Regional Government'),
    MunicipalPortal('durham', 'Regional Municipality of Durham', 'ON', 'Regional Government'),
    MunicipalPortal('niagararegion', 'Regional Municipality of Niagara', 'ON', 'Regional Government'),
    MunicipalPortal('regionofwaterloo', 'Regional Municipality of Waterloo', 'ON', 'Regional Government'),
    MunicipalPortal('oxfordcounty', 'County of Oxford', 'ON', 'Regional Government'),
    MunicipalPortal('middlesex', 'County of Middlesex', 'ON', 'Regional Government'),
    # Ontario School Boards
    MunicipalPortal('yrdsb', 'York Region District School Board', 'ON', 'School Board'),
    MunicipalPortal('hdsb', 'Halton District School Board', 'ON', 'School Board'),
    MunicipalPortal('wrdsb', 'Waterloo Region District School Board', 'ON', 'School Board'),
    MunicipalPortal('tvdsb', 'Thames Valley District School Board', 'ON', 'School Board'),
    MunicipalPortal('ddsb', 'Durham District School Board', 'ON', 'School Board'),
    MunicipalPortal('ocdsb', 'Ottawa-Carleton District School Board', 'ON', 'School Board'),
    MunicipalPortal('ugdsb', 'Upper Grand District School Board', 'ON', 'School Board'),
    # Atlantic, Prairies & Western Canada
    MunicipalPortal('halifax', 'Halifax Regional Municipality', 'NS', 'Municipality'),
    MunicipalPortal('moncton', 'City of Moncton', 'NB', 'Municipality'),
    MunicipalPortal('saskatoon', 'City of Saskatoon', 'SK', 'Municipality'),
    MunicipalPortal('lethbridge', 'City of Lethbridge', 'AB', 'Municipality'),
    MunicipalPortal('reddeer', 'City of Red Deer', 'AB', 'Municipality'),
    MunicipalPortal('surrey', 'City of Surrey', 'BC', 'Municipality'),
    MunicipalPortal('burnaby', 'City of Burnaby', 'BC', 'Municipality'),
    MunicipalPortal('abbotsford', 'City of Abbotsford', 'BC', 'Municipality'),
)

PORTALS_BY_SUBDOMAIN: dict[str, MunicipalPortal] = {p.subdomain: p for p in VERIFIED_PORTALS}
