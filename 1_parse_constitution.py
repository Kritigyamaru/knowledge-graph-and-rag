import re
import json
import os



PART_RE = re.compile(r"^Part\s*[-–—]?\s*(I|1)\s*$", re.I)
PART_ANY_RE = re.compile(r"^Part\s*[-–—]?\s*([IVXLC\d]+)\s*$", re.I)

ARTICLE_RE = re.compile(r"^(\d{1,3})\.\s*(.+)$")
CLAUSE_RE = re.compile(r"^\((\d+)\)\s*(.+)")
SCHEDULE_RE = re.compile(r"^Schedule\s*[-–—]?\s*(\d+)\s*$", re.I)


ARTICLE_REF_RE = re.compile(
    r'\bArticle[s]?\s+(\d{1,3})(?:\s*(?:,|and)\s*(\d{1,3}))*',
    re.IGNORECASE
)

CLAUSE_REF_RE = re.compile(
    r'\bclause[s]?\s*\(?(\d+)\)?(?:\s*(?:,|and)\s*\(?(\d+)\)?)*',
    re.IGNORECASE
)



def split_article_title_and_body(text):
    for sep in [":", "—", "-"]:
        if sep in text:
            title, body = text.split(sep, 1)
            return title.strip(), body.strip()
    return text.strip(), ""

def clean_clause_text(text):
    return re.sub(r"^\(?\d+\)?\s*", "", text).strip()

def extract_article_refs(text):
    refs = set()
    for match in ARTICLE_REF_RE.finditer(text):
        refs.add(int(match.group(1)))
        for g in match.groups()[1:]:
            if g:
                refs.add(int(g))
    return sorted(refs)

def extract_clause_refs(text):
    refs = set()
    for match in CLAUSE_REF_RE.finditer(text):
        refs.add(int(match.group(1)))
        for g in match.groups()[1:]:
            if g:
                refs.add(int(g))
    return sorted(refs)



def parse_constitution(lines):
    data = {
        "constitution": "Constitution of Nepal",
        "parts": [],
        "schedules": []
    }

    current_part = None
    current_article = None
    current_schedule = None

    expecting_part_title = False
    expecting_schedule_title = False
    in_schedule_section = False

    part_i_seen = 0
    started = False

    for raw in lines:
        line = raw.strip()
        if not line:
            continue

        
        if not started:
            if PART_RE.match(line):
                part_i_seen += 1
                if part_i_seen == 2:
                    started = True
                else:
                    continue
            else:
                continue

        
        m = SCHEDULE_RE.match(line)
        if m:
            finalize_article(current_part, current_article)
            current_part = None
            current_article = None

            in_schedule_section = True
            expecting_schedule_title = True

            current_schedule = {
                "schedule_no": int(m.group(1)),
                "title": "",
                "text": ""
            }
            data["schedules"].append(current_schedule)
            continue

        if in_schedule_section:
            if expecting_schedule_title:
                current_schedule["title"] = line
                expecting_schedule_title = False
            else:
                current_schedule["text"] += line + " "
            continue

        
        m = PART_ANY_RE.match(line)
        if m:
            finalize_article(current_part, current_article)
            current_article = None

            current_part = {
                "part_no": m.group(1),
                "part_title": "",
                "articles": []
            }
            data["parts"].append(current_part)
            expecting_part_title = True
            continue

       
        if expecting_part_title and current_part:
            current_part["part_title"] = line
            expecting_part_title = False
            continue

        
        m = ARTICLE_RE.match(line)
        if m and current_part:
            finalize_article(current_part, current_article)

            article_no = int(m.group(1))
            rest = m.group(2).strip()
            title, inline_body = split_article_title_and_body(rest)

            current_article = {
                "article_no": article_no,
                "article_title": title,
                "clauses": [],
                "_pending_clause_1": inline_body
            }
            continue

        
        m = CLAUSE_RE.match(line)
        if m and current_article:
            clause_no = int(m.group(1))
            text = clean_clause_text(m.group(2))

            if clause_no == 1 and current_article["_pending_clause_1"]:
                text = clean_clause_text(
                    current_article["_pending_clause_1"] + " " + text
                )
                current_article["_pending_clause_1"] = ""

            current_article["clauses"].append({
                "clause_no": clause_no,
                "text": text
            })
            continue

        
        if current_article:
            if current_article["clauses"]:
                current_article["clauses"][-1]["text"] += " " + clean_clause_text(line)
            else:
                if current_article["_pending_clause_1"]:
                    current_article["_pending_clause_1"] += " " + line
                else:
                    current_article["_pending_clause_1"] = line

    finalize_article(current_part, current_article)

    for s in data["schedules"]:
        s["text"] = s["text"].strip()

    return data



def finalize_article(part, article):
    if not part or not article:
        return

    if article["clauses"]:
        if article["_pending_clause_1"]:
            article["clauses"].insert(0, {
                "clause_no": 1,
                "text": clean_clause_text(article["_pending_clause_1"])
            })

        article.pop("_pending_clause_1", None)

        
        for clause in article["clauses"]:
            text = clause["text"]

            art_refs = extract_article_refs(text)
            clause_refs = extract_clause_refs(text)

            if art_refs:
                clause["refers_to_articles"] = art_refs
            if clause_refs:
                clause["refers_to_clauses"] = clause_refs

    else:
        body = clean_clause_text(article["_pending_clause_1"])
        article["text"] = body

        art_refs = extract_article_refs(body)
        clause_refs = extract_clause_refs(body)

        if art_refs:
            article["refers_to_articles"] = art_refs
        if clause_refs:
            article["refers_to_clauses"] = clause_refs

        article.pop("_pending_clause_1", None)
        article.pop("clauses", None)

    part["articles"].append(article)



if __name__ == "__main__":
    INPUT_FILE = "old/result/constitution_lines.txt"
    OUTPUT_DIR = "output"
    OUTPUT_FILE = os.path.join(
        OUTPUT_DIR, "constitution_structured_FINAL_with_refs.json"
    )

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    with open(INPUT_FILE, encoding="utf-8") as f:
        lines = f.read().splitlines()

    parsed = parse_constitution(lines)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(parsed, f, indent=2, ensure_ascii=False)

    print("Parsing complete")
    print(f"Parts: {len(parsed['parts'])}")
    print(f"Articles: {sum(len(p['articles']) for p in parsed['parts'])}")
    print(f"Schedules: {len(parsed['schedules'])}")



