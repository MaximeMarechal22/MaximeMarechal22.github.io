from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
import html
import json
from pathlib import Path
import re
from urllib.parse import urlparse
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "news.json"

FEEDS = [
    {
        "url": "https://www.cert.ssi.gouv.fr/feed/",
        "source": "CERT-FR",
        "category": "CYBERSÉCURITÉ",
        "icon": "!",
        "label": "CERT-FR · AVIS DE SÉCURITÉ",
        "takeaway": "Consulter les avis officiels et appliquer les correctifs sans attendre.",
        "hosts": {"cert.cyber.gouv.fr", "www.cert.cyber.gouv.fr"},
        "keywords": ("vulnérabilité", "vulnerabilite", "avis", "alerte", "correctif"),
    },
    {
        "url": "https://github.blog/changelog/feed/",
        "source": "GitHub Changelog",
        "category": "OUTILS DE DÉVELOPPEMENT",
        "icon": "⌘",
        "label": "GITHUB CHANGELOG · DÉVELOPPEMENT",
        "takeaway": "Suivre l’évolution des outils et vérifier leur impact sur les projets.",
        "hosts": {"github.blog", "blog.github.com"},
        "keywords": ("security", "secret", "developer", "api", "code", "copilot", "action"),
    },
    {
        "url": "https://www.cnil.fr/fr/rss.xml",
        "source": "CNIL",
        "category": "DONNÉES & VIE PRIVÉE",
        "icon": "◈",
        "label": "CNIL · DONNÉES PERSONNELLES",
        "takeaway": "Intégrer la protection des données dès la conception des services.",
        "hosts": {"www.cnil.fr", "cnil.fr"},
        "keywords": ("données personnelles", "donnees personnelles", "vie privée", "vie privee", "intelligence artificielle", "algorithme", "sécurité", "securite", "manipulation", "cookie", "risques en ligne"),
    },
]


class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def plain_text(value):
    extractor = TextExtractor()
    extractor.feed(html.unescape(value))
    text = re.sub(r"\s+", " ", " ".join(extractor.parts)).strip()
    text = re.sub(r"\s+The post .*$", "", text)
    if len(text) > 240:
        sentence_end = max(text.rfind(mark, 0, 240) for mark in ".!?")
        if sentence_end >= 120:
            return text[:sentence_end + 1]
        return text[:237].rsplit(" ", 1)[0] + "…"
    return text


def parse_date(value):
    parsed = parsedate_to_datetime(value)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def read_feed(feed, now=None):
    request = Request(
        feed["url"],
        headers={
            "User-Agent": "MaximeMarechal22-portfolio-news/1.0",
            "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml",
        },
    )
    with urlopen(request, timeout=30) as response:
        document = ET.fromstring(response.read())

    current_time = now or datetime.now(timezone.utc)
    entries = []
    for item in document.findall("./channel/item"):
        title = plain_text(item.findtext("title", default=""))
        summary = plain_text(item.findtext("description", default=""))
        link = item.findtext("link", default="").strip()
        published = item.findtext("pubDate", default="").strip()
        if not title or not summary or not link or not published:
            continue

        parsed_link = urlparse(link)
        if parsed_link.scheme != "https" or parsed_link.hostname not in feed["hosts"]:
            continue

        published_at = parse_date(published)
        if published_at > current_time:
            continue

        entries.append({
            "title": title,
            "summary": summary,
            "url": link,
            "publishedAt": published_at.isoformat().replace("+00:00", "Z"),
            "_date": published_at,
        })

    if not entries:
        raise RuntimeError(f"Aucun article exploitable dans le flux {feed['source']}.")

    matching = [
        entry for entry in entries
        if any(keyword in (entry["title"] + " " + entry["summary"]).casefold() for keyword in feed["keywords"])
    ]
    latest = max(matching or entries, key=lambda entry: entry["_date"])
    latest.pop("_date")
    latest.update({
        "source": feed["source"],
        "category": feed["category"],
        "icon": feed["icon"],
        "label": feed["label"],
        "takeaway": feed["takeaway"],
    })
    return latest


def main():
    articles = [read_feed(feed) for feed in FEEDS]
    articles.sort(key=lambda article: article["publishedAt"], reverse=True)
    payload = {
        "updatedAt": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "articles": articles,
    }
    OUTPUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Veille mise à jour : {len(articles)} articles dans {OUTPUT.name}.")


if __name__ == "__main__":
    main()
