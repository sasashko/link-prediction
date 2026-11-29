"""get_data.py -- завантажує публічні набори даних для додаткової серії S4 (потрібен інтернет)."""
import os, urllib.request
os.makedirs("data", exist_ok=True); os.makedirs("data2", exist_ok=True)
MUSAE = "https://raw.githubusercontent.com/benedekrozemberczki/karateclub/master/dataset/node_level/{}/edges.csv"
FILES = {
    "data2/github_edges.csv": MUSAE.format("github"),
    "data2/facebook_edges.csv": MUSAE.format("facebook"),
    "data2/twitch_edges.csv": MUSAE.format("twitch"),
    "data2/wikipedia_edges.csv": MUSAE.format("wikipedia"),
    "data2/coauthor_cs.npz": "https://github.com/shchur/gnn-benchmark/raw/master/data/npz/ms_academic_cs.npz",
    "data/ind.cora.graph": "https://github.com/kimiyoung/planetoid/raw/master/data/ind.cora.graph",
    "data/ind.citeseer.graph": "https://github.com/kimiyoung/planetoid/raw/master/data/ind.citeseer.graph",
    "data/ind.pubmed.graph": "https://github.com/kimiyoung/planetoid/raw/master/data/ind.pubmed.graph",
}
for path, url in FILES.items():
    if not os.path.exists(path):
        print("завантаження", path); urllib.request.urlretrieve(url, path)
print("готово")
