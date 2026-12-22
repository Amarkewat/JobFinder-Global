"""Discovery is inert. Only reviewed, exact source profiles can enter the private collector."""
from urllib.parse import urlsplit

from sqlalchemy import select

from ..database import now
from ..discovery.india_geo import INDIAN_STATES_AND_UTS
from ..models import Permission, Source
from ..safety import website, is_host_blocked

GOA = "https://gssc.goa.gov.in/recruitment/candidates/advertisements/"
GOA_POLICY = "https://gssc.goa.gov.in/copyright-policy/"
TAX = "https://wm.incometaxindia.gov.in/recruitment-notices-rss-feed/-/asset_publisher/bxhj/rss"
TAX_POLICY = "https://www.incometaxindia.gov.in/tax-feeds"
TAX_COPYRIGHT = "https://www.incometaxindia.gov.in/copyright-policy"
PSC = "https://cms.upsc.gov.in/state-public-service-commissions/"
# Candidate hosts from the Union Commission directory, plus UT administration portals.
REGIONS = dict(item.split("=", 1) for item in """
AP=psc.ap.gov.in AR=appsc.gov.in AS=apsc.nic.in BR=bpsc.bihar.gov.in CG=psc.cg.gov.in GA=gpsc.goa.gov.in
GJ=gpsc.gujarat.gov.in HR=hpsc.gov.in HP=hppsc.hp.gov.in JH=www.jpsc.gov.in KA=kpsc.kar.nic.in
KL=www.keralapsc.gov.in MP=mppsc.mp.gov.in MH=mpsc.gov.in MN=mpscmanipur.gov.in ML=mpsc.meghalaya.gov.in
MZ=mpsc.mizoram.gov.in NL=npsc.nagaland.gov.in OD=www.opsc.gov.in PB=www.ppsc.gov.in RJ=rpsc.rajasthan.gov.in
SK=spsc.sikkim.gov.in TN=www.tnpsc.gov.in TG=www.tgpsc.gov.in TR=tpsc.tripura.gov.in UP=uppsc.up.nic.in
UK=psc.uk.gov.in WB=psc.wb.gov.in AN=andaman.gov.in CH=chandigarh.gov.in DN=ddd.gov.in DL=dsssb.delhi.gov.in
JK=jkpsc.nic.in LA=lssssb.ladakh.gov.in LD=lakshadweep.gov.in PY=recruitment.py.gov.in
""".split())
PORTALS = {
    "UPSC": "www.upsc.gov.in/advertisements/", "SSC": "ssc.gov.in/home/notice-board",
    "IBPS": "www.ibps.in/index.php/recruitment/", "SBI Careers": "sbi.co.in/web/careers/current-openings",
    "RBI Careers": "opportunities.rbi.org.in/", "Indian Railways": "indianrailways.gov.in/",
    "Railway Recruitment Boards": "www.rrbapply.gov.in/", "RRB Mumbai": "www.rrbmumbai.gov.in/",
    "ISRO": "www.isro.gov.in/Careers.html", "DRDO": "drdo.gov.in/drdo/offerings/vacancies",
    "India Post": "www.indiapost.gov.in/vacancies/recruitments", "Indian Army": "joinindianarmy.nic.in/",
    "Indian Navy": "www.joinindiannavy.gov.in/", "Indian Air Force": "indianairforce.nic.in/",
    "Bombay High Court": "bombayhighcourt.nic.in/recruitment.php", "Maharashtra Government": "www.maharashtra.gov.in/",
    "Maharashtra Police": "www.mahapolice.gov.in/", "Mumbai municipal corporation": "portal.mcgm.gov.in/",
    "Maharashtra district recruitment": "chhatrapatisambhajinagar.maharashtra.gov.in/en/notice_category/recruitment/",
    "Ahilyanagar recruitment": "ahilyanagar.maharashtra.gov.in/en/notice_category/recruitment/",
    "Dharashiv recruitment": "dharashiv.maharashtra.gov.in/notice_category/recruitment/",
    "AIIMS": "www.aiimsexams.ac.in/", "ESIC": "www.esic.gov.in/recruitments",
    "EPFO": "www.epfindia.gov.in/site_en/Recruitments.php", "LIC": "licindia.in/careers",
    "IIT Bombay": "iitb.ac.in/career/apply", "IIT Mandi": "iitmandi.ac.in/recruitments/teaching",
    "ONGC": "ongcindia.com/web/eng/career/recruitment-policy", "BHEL": "careers.bhel.in/",
    "Kendriya Vidyalaya Sangathan": "kvsangathan.nic.in/", "NIA": "www.nia.mha.gov.in/en/recruitment-notices",
    "Employment News India": "employmentnews.gov.in/", "National Career Service": "www.ncs.gov.in/",
    "Apprenticeship India": "www.apprenticeshipindia.gov.in/", "NATS Education Portal": "nats.education.gov.in/",
}
THIRD = {"FreeJobAlert": "www.freejobalert.com", "Sarkari Result": "www.sarkariresult.com",
         "MahaBharti": "mahabharti.in", "Majhi Naukri": "majhinaukri.in",
         "MahaNMK": "www.mahanmk.com", "Testbook": "testbook.com", "SarkariMap": "sarkarimap.org"}


def candidates():
    for region in INDIAN_STATES_AND_UTS:
        code = region["code"]
        commission = region["kind"] == "state" or code == "JK"
        yield (region["name"] + (" PSC" if commission else " recruitment"),
               "https://" + REGIONS[code] + "/", "official", PSC if commission else "UT recruitment candidate")
    for name, path in PORTALS.items():
        yield name, "https://" + path, "official", "Official portal candidate. Verify notice-level terms."
    for name, host in THIRD.items():
        yield name, "https://" + host + "/", "third_party", "Discovery only. Verify against original issuer."
    yield "Income Tax Department recruitment RSS", TAX, "rss", TAX_POLICY
    yield "Goa Staff Selection Commission", GOA, "official", GOA_POLICY


def install(db):
    """Idempotent. Never update a pre-existing permission, suspension or block."""
    for label, url, kind, note in candidates():
        if db.scalar(select(Source.id).where((Source.url == url) | (Source.name == label))):
            continue
        host = urlsplit(website(url)).hostname
        manual = url == GOA and not is_host_blocked(db, host)
        src = Source(name=label, url=url, country="IN", host=host, kind=kind, category_group="government",
                     enabled=manual, status="approved" if manual else "candidate",
                     permitted_method="manual_only", validation_notes=note,
                     last_validated_at=now() if manual else None)
        if manual:
            src.permission = Permission(collection_allowed=False, storage_allowed=True, reuse_allowed=True,
                local_display_allowed=True, evidence_quality="terms_documented", evidence_url=GOA_POLICY,
                notes="Reviewed first-party commission notices only. No automated requests.",
                terms_summary="Accurate factual local summaries only. Exclude third-party material.",
                attribution_requirements="Credit Goa Staff Selection Commission, open official links in new tabs.",
                rate_limit_rpm=1)
        db.add(src)
    db.flush()
