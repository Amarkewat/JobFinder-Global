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
                    used.append(n)
        total += len(text)
        if total > 750000:
            raise ValueError()
        pages.append(text)
    print(json.dumps(dict(text="\n".join(pages), weak_pages=weak, ocr_pages=used,
                          digest=hashlib.sha256(blob).hexdigest())))


def first(pattern, text):
    m = re.search(pattern, text, re.I | re.M)
    return m[1].strip() if m else None


def date_field(label, text):
    value = first(r"(?:" + label + r")\s*(?:is|दि\.?)?\s*[:–-]?\s*(" + DATE + r")(?!\d)", text)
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
    number = count or first(r"(?:number of posts|vacancies|पद संख्या|पदसंख्या|रिक्त पदे|कुल पद)\s*[:–-]\s*(\d+)", block)
    cat = first(r"(?:number of posts|category.wise|प्रवर्गनिहाय|श्रेणीवार)[^\n]*?[:(]\s*([^\n)]{1,180})", block)
    groups = {k.upper(): int(v) for k,v in re.findall(r"\b(UR|EWS|OBC|SC|ST|GEN)\s*[-:–]\s*(\d+)", cat or "", re.I)}
    line = first(r"^Total\s+(\d+(?: +\d+){5})\s*$", block)
    if line and "UR ST SC OBC EWS" in " ".join(block.split()) and number and int(line.split()[0]) == int(number):
        groups = dict(zip("UR ST SC OBC EWS".split(), map(int, line.split()[1:])))
    age = first(r"(?:age limit|वयोमर्यादा|आयु सीमा|age)\s*[:–-]?\s*([^\n]{1,170})", block) or ""
    span = re.search(r"(\d{1,2})\s*(?:to|ते|से|[-–])\s*(\d{1,2})\b", age, re.I)
    lo = first(r"(?:minimum age|किमान वय|न्यूनतम आयु)\s*:?\s*(\d{1,2})\b", block)
    hi = first(r"(?:not exceeding|maximum age|कमाल वय|अधिकतम आयु)\s*:?\s*(\d{1,2})\b", block)
    if span:
        lo, hi = span.groups()
    qual = field("qualifications?|required qualifications?|शैक्षणिक पात्रता|शैक्षिक योग्यता|योग्यता", block)
    essential = first(r"essential\s*:\s*([\s\S]{1,2600}?)(?=desirable\s*:|level of pay|age limit)", block)
    degrees = []
    if qual:
        for name_re, label in [(r"\b10th(?: pass)?\b|दहावी|दसवीं", "10th Pass"),
                                (r"\b12th(?: pass)?\b|बारावी|बारहवीं", "12th Pass"),
                                (r"\bITI\b", "ITI"), (r"\bdiploma\b|डिप्लोमा", "Diploma"),
                                (r"\bgraduate\b|स्नातक(?!ो)|पदवीधर", "Graduate"),
                                (r"\bpostgraduate\b|स्नातकोत्तर|पदव्युत्तर", "Postgraduate")]:
            if re.search(name_re, qual, re.I):
                degrees.append(label)
    return dict(name=name, department=field("name of department|department|विभाग", block),
                vacancies=int(number) if number else None, categories=groups,
                criteria=qual or (" ".join(essential.split()) if essential else None),
                qualifications=degrees, min_age=int(lo) if lo else None, max_age=int(hi) if hi else None,
                relaxation=field("age relaxation|वयात सूट|आयु में छूट", block),
                experience=field("experience|अनुभव", block),
                pay=field("salary|pay scale|वेतनमान|वेतन", block) or first(r"level of pay\s*(Level\s*[-–]?\s*\d+)", block))


def parse(text):
    text = text.translate(DIGITS).replace("\r", "")
    flat = " ".join(text.split())
    ad = first(r"(?:advertisement|advt\.?|जाहिरात|विज्ञापन)\s*(?:no\.?|number|क्रमांक|क्र\.?|संख्या)\s*[:–-]?\s*([\w./-]+(?: of year \d{4})?)", text)
    matches = list(re.finditer(r"^\s*(?:\d+[.)]\s*)?(?:name of post|post name|पदाचे नाव|पद का नाम|पदनाम)\s*[:–-][ \t]*([^\n]+)", text, re.I | re.M))
    posts = []
    for i, m in enumerate(matches[:150]):
        label = re.split(r"\s*[–-]\s*(\d+)\s+posts?\s*$", m[1].strip(), flags=re.I)
        posts.append(parse_post(label[0], text[m.end():matches[i+1].start() if i+1 < len(matches) else None],
                                label[1] if len(label)>1 else None))
    if ad and not re.search(r"\d", ad):
        ad = None
    action = "new"
    for kind, pattern in (("cancelled", "recruitment (?:is )?cancelled|cancellation of recruitment|भरती रद्द|भर्ती रद्द"),
                          ("extension", "extension of (?:last date|deadline)|last date extended|मुदतवाढ|तिथि विस्तार"),
                          ("corrigendum", "corrigendum|शुद्धिपत्रक?|शुद्धीपत्रक")):
        if re.search(pattern, flat, re.I):
            action = kind
            break
    total = first(r"(?:total vacancies|एकूण जागा|कुल रिक्तियां)\s*[:–-]\s*(\d+)", text)
    if not total and posts and all(p["vacancies"] for p in posts):
        total = sum(p["vacancies"] for p in posts)
    return dict(advertisement=ad, title=field("title|recruitment title|शीर्षक", text),
                issuer=field("recruiting department|department|विभाग", text),
                posted=date_field(r"dated|published|प्रकाशन दिनांक|प्रसिद्धी दिनांक|प्रकाशन तिथि|जाहिरात दिनांक", flat),
                start=date_field("application start date|opening date|अर्ज सुरू|आवेदन शुरू", flat),
                deadline=date_field("last date(?: for submitting the applications for the post)?|closing date|application deadline|application last date|अर्ज करण्याची अंतिम तारीख|अंतिम दिनांक|अंतिम तिथि|extended to|revised last date", flat),
                exam=date_field("exam(?:ination)? date|परीक्षा दिनांक|परीक्षा तिथि", flat),
                fees=field("application fee[s]?|अर्ज शुल्क|आवेदन शुल्क", text),
                selection=field("selection process|निवड प्रक्रिया|चयन प्रक्रिया", text),
                state=field("state|राज्य", text), district=field("district|जिल्हा|जिला", text),
                application=field("apply online|application link|अर्ज लिंक|आवेदन लिंक", text),
                website=field("website|संकेतस्थळ|वेबसाइट", text),
                pdf=field("notification pdf|official notification", text),
                total=int(total) if total else None, posts=posts, action=action, tags=[], country="IN")


if __name__ == "__main__":
    _isolated()
