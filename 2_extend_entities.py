import json
import re
from collections import defaultdict



INSTITUTION_KEYWORDS = [
    "Commission", "Council", "Court", "Assembly",
    "Parliament", "Cabinet", "Judicial", "Election",
    "Authority", "Office", "Board"
]



FUNDAMENTAL_RIGHTS_PART = "3"
DIRECTIVE_PRINCIPLES_PART = "4"
AMENDMENT_PART = "31"



ARTICLE_REF_RE = re.compile(
    r"\bArticle\s+(\d+[A-Z]?)\b",
    re.IGNORECASE
)

CLAUSE_REF_RE = re.compile(
    r"\bclause\s*\((\d+[a-zA-Z]?)\)",
    re.IGNORECASE
)

TAG_RE = re.compile(r"\b[a-zA-Z]{5,}\b")



def enrich_entities(data):

    
    data["institutions"] = []
    data["fundamental_rights"] = []
    data["directive_principles"] = []
    data["amendments"] = []
    data["schedules_entities"] = []
    data["tags"] = defaultdict(int)

    data["article_references"] = []
    data["clause_references"] = []

    
    institution_seen = set()
    rights_seen = set()
    directive_seen = set()
    amendment_seen = set()
    article_ref_seen = set()
    clause_ref_seen = set()

    
    for part in data.get("parts", []):
        part_no = str(part.get("part_no")).strip()

        for article in part.get("articles", []):
            article_no = article.get("article_no")
            article_ref = f"Article {article_no}"
            article_title = article.get("article_title", "").strip()

            
            if part_no == FUNDAMENTAL_RIGHTS_PART:
                if article_no not in rights_seen:
                    rights_seen.add(article_no)
                    data["fundamental_rights"].append({
                        "article": article_ref,
                        "title": article_title
                    })

            
            if part_no == DIRECTIVE_PRINCIPLES_PART:
                if article_no not in directive_seen:
                    directive_seen.add(article_no)
                    data["directive_principles"].append({
                        "article": article_ref,
                        "title": article_title
                    })

            
            if part_no == AMENDMENT_PART:
                if article_no not in amendment_seen:
                    amendment_seen.add(article_no)
                    data["amendments"].append({
                        "article": article_ref,
                        "title": article_title
                    })

            
            text_blocks = []

            if article.get("text"):
                text_blocks.append({
                    "text": article["text"],
                    "source_clause": None
                })

            for clause in article.get("clauses", []):
                text_blocks.append({
                    "text": clause.get("text", ""),
                    "source_clause": clause.get("clause_no")
                })

            
            for block in text_blocks:
                text = block["text"]
                source_clause = block["source_clause"]

                if not text:
                    continue

                lower = text.lower()

                
                for kw in INSTITUTION_KEYWORDS:
                    if kw.lower() in lower and kw not in institution_seen:
                        institution_seen.add(kw)
                        data["institutions"].append({
                            "name": kw,
                            "source": article_ref
                        })

                
                for word in TAG_RE.findall(lower):
                    data["tags"][word] += 1

                
                for ref_no in ARTICLE_REF_RE.findall(text):
                    ref_article = f"Article {ref_no}"
                    key = (article_ref, source_clause, ref_article)

                    if ref_article != article_ref and key not in article_ref_seen:
                        article_ref_seen.add(key)
                        data["article_references"].append({
                            "from_article": article_ref,
                            "from_clause": source_clause,
                            "to_article": ref_article,
                            "context": text[:250]
                        })

                
                for ref_clause in CLAUSE_REF_RE.findall(text):
                    key = (article_ref, source_clause, ref_clause)

                    if key not in clause_ref_seen:
                        clause_ref_seen.add(key)
                        data["clause_references"].append({
                            "article": article_ref,
                            "from_clause": source_clause,
                            "to_clause": f"clause ({ref_clause})",
                            "context": text[:250]
                        })

    
    for schedule in data.get("schedules", []):
        schedule_no = schedule.get("schedule_no", "Unknown")
        schedule_ref = f"Schedule {schedule_no}"
        title = schedule.get("title", "")
        text = schedule.get("text", "")

        if not text.strip():
            continue

        lower = text.lower()

        data["schedules_entities"].append({
            "schedule": schedule_ref,
            "title": title,
            "text_preview": text[:300]
        })

        
        for kw in INSTITUTION_KEYWORDS:
            if kw.lower() in lower and kw not in institution_seen:
                institution_seen.add(kw)
                data["institutions"].append({
                    "name": kw,
                    "source": schedule_ref
                })

        
        for word in TAG_RE.findall(lower):
            data["tags"][word] += 1

    
    data["tags"] = dict(
        sorted(data["tags"].items(), key=lambda x: -x[1])[:50]
    )

    return data



if __name__ == "__main__":

    INPUT = "output/constitution_structured_FINAL_with_refs.json"
    OUTPUT = "output/constitution.json"

    with open(INPUT, encoding="utf-8") as f:
        data = json.load(f)

    enriched = enrich_entities(data)

    with open(OUTPUT, "w", encoding="utf-8") as f:
        json.dump(enriched, f, indent=2, ensure_ascii=False)

    print("Entity enrichment complete")
    print("Institutions:", len(enriched["institutions"]))
    print("Fundamental Rights:", len(enriched["fundamental_rights"]))
    print("Directive Principles:", len(enriched["directive_principles"]))
    print("Amendments:", len(enriched["amendments"]))
    print("Article References:", len(enriched["article_references"]))
    print("Clause References:", len(enriched["clause_references"]))
    print("Schedules:", len(enriched["schedules_entities"]))
    print("Tags:", len(enriched["tags"]))
