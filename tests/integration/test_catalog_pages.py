"""An HTTP failure on a later page must leave the earlier records on the error."""

from tests._local_https import run_local


def _walk(tmp_path, host, module, pages, options=""):
    replies = [(200, {}, page) for page in pages]
    replies.extend([(503, {"Retry-After": "0"}, {})] * 6)
    code = f"""
from scitex_dataset._http import CatalogFetchError
from scitex_dataset.{module} import fetch_all_datasets
try:
    records = fetch_all_datasets({options})
except CatalogFetchError as exc:
    print(exc.source, [r["id"] for r in exc.partial])
else:
    print("returned", [r["id"] for r in records])
"""
    return run_local(tmp_path, host, replies, code)


def test_dandi_partial_on_page_three(tmp_path):
    # Arrange
    pages = [{"results": [{"id": n}], "next": "more"} for n in (1, 2)]
    # Act
    result = _walk(tmp_path, "api.dandiarchive.org", "neuroscience.dandi", pages)
    # Assert
    assert result == ("dandi [1, 2]", 8)


def test_clinicaltrials_partial_on_page_three(tmp_path):
    # Arrange
    pages = [{"studies": [{"id": n}], "nextPageToken": str(n)} for n in (1, 2)]
    # Act
    result = _walk(tmp_path, "clinicaltrials.gov", "medical.clinicaltrials", pages)
    # Assert
    assert result == ("clinicaltrials [1, 2]", 8)


def test_chembl_partial_on_page_three(tmp_path):
    # Arrange
    pages = [{"assays": [{"id": n}], "page_meta": {"next": "more"}} for n in (1, 2)]
    # Act
    result = _walk(tmp_path, "www.ebi.ac.uk", "pharmacology.chembl", pages)
    # Assert
    assert result == ("chembl [1, 2]", 8)


def test_geo_partial_on_summary_failure(tmp_path):
    # Arrange
    pages = [
        {"esearchresult": {"count": "200", "idlist": ["1"]}},
        {"result": {"uids": ["1"], "1": {"id": 1}}},
        {"esearchresult": {"count": "200", "idlist": ["2"]}},
    ]
    # Act
    result = _walk(tmp_path, "eutils.ncbi.nlm.nih.gov", "biology.geo", pages)
    # Assert
    assert result == ("geo [1]", 9)


def test_gin_partial_on_page_three(tmp_path):
    # Arrange
    pages = [{"data": [{"id": n}]} for n in (1, 2)]
    # Act
    result = _walk(tmp_path, "gin.g-node.org", "neuroscience.gin", pages, "batch_size=1")
    # Assert
    assert result == ("gin [1, 2]", 8)
