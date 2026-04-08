import json
import re
from py2neo import Graph, Node, Relationship


graph = Graph("bolt://localhost:7687", auth=("neo4j", "testtest"))
graph.delete_all()



with open("output/constitution.json", encoding="utf-8") as f:
    data = json.load(f)


constitution = Node(
    "Constitution",
    name=data["constitution"],
    node_type="Constitution"
)
graph.create(constitution)

article_index = {}   
clause_index = {}    
article_nodes = []



for part in data["parts"]:

    part_node = Node(
        "Part",
        part_no=str(part["part_no"]),
        title=part["part_title"],
        node_type="Part"
    )
    graph.create(part_node)
    graph.create(Relationship(constitution, "HAS_PART", part_node))

    for article in part["articles"]:
        art_no = int(article["article_no"])

        clauses = article.get("clauses", [])
        full_text = " ".join(c["text"] for c in clauses)

        article_node = Node(
            "Article",
            article_no=art_no,
            title=article.get("article_title", ""),
            text=full_text,
            refers_to_articles=article.get("refers_to_articles", []),
            refers_to_clauses=article.get("refers_to_clauses", []),
            node_type="Article"
        )

        graph.create(article_node)
        graph.create(Relationship(part_node, "HAS_ARTICLE", article_node))

        article_index[art_no] = article_node
        article_nodes.append(article_node)

        
        for clause in clauses:
            cl_no = int(clause["clause_no"])

            clause_node = Node(
                "Clause",
                clause_no=cl_no,
                article_no=art_no,
                text=clause["text"],
                refers_to_articles=clause.get("refers_to_articles", []),
                refers_to_clauses=clause.get("refers_to_clauses", []),
                node_type="Clause"
            )

            graph.create(clause_node)
            graph.create(Relationship(article_node, "HAS_CLAUSE", clause_node))

            clause_index[(art_no, cl_no)] = clause_node



for art_no, article_node in article_index.items():
    for ref in article_node["refers_to_articles"]:
        if ref in article_index and ref != art_no:
            graph.create(
                Relationship(article_node, "REFERS_TO_ARTICLE", article_index[ref])
            )



for (art_no, cl_no), clause_node in clause_index.items():

    for ref_art in clause_node["refers_to_articles"]:
        if ref_art in article_index:
            graph.create(
                Relationship(clause_node, "REFERS_TO_ARTICLE", article_index[ref_art])
            )

    for ref_cl in clause_node["refers_to_clauses"]:
        key = (art_no, ref_cl)
        if key in clause_index and ref_cl != cl_no:
            graph.create(
                Relationship(clause_node, "REFERS_TO_CLAUSE", clause_index[key])
            )



for fr in data.get("fundamental_rights", []):
    art_no = int(fr["article"].split()[-1])

    fr_node = Node(
        "FundamentalRight",
        name=fr.get("title", fr["article"]),
        article_no=art_no,
        node_type="FundamentalRight"
    )
    graph.create(fr_node)
    graph.create(Relationship(constitution, "DECLARES_RIGHT", fr_node))

    if art_no in article_index:
        graph.create(Relationship(article_index[art_no], "GRANTS_RIGHT", fr_node))


for dp in data.get("directive_principles", []):
    match = re.search(r"Article\s+(\d+)", dp["article"])
    if not match:
        continue

    art_no = int(match.group(1))

    dp_node = Node(
        "DirectivePrinciple",
        name=dp.get("title", dp["article"]),
        article_no=art_no,
        node_type="DirectivePrinciple"
    )
    graph.create(dp_node)
    graph.create(Relationship(constitution, "DECLARES_PRINCIPLE", dp_node))

    if art_no in article_index:
        graph.create(
            Relationship(article_index[art_no], "DECLARES_PRINCIPLE", dp_node)
        )



for inst in data.get("institutions", []):
    inst_node = Node(
        "Institution",
        name=inst["name"],
        node_type="Institution"
    )
    graph.merge(inst_node, "Institution", "name")

    if "source" in inst:
        art_no = int(inst["source"].split()[-1])
        if art_no in article_index:
            graph.create(
                Relationship(article_index[art_no], "ESTABLISHES", inst_node)
            )



for am in data.get("amendments", []):
    art_no = int(am["article"].split()[-1])

    am_node = Node(
        "Amendment",
        name=am.get("title", am["article"]),
        article_no=art_no,
        node_type="Amendment"
    )
    graph.create(am_node)
    graph.create(Relationship(constitution, "HAS_AMENDMENT", am_node))

    if art_no in article_index:
        graph.create(
            Relationship(am_node, "AMENDS", article_index[art_no])
        )



print("FULL constitutional graph created ")






