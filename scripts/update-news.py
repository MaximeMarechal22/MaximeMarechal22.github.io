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
        "url": "https://openai.com/news/rss.xml",
        "source": "OpenAI",
        "category": "INTELLIGENCE ARTIFICIELLE",
        "icon": "O",
        "label": "OPENAI · ACTUALITÉS",
        "takeaway": "Analyser les nouveautés, les usages responsables et les limites des nouveaux modèles.",
        "hosts": {"openai.com", "www.openai.com"},
        "keywords": ("ai", "model", "models", "modèle", "modèles", "agent", "research", "safety"),
        "type": "rss",
    },
    {
        "url": "https://www.anthropic.com/news",
        "source": "Anthropic",
        "category": "INTELLIGENCE ARTIFICIELLE",
        "icon": "A",
        "label": "ANTHROPIC · ACTUALITÉS",
        "takeaway": "Suivre les avancées techniques, les évaluations de risques et les nouvelles capacités.",
        "hosts": {"anthropic.com", "www.anthropic.com"},
        "keywords": ("claude", "model", "ai", "research", "risk", "safety"),
        "type": "anthropic-html",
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
        "type": "rss",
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


def parse_anthropic_date(value):
    months = {
        "Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6,
        "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12,
    }
    match = re.fullmatch(r"([A-Z][a-z]{2})\s+(\d{1,2}),\s+(\d{4})", value.strip())
    if not match:
        raise ValueError(f"Format de date Anthropic inconnu : {value}")
    month = months.get(match.group(1))
    if month is None:
        raise ValueError(f"Mois Anthropic inconnu : {value}")
    return datetime(int(match.group(3)), month, int(match.group(2)), tzinfo=timezone.utc)


def read_anthropic_news(feed, now=None):
    request = Request(
        feed["url"],
        headers={"User-Agent": "MaximeMarechal22-portfolio-news/1.0", "Accept": "text/html"},
    )
    with urlopen(request, timeout=30) as response:
        document = response.read().decode("utf-8")

    current_time = now or datetime.now(timezone.utc)
    entries = []
    for block in re.findall(r'<li class="[^"]*bxgyUW_row[^"]*"[^>]*>(.*?)</li\s*>', document, re.I | re.S):
        title_match = re.search(r"<h3[^>]*>(.*?)</h3>", block, re.I | re.S)
        summary_match = re.search(r"<p[^>]*>(.*?)</p>", block, re.I | re.S)
        link_match = re.search(r'href="(/news/[^"#?]+)"', block, re.I)
        date_match = re.search(r"<time[^>]*>(.*?)</time>", block, re.I | re.S)
        if not all((title_match, summary_match, link_match, date_match)):
            continue

        title = plain_text(title_match.group(1))
        summary = plain_text(summary_match.group(1))
        link = "https://www.anthropic.com" + link_match.group(1)
        try:
            published_at = parse_anthropic_date(plain_text(date_match.group(1)))
        except ValueError:
            continue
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
        raise RuntimeError("Aucun article exploitable dans la page officielle Anthropic.")

    latest = max(entries, key=lambda entry: entry["_date"])
    latest.pop("_date")
    latest.update({
        "source": feed["source"],
        "category": feed["category"],
        "icon": feed["icon"],
        "label": feed["label"],
        "takeaway": feed["takeaway"],
    })
    return latest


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
    articles = [
        read_anthropic_news(feed) if feed["type"] == "anthropic-html" else read_feed(feed)
        for feed in FEEDS
    ]
    articles.sort(key=lambda article: article["publishedAt"], reverse=True)
    payload = {
        "updatedAt": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "articles": articles,
    }
    OUTPUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Veille mise à jour : {len(articles)} articles dans {OUTPUT.name}.")


if __name__ == "__main__":
    main()
