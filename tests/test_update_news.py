import importlib.util
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "update-news.py"
SPEC = importlib.util.spec_from_file_location("update_news", SCRIPT)
update_news = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(update_news)


class UpdateNewsTests(unittest.TestCase):
    def test_plain_text_removes_markup_and_feed_boilerplate(self):
        result = update_news.plain_text(
            "<p>Détection de vulnérabilités.</p>"
            "<p>The post Détection appeared first on The GitHub Blog.</p>"
        )

        self.assertEqual(result, "Détection de vulnérabilités.")

    def test_feed_selects_latest_relevant_published_official_article(self):
        feed_xml = """<?xml version="1.0"?>
        <rss><channel>
          <item>
            <title>Nouvelle avancée sur les modèles</title>
            <link>https://openai.com/index/older/</link>
            <description><![CDATA[<p>Une nouvelle fonctionnalité pour les développeurs.</p>]]></description>
            <pubDate>Mon, 14 Dec 2026 00:00:00 +0000</pubDate>
          </item>
          <item>
            <title>Nouveauté produit</title>
            <link>https://openai.com/index/newer/</link>
            <description>Une nouvelle capacité de recherche.</description>
            <pubDate>Tue, 15 Dec 2026 00:00:00 +0000</pubDate>
          </item>
          <item>
            <title>Annonce publiée plus tard</title>
            <link>https://openai.com/index/future/</link>
            <description>Une annonce officielle programmé dans le futur.</description>
            <pubDate>Wed, 16 Dec 2026 12:00:00 +0000</pubDate>
          </item>
          <item>
            <title>Annonce externe</title>
            <link>https://example.com/unsafe/</link>
            <description>Un lien qui ne vient pas d'OpenAI.</description>
            <pubDate>Wed, 16 Dec 2026 00:00:00 +0000</pubDate>
          </item>
        </channel></rss>""".encode("utf-8")
        feed = update_news.FEEDS[0]

        with patch.object(update_news, "urlopen", return_value=BytesIO(feed_xml)):
            article = update_news.read_feed(
                feed,
                now=datetime(2026, 12, 16, 8, 59, tzinfo=timezone.utc),
            )

        self.assertEqual(article["title"], "Nouvelle avancée sur les modèles")
        self.assertEqual(article["url"], "https://openai.com/index/older/")
        self.assertNotIn("_date", article)

    def test_anthropic_html_selects_latest_official_article(self):
        news_html = """<html><body>
        <li class="bxgyUW_row" data-listing-row="older"><div>
          <a href="/news/older"><h3>Article Anthropic ancien</h3></a>
          <p>Une avancée de recherche sur les modèles Claude.</p>
          <time>Dec 14, 2026</time>
        </div></li>
        <li class="bxgyUW_row" data-listing-row="newer"><div>
          <a href="/news/newer"><h3>Article Anthropic récent</h3></a>
          <p>Une nouvelle capacité pour Claude.</p>
          <time>Dec 15, 2026</time>
        </div></li>
        </body></html>""".encode("utf-8")
        feed = update_news.FEEDS[1]

        with patch.object(update_news, "urlopen", return_value=BytesIO(news_html)):
            article = update_news.read_anthropic_news(
                feed,
                now=datetime(2026, 12, 16, 8, 59, tzinfo=timezone.utc),
            )

        self.assertEqual(article["title"], "Article Anthropic récent")
        self.assertEqual(article["url"], "https://www.anthropic.com/news/newer")
        self.assertNotIn("_date", article)


if __name__ == "__main__":
    unittest.main()
