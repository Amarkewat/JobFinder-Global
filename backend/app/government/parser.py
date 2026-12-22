"""Conservative, labelled fields. Text and OCR are evidence for review, never executable instructions."""
from __future__ import annotations

import hashlib
import io
import json
import re
import shutil
import subprocess
import sys
import os
import threading
from datetime import datetime
from pathlib import Path

_PDF_SLOT = threading.BoundedSemaphore(1)
LIMIT = 6 * 1024 * 1024
DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
DATE = r"(?:\d{4}[./-]\d{1,2}[./-]\d{1,2}|\d{1,2}[./-]\d{1,2}[./-]\d{4})"


def extract_pdf(blob, ocr=False):
    if not blob.startswith(b"%PDF-") or len(blob) > LIMIT:
        raise ValueError("Use a PDF up to 6 MiB")
    if not _PDF_SLOT.acquire(blocking=False):
        raise ValueError("Another PDF is being processed")
    try:
        out = subprocess.run([sys.executable, "-I", str(Path(__file__).resolve()), "ocr" if ocr else "text"],
                             input=blob, capture_output=True, timeout=95, check=True)
        return json.loads(out.stdout)
    except (subprocess.SubprocessError, ValueError):
        raise ValueError("Cannot safely read PDF. Check page limit, encryption or local OCR tools.") from None
    finally:
        _PDF_SLOT.release()


def _isolated():
    import resource
    from pypdf import PdfReader
    resource.setrlimit(resource.RLIMIT_CPU, (40, 45))
    resource.setrlimit(resource.RLIMIT_FSIZE, (16 << 20, 16 << 20))
    if sys.platform == "linux":
        resource.setrlimit(resource.RLIMIT_AS, (640 << 20, 640 << 20))
    blob = sys.stdin.buffer.read(LIMIT + 1)
    pdf = PdfReader(io.BytesIO(blob))
    if pdf.is_encrypted or not 1 <= len(pdf.pages) <= 100:
        raise ValueError()
    pages, weak, used = [], [], []
    total = 0
    renderer = None
    for n, page in enumerate(pdf.pages, 1):
        text = page.extract_text()
        if len(text.strip()) < 35 or text.count("�") > 10:
            weak.append(n)
            if sys.argv[1] == "ocr" and len(used) < 8 and shutil.which("tesseract"):
                import pypdfium2 as pdfium
                if renderer is None:
                    renderer = pdfium.PdfDocument(blob)
                source = renderer[n-1]
                scale = 2000 / max(source.get_size())
                bitmap = source.render(scale=scale, grayscale=True)
                buf = bytes(bitmap.buffer)
                pgm = f"P5\n{bitmap.width} {bitmap.height}\n255\n".encode() + b"".join(
                    buf[y*bitmap.stride:y*bitmap.stride+bitmap.width] for y in range(bitmap.height))
                bitmap.close()
                source.close()
                local = Path(__file__).resolve().parents[3] / "data" / "tessdata"
                env = dict(os.environ, OMP_THREAD_LIMIT="1")
                if (local / "eng.traineddata").is_file():
                    env["TESSDATA_PREFIX"] = str(local)
                langs = subprocess.check_output(["tesseract", "--list-langs"], env=env, timeout=4).decode().splitlines()
                lang = "+".join(code for code in ("eng", "hin", "mar") if code in langs)
                if lang:
                    text = subprocess.check_output(["tesseract", "stdin", "stdout", "-l", lang],
                                                   env=env, input=pgm, timeout=18).decode()
                    # A Devanagari-first pass on an English page can change digits.
                    # Switch order only for predominantly Devanagari scanned text.
                    local_lang = "+".join(code for code in ("hin", "mar", "eng") if code in langs)
                    if (lang != local_lang and len(re.findall(r"[\u0900-\u097f]", text)) >
                            max(15, len(re.findall(r"[a-zA-Z]", text)))):
                        alternate = subprocess.check_output(["tesseract", "stdin", "stdout", "-l", local_lang],
                                                            env=env, input=pgm, timeout=18).decode()
                        if alternate.strip():
                            text = alternate
                    used.append(n)
        total += len(text)
        if total > 750000:
            raise ValueError()
        pages.append(text)
    print(json.dumps(dict(text="\n\f\n".join(pages), weak_pages=weak, ocr_pages=used,
                          digest=hashlib.sha256(blob).hexdigest())))


def first(pattern, text):
    m = re.search(pattern, text, re.I | re.M)
    return m[1].strip() if m else None


MONTHS = (
    "January जनवरी जानेवारी", "February फरवरी फ़रवरी फेब्रुवारी", "March मार्च", "April अप्रैल एप्रिल",
    "May मई मे", "June जून", "July जुलाई जुलै", "August अगस्त ऑगस्ट", "September सितंबर सितम्बर सप्टेंबर",
    "October अक्टूबर ऑक्टोबर", "November नवंबर नवम्बर नोव्हेंबर", "December दिसंबर दिसम्बर डिसेंबर")
MONTH_INDEX = {m.casefold(): i for i, names in enumerate(MONTHS, 1) for m in names.split()}
NAMED_DATE = re.compile(r"(?<!\d)(\d{1,2})(?:th|st|nd|rd)?[ \t]+(" + "|".join(MONTH_INDEX)
                        + r"),?[ \t]+(\d{4})(?!\d)", re.I)


def numeric_date(m):
    return f"{m[1]}/{MONTH_INDEX[m[2].casefold()]}/{m[3]}"


def date_field(label, text):
    value = first(r"(?:" + label + r")\s*(?:is|दिनांक|दि\.?)?\s*[:：–-]?\s*(" + DATE + r")(?!\d)", text)
    if value:
        parts = re.split(r"[./-]", value)
        if len(parts[0]) != 4:
            parts.reverse()
        try:
            return datetime(*map(int, parts)).date().isoformat()
        except ValueError:
            pass


def field(label, text):
    return first(r"^\s*(?:" + label + r")[ \t]*[:：–-][ \t]*([^\n]{1,500})", text)


def parse_post(name, block, count=None):
    number = count or first(r"(?:number of posts|vacancies|पद संख्या|पदसंख्या|रिक्त पदे|पदांची संख्या|रिक्तियों की संख्या|कुल पद|जागा)\s*[:–-]\s*(\d+)", block)
    cat = first(r"(?:number of posts|category.wise|reservation|आरक्षण|प्रवर्गनिहाय|श्रेणीवार)[^\n]*?[:(]\s*([^\n)]{1,180})", block)
    groups = {k.upper(): int(v) for k,v in re.findall(r"\b(UR|EWS|OBC|SC|ST|GEN)\s*[-:–]\s*(\d+)", cat or "", re.I)}
    for k,v in re.findall(r"(खुला|अनारक्षित|सामान्य|अनुसूचित जाती|अनुसूचित जाति|अनुसूचित जनजाति|इतर मागासवर्ग|अन्य पिछड़ा वर्ग)\s*[-:–]\s*(\d+)",cat or ""):
        groups[k] = int(v)
    line = first(r"^Total\s+(\d+(?: +\d+){5})\s*$", block)
    if line and "UR ST SC OBC EWS" in " ".join(block.split()) and number and int(line.split()[0]) == int(number):
        groups = dict(zip("UR ST SC OBC EWS".split(), map(int, line.split()[1:])))
    age = first(r"(?:age limit|वयोमर्यादा|वय मर्यादा|आयु सीमा|आयुसीमा|\bage\b)\s*[:–-]?\s*([^\n]{1,170})", block) or ""
    span = re.search(r"(\d{1,2})\s*(?:to|ते|से|[-–])\s*(\d{1,2})\b", age, re.I)
    lo = first(r"(?:minimum age|किमान वय|न्यूनतम आयु)\s*:?\s*(\d{1,2})\b", block)
    hi = first(r"(?:not exceeding|maximum age|कमाल वय|अधिकतम आयु)\s*:?\s*(\d{1,2})\b", block)
    if span:
        lo, hi = span.groups()
    qual = field("qualifications?|required qualifications?|शैक्षणिक पात्रता|शैक्षिक योग्यता|शैक्षणिक योग्यता|शैक्षिक अर्हता|योग्यता|पात्रता", block)
    essential = first(r"essential\s*:\s*([\s\S]{1,2600}?)(?=desirable\s*:|level of pay|age limit)", block)
    degrees = []
    if qual:
        for name_re, label in [(r"\b10th(?: pass)?\b|दहावी|दसवीं", "10th Pass"),
                                (r"\b12th(?: pass)?\b|बारावी|बारहवीं", "12th Pass"),
                                (r"\bITI\b|आयटीआय|आईटीआई", "ITI"), (r"\bdiploma\b|डिप्लोमा", "Diploma"),
                                (r"(?<!post )(?<!post-)\bgraduate\b|स्नातक(?!ो)|पदवीधर", "Graduate"),
                                (r"\bpost[ -]?graduate\b|स्नातकोत्तर|पदव्युत्तर", "Postgraduate"),
                                (r"\bPh\.?D\b|पीएचडी", "PhD")]:
            if re.search(name_re, qual, re.I):
                degrees.append(label)
    return dict(name=name, department=field("name of department|department|विभाग", block),
                vacancies=int(number) if number else None, categories=groups,
                criteria=qual or (" ".join(essential.split()) if essential else None),
                qualifications=degrees, min_age=int(lo) if lo else None, max_age=int(hi) if hi else None,
                relaxation=field("age relaxation|वयात सूट|आयु में छूट", block),
                experience=field("experience|अनुभव", block),
                pay=field("salary|pay scale|pay level|वेतनमान|वेतनश्रेणी|मानधन|वेतन", block) or first(r"level of pay\s*(Level\s*[-–]?\s*\d+)", block))


def parse(text):
    text = text.translate(DIGITS).replace("\r", "")
    # Join split month digits only within a date. Never join arbitrary adjacent counts.
    text = re.sub(r"(?<!\d)(\d{1,2})([./-])([01])[ \t]+(\d)\2(\d{4})(?!\d)",
                  r"\1\2\3\4\2\5", text)
    text = NAMED_DATE.sub(numeric_date, text)
    flat = " ".join(text.split())
    # A broken text layer can repeat the heading before the complete block.
    # Ignore a heading whose next token is prose or a syllabus section number.
    ad_match = next((m for m in re.finditer(
        r"(?:advertisement|advt\.?|जाहिरात|विज्ञापन)\s*(?:no\.?|number|क्रमांक|क्र\.?|संख्या|सं\.?)"
        r"\s*[:–-]?\s*([\w./-]{1,100}(?: of year \d{4})?)", text, re.I)
        if re.search(r"\d", m[1]) and not re.fullmatch(r"\d+\.\d+", m[1])), None)
    ad = ad_match[1] if ad_match else None
    matches = list(re.finditer(r"^\s*(?:\d+[.)]\s*)?(?:name of post|post name|पदाचे नाव|पद का नाम|पदनाम|पदाचे नांव|पद का विवरण)\s*[:–-][ \t]*([^\n]+)", text, re.I | re.M))
    posts = []
    for i, m in enumerate(matches[:150]):
        label = re.split(r"\s*[–-]\s*(\d+)\s+posts?\s*$", m[1].strip(), flags=re.I)
        posts.append(parse_post(label[0], text[m.end():matches[i+1].start() if i+1 < len(matches) else None],
                                label[1] if len(label)>1 else None))
    action = "new"
    patterns = dict((("cancelled", "recruitment (?:is )?cancelled|cancellation of recruitment|भरती रद्द|भर्ती रद्द|विज्ञापन निरस्त|जाहिरात रद्द"),
                          ("extension", "extension of (?:last date|deadline)|last date extended|मुदतवाढ|मुदत वाढ|तिथि विस्तार|तिथि बढ़ाई|तिथि में विस्तार|तारीख वाढव"),
                          ("corrigendum", "corrigendum|शुद्धिपत्रक?|शुद्धीपत्रक|संशोधन सूचना")))
    for kind, pattern in patterns.items():
        if re.search(pattern, flat, re.I):
            action = kind
            break
    total = first(r"(?:total vacancies|एकूण जागा|एकूण पदे|कुल रिक्तियां|कुल रिक्तियाँ)\s*[:–-]\s*(\d+)", text)
    derived = not total
    if not total and posts and all(p["vacancies"] for p in posts):
        total = sum(p["vacancies"] for p in posts)
    doc = dict(advertisement=ad, title=field("title|recruitment title|शीर्षक", text),
                issuer=field("recruiting department|department|विभाग|संस्था", text),
                posted=date_field(r"dated|published|प्रकाशन दिनांक|प्रसिद्धी दिनांक|प्रकाशन तिथि|जाहिरात दिनांक", flat),
                start=date_field("application start date|opening date|अर्ज सुरू|अर्ज करण्याची सुरुवात|आवेदन शुरू|आवेदन प्रारंभ|आवेदन की प्रारंभिक तिथि", flat),
                deadline=date_field("last date(?: for submitting the(?: applications for the post)?)?|closing date|application deadline|application last date|अर्ज करण्याची अंतिम तारीख|अंतिम दिनांक|अंतिम तिथि|अंतिम तारीख|अंतिम दिनांकापर्यंत|extended to|revised last date", flat),
                exam=date_field("exam(?:ination)? date|परीक्षा दिनांक|परीक्षा तिथि", flat),
                fees=field("application fee[s]?|अर्ज शुल्क|आवेदन शुल्क|परीक्षा शुल्क|परीक्षा फी", text),
                selection=field("selection process|निवड प्रक्रिया|चयन प्रक्रिया", text),
                state=field("state|राज्य", text), district=field("district|जिल्हा|जिला", text),
                application=field("apply online|application link|अर्ज लिंक|आवेदन लिंक|अर्ज करण्याची लिंक|ऑनलाइन आवेदन|ऑनलाईन अर्ज", text),
                website=field("website|संकेतस्थळ|वेबसाइट", text),
                pdf=field("notification pdf|official notification|जाहिरात लिंक|अधिकृत जाहिरात|आधिकारिक अधिसूचना", text),
                total=int(total) if total else None, posts=posts, action=action, tags=[], country="IN")


    if action == "extension":
        # Never take the first (old) deadline as the revised one.
        doc["deadline"] = date_field(
            r"extended to|revised last date|new deadline|last date extended to|सुधारित अंतिम दिनांक|वाढीव अंतिम तारीख|नई अंतिम तिथि|संशोधित अंतिम तिथि", flat
        ) or doc["deadline"]
    evidence = {}
    def mark(key, offset):
        page = 1 + text.count("\f", 0, offset)
        line = 1 + text.count("\n", text.rfind("\f", 0, offset)+1, offset)
        evidence[key] = f"p{page} · line {line}"
    if ad_match:
        mark("advertisement", ad_match.start(1))
    for key, pattern in {
        "posted": r"dated|published|प्रकाशन (?:दिनांक|तिथि)|प्रसिद्धी दिनांक|जाहिरात दिनांक",
        "start": r"application start date|opening date|अर्ज सुरू|सुरुवात|आवेदन (?:शुरू|प्रारंभ|की प्रारंभिक तिथि)",
        "deadline": r"last date(?: for submitting the(?: applications for the post)?)?|closing date|deadline|अंतिम (?:तारीख|तिथि|दिनांक)|extended to",
        "exam": r"exam(?:ination)? date|परीक्षा दिनांक|परीक्षा तिथि",
        "total": r"total vacancies|एकूण (?:जागा|पदे)|कुल रिक्त",
    }.items():
        if not doc.get(key) or (key=="total" and derived):
            continue
        for m in re.finditer(pattern, text, re.I):
            if key in ("posted","start","deadline","exam") and date_field("^(?:"+pattern+")", " ".join(text[m.start():m.start()+160].split())) != doc[key]:
                continue
            mark(key, m.start())
            break
    if derived and total:
        evidence["total"] = "Sum of all extracted post counts"
    if action != "new":
        m = re.search(patterns[action], text, re.I)
        if m:
            mark("action", m.start())
    for key in ("title","issuer","fees","selection","district","state","application","website","pdf"):
        if doc[key]:
            mark(key,text.index(doc[key]))
    for i, post in enumerate(posts):
        start = matches[i].start(1)
        end = matches[i+1].start() if i+1 < len(matches) else len(text)
        prefix = f"posts.{i}."
        mark(prefix+"name",start)
        for k, v in post.items():
            if v is None or v == [] or v == {} or k=="name":
                continue
            pattern = {"min_age":r"age|वय|आयु", "max_age":r"age|वय|आयु",
                       "categories":r"category.wise|आरक्षण|प्रवर्गनिहाय|श्रेणीवार|reservation|\bUR\b",
                       "vacancies":r"vacancies|number of posts|पदसंख्या|पद संख्या|रिक्त पदे|कुल पद|पदांची संख्या|रिक्तियों की संख्या|जागा|\d+\s+posts?",
                       "qualifications":r"qualification|पात्रता|योग्यता|अर्हता"}.get(k,re.escape(str(v)))
            m = re.search(pattern,text[start:end],re.I)
            if m:
                mark(prefix+k,start+m.start())
    doc["field_evidence"] = evidence
    return doc


if __name__ == "__main__":
    _isolated()
