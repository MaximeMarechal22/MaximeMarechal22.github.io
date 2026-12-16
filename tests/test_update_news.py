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
            <title>Vulnérabilité dans un logiciel</title>
            <link>https://www.cert.cyber.gouv.fr/avis/older/</link>
            <description><![CDATA[<p>Un avis officiel de sécurité.</p>]]></description>
            <pubDate>Mon, 14 Dec 2026 00:00:00 +0000</pubDate>
          </item>
          <item>
            <title>Agenda de la semaine</title>
            <link>https://www.cert.cyber.gouv.fr/actualite/newer/</link>
            <description>Rencontres et événements à venir.</description>
            <pubDate>Tue, 15 Dec 2026 00:00:00 +0000</pubDate>
          </item>
          <item>
            <title>Vulnérabilité publiée plus tard</title>
            <link>https://www.cert.cyber.gouv.fr/avis/future/</link>
            <description>Un avis officiel programmé dans le futur.</description>
            <pubDate>Wed, 16 Dec 2026 12:00:00 +0000</pubDate>
          </item>
          <item>
            <title>Vulnérabilité externe</title>
            <link>https://example.com/unsafe/</link>
            <description>Un lien qui ne vient pas du CERT-FR.</description>
            <pubDate>Wed, 16 Dec 2026 00:00:00 +0000</pubDate>
          </item>
        </channel></rss>""".encode("utf-8")
        feed = update_news.FEEDS[0]

        with patch.object(update_news, "urlopen", return_value=BytesIO(feed_xml)):
            article = update_news.read_feed(
                feed,
                now=datetime(2026, 12, 16, 8, 59, tzinfo=timezone.utc),
            )

        self.assertEqual(article["title"], "Vulnérabilité dans un logiciel")
        self.assertEqual(article["url"], "https://www.cert.cyber.gouv.fr/avis/older/")
        self.assertNotIn("_date", article)


if __name__ == "__main__":
    unittest.main()
