import json
from pyvis.network import Network


with open("output/constitution.json", encoding="utf-8") as f:
    data = json.load(f)

net = Network(
    height="900px",
    width="100%",
    bgcolor="#ffffff",
    font_color="black",
    directed=True
)

net.barnes_hut()


net.add_node("Constitution", label="Constitution", shape="box", color="#F1948A")


for part in data["parts"]:
    part_id = f"Part {part['part_no']}"
    net.add_node(part_id, label=part_id, color="#D6EAF8")
    net.add_edge("Constitution", part_id, title="HAS_PART")

    for article in part["articles"]:
        art_id = f"Article {article['article_no']}"
        net.add_node(
            art_id,
            label=art_id,
            title=article.get("article_title", ""),
            color="#AED6F1"
        )
        net.add_edge(part_id, art_id, title="HAS_ARTICLE")

        for clause in article.get("clauses", []):
            cl_id = f"{art_id} Clause {clause['clause_no']}"
            net.add_node(
                cl_id,
                label=f"Clause {clause['clause_no']}",
                color="#F9E79F",
                size=10
            )
            net.add_edge(art_id, cl_id, title="HAS_CLAUSE")


for part in data["parts"]:
    for article in part["articles"]:
        src = f"Article {article['article_no']}"
        for ref in article.get("refers_to_articles", []):
            tgt = f"Article {ref}"
            net.add_edge(src, tgt, color="gray", title="REFERS_TO")


for inst in data.get("institutions", []):
    net.add_node(
        inst["name"],
        label=inst["name"],
        shape="box",
        color="#D5F5E3"
    )
    net.add_edge(inst["source"], inst["name"], title="ESTABLISHES")


for fr in data.get("fundamental_rights", []):
    fr_id = f"FR {fr['article']}"
    net.add_node(fr_id, label=fr["title"], color="#FADBD8")
    net.add_edge("Constitution", fr_id, title="DECLARES_RIGHT")
    net.add_edge(fr["article"], fr_id, title="GRANTS_RIGHT")


for dp in data.get("directive_principles", []):
    dp_id = f"DP {dp['article']}"
    net.add_node(dp_id, label=dp["title"], color="#E8DAEF")
    net.add_edge("Constitution", dp_id, title="DECLARES_PRINCIPLE")
    net.add_edge(dp["article"], dp_id, title="DECLARES_PRINCIPLE")


net.write_html("constitution_knowledge_graph.html")
print("HTML graph created: constitution_knowledge_graph.html")

