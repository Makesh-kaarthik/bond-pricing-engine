from dataclasses import dataclass


@dataclass(frozen=True)
class SourceDefinition:
    identifier: str
    name: str
    url: str
    access_mechanism: str
    licensing_status: str


NSE_CORPORATE_BONDS = SourceDefinition(
    identifier="nse-corporate-bonds",
    name="NSE Corporate Bond Clearing and Settlement archive CSV",
    url="https://www.nseindia.in/all-reports-debt#cr_debt_cb_archives",
    access_mechanism="User-supplied public CSV export or downloaded report; no automated retrieval.",
    licensing_status="Publicly accessible; redistribution and reuse terms must be checked for each downloaded report.",
)


SOURCE_REGISTRY = {NSE_CORPORATE_BONDS.identifier: NSE_CORPORATE_BONDS}
