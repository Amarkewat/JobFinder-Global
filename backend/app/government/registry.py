"""Discovery is inert. Only reviewed, exact source profiles can enter the private collector."""
from urllib.parse import urlsplit
from pathlib import Path
from functools import lru_cache

from sqlalchemy import select

from ..database import now
from ..discovery.india_geo import INDIAN_STATES_AND_UTS
from ..models import Permission, Source
from ..safety import website, is_host_blocked

PORT = "https://mumbaiport.gov.in/people/advertisements"
PORT_POLICY = "https://mumbaiport.gov.in/page/copyright-policy"
GOA = "https://gssc.goa.gov.in/recruitment/candidates/advertisements/"
GOA_POLICY = "https://gssc.goa.gov.in/copyright-policy/"
TAX = "https://wm.incometaxindia.gov.in/recruitment-notices-rss-feed/-/asset_publisher/bxhj/rss"
# Only the observed robots handoff, never the feed URL or a domain wildcard.
TAX_ROBOTS = "https://wm.incometaxindia.gov.in/robots.txt"
TAX_TARGET = "https://www.incometaxindia.gov.in//robots.txt"
TAX_CANONICAL = "https://www.incometaxindia.gov.in/robots.txt"
TAX_POLICY = "https://www.incometaxindia.gov.in/tax-feeds"
TAX_COPYRIGHT = "https://www.incometaxindia.gov.in/copyright-policy"
SSB = "https://recruitment.ssb.gov.in/advertisementsUrl"
SSB_APPLICATION = "https://recruitment.ssb.gov.in/notificationUrl"
SSB_POLICY = "https://recruitment.ssb.gov.in/websitepolicyUrl"
PIB = "https://www.pib.gov.in/"
PIB_POLICY = "https://www.pib.gov.in/content/3604_2_CopyrightPolicy.aspx?lang=1&reg=6"
PIB_RSS = "https://pib.gov.in/RssMain.aspx?ModId=6&Lang=1&Regid=3"
PIB_FEEDS = "https://www.pib.gov.in/ViewRss.aspx?lang=1&reg=48"
GOV_FEEDS = {TAX: TAX_POLICY, PIB_RSS: PIB_FEEDS}
ROBOTS_HANDOFFS = {
    TAX: (TAX_ROBOTS, TAX_TARGET, TAX_CANONICAL),
    PIB_RSS: ("https://pib.gov.in/robots.txt", PIB+"robots.txt", PIB+"robots.txt"),
}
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


@lru_cache(maxsize=1)
def directory():
    # Static references only. No web requests, automatic grants or user-supplied endpoints.
    path = Path(__file__).with_name("directory.tsv")
    return tuple(line.split("\t") for line in path.read_text().splitlines() if line and not line.startswith("#"))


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
    yield "Mumbai Port Authority", PORT, "official", PORT_POLICY
    yield "Goa Staff Selection Commission", GOA, "official", GOA_POLICY
    yield "Sashastra Seema Bal", SSB, "official", SSB_POLICY
    yield "PIB Delhi · UPSC releases", PIB, "official", PIB_POLICY
    yield "PIB Delhi · English RSS", PIB_RSS, "rss", PIB_FEEDS
    for label, url in directory():
        yield label, url, "official", "Recruitment reference only. Verify the issuer, terms and automation separately."


def install(db, *, reviewed_pib=False, reviewed_ssb=False, reviewed_port=False):
    """Idempotent. Never update a pre-existing permission, suspension or block."""
    existing = db.execute(select(Source.name, Source.url)).all()
    names, urls = {r.name for r in existing}, {r.url for r in existing}
    for label, url, kind, note in candidates():
        if url in urls or label in names:
            continue
        host = urlsplit(website(url)).hostname
        names.add(label)
        urls.add(url)
        approved = url == GOA or (url == PORT and reviewed_port) or (url == PIB and reviewed_pib) or (url == SSB and reviewed_ssb)
        manual = approved and not is_host_blocked(db, host)
        src = Source(name=label, url=url, country="IN", host=host, kind=kind, category_group="government",
                     enabled=manual, status="approved" if manual else "candidate",
                     permitted_method="manual_only", validation_notes=note,
                     last_validated_at=now() if manual else None)
        if manual:
            src.permission = Permission(collection_allowed=False, storage_allowed=True, reuse_allowed=True,
                local_display_allowed=True, evidence_quality="terms_documented", evidence_url=note,
                notes="Reviewed first-party recruitment notices only. No automated requests.",
                terms_summary="Accurate factual local summaries only. Exclude third-party material.",
                attribution_requirements=("Credit Mumbai Port Authority. First-party only. No hyperlinks."
                                          if url == PORT else "Credit Goa Staff Selection Commission, open official links in new tabs."
                                          if url == GOA else "Credit Sashastra Seema Bal and link to its notices."
                                          if url == SSB else "Credit PIB Delhi and UPSC. Link to the original release."),
                rate_limit_rpm=1)
        db.add(src)
    db.flush()
