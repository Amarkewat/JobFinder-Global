"""Official references and issuer identities. Nothing in this module grants usage rights."""
from urllib.parse import urlsplit

from .registry import candidates

# Thirty-two district councils already in the reviewed source directory.
COUNCILS = {name.split(" · ")[1].replace("Chhatrapatisambhajinagar", "Chhatrapati Sambhajinagar")
            .replace("Nagar", "Ahilyanagar"):url for name,url,_,_ in candidates()
            if name.startswith("Zilla Parishad · ")}
DISTRICTS = {**COUNCILS,
    "Mumbai City":"https://mumbaicity.gov.in/en/notice_category/recruitment/",
    "Mumbai Suburban":"https://mumbaisuburban.gov.in/",
    "Nanded":"https://nanded.gov.in/en/notice_category/recruitment/",
    "Sindhudurg":"https://sindhudurg.gov.in/"}

# Only pre-identified first-party sources can be considered for an operator's
# explicit written local PDF grant. No remote fetch, cross-host links or publication.
OFFICES = {
    "mpsc.gov.in": ("Maharashtra Public Service Commission", "mpsc"),
    "www.mahapolice.gov.in": ("Maharashtra Police", "police"),
    "bombayhighcourt.nic.in": ("Bombay High Court", "judiciary"),
    "portal.mcgm.gov.in": ("Brihanmumbai Municipal Corporation", "municipal"),
    "www.pcmcindia.gov.in": ("Pimpri Chinchwad Municipal Corporation", "municipal"),
    "web.kolhapurcorporation.gov.in": ("Kolhapur Municipal Corporation", "municipal"),
    "www.mahadiscom.in": ("Maharashtra State Electricity Distribution Company Limited", "psu"),
    "www.maharashtra.gov.in": ("Government of Maharashtra", "state"),
    "www.mmrda.maharashtra.gov.in": ("Mumbai Metropolitan Region Development Authority", "state"),
    "dfsl.maharashtra.gov.in": ("Directorate of Forensic Science Laboratories Maharashtra", "state"),
    "aiimsnagpur.edu.in": ("AIIMS Nagpur", "healthcare"),
}
WRITTEN = {}
for _,url,kind,_ in candidates():
    host = urlsplit(url).hostname
    if kind != "official":
        continue
    if url in COUNCILS.values():
        district = next(k for k,v in COUNCILS.items() if v == url)
        WRITTEN[url] = ("Zilla Parishad " + district, "state", district, "zilla_parishad")
    elif host in OFFICES:
        issuer, tag = OFFICES[host]
        WRITTEN[url] = (issuer, "central" if host=="aiimsnagpur.edu.in" else "state", None, tag)

PORTALS = {
    "MPSC":"https://mpsc.gov.in/",
    "Police Bharti":"https://www.mahapolice.gov.in/police-recru.php/",
    "Zilla Parishad":"https://rdd.maharashtra.gov.in/en/zilla-parishad-office/",
    "Bombay High Court":"https://bombayhighcourt.nic.in/recruitment.php",
    "School Education":"https://education.maharashtra.gov.in/",
    "Public Health":"https://phd.maharashtra.gov.in/en/document-category/advertisement/",
    "Government departments":"https://www.maharashtra.gov.in/",
    "Talathi / land records":"https://bhumiabhilekh.maharashtra.gov.in/",
    "Municipal recruitment":"https://www.pcmcindia.gov.in/jobspcmc",
    "MSEDCL":"https://www.mahadiscom.in/en/recruitment-career-options/",
}
