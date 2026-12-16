"""Official CMS download, verifying that every archive contains the selected sample."""
from pathlib import Path
from urllib.request import Request, urlopen
from tempfile import NamedTemporaryFile
import re
import shutil
import zipfile

CMS_PAGE = "https://www.cms.gov/data-research/statistics-trends-and-reports/medicare-claims-synthetic-public-use-files/cms-2008-2010-data-entrepreneurs-synthetic-public-use-file-de-synpuf"
CMS_DOWNLOADS = "https://www.cms.gov/research-statistics-data-and-systems/downloadable-public-use-files/synpufs/downloads"

def inputs(sample):
    if not 1 <= sample <= 20:
        raise ValueError("CMS sample must be in 1..20")
    for year in (2008, 2009, 2010):
        stem = f"de1_0_{year}_beneficiary_summary_file_sample_{sample}"
        yield "beneficiary", year, f"bene-{year}.zip", stem
    for kind in ("inpatient", "outpatient"):
        stem = f"de1_0_2008_to_2010_{kind}_claims_sample_{sample}"
        yield kind, None, f"{kind}.zip", stem

def member(archive, stem):
    files = [name for name in archive.namelist() if name.lower().endswith(".csv")]
    normalized = lambda value: re.sub(r"[^a-z0-9]", "", value.lower())
    if len(files) != 1 or normalized(Path(files[0]).stem) not in {normalized(stem), normalized(stem+"copy")}:
        raise ValueError(f"Archive is not the expected CMS sample member {stem}")
    return files[0]

def download(directory, sample=2):
    directory.mkdir(parents=True, exist_ok=True)
    for _, _, name, stem in inputs(sample):
        target = directory/name
        if target.exists():
            with zipfile.ZipFile(target) as archive:
                member(archive, stem)
            continue
        request = Request(f"{CMS_DOWNLOADS}/{stem}.zip", headers={"User-Agent":"insurance-bi/1.0"})
        temporary = None
        try:
            with NamedTemporaryFile(dir=directory, prefix=".partial-", delete=False) as tmp:
                temporary = Path(tmp.name)
                with urlopen(request, timeout=90) as response:
                    shutil.copyfileobj(response, tmp)
            with zipfile.ZipFile(temporary) as archive:
                member(archive, stem)
            temporary.replace(target)
        finally:
            if temporary:
                temporary.unlink(missing_ok=True)
        print(f"{target}: {target.stat().st_size:,} bytes", flush=True)
