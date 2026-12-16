const menuButton = document.querySelector(".menu-toggle");
const navigation = document.querySelector(".navigation");

if (menuButton && navigation) {
  menuButton.addEventListener("click", () => {
    const isOpen = menuButton.getAttribute("aria-expanded") === "true";
    menuButton.setAttribute("aria-expanded", String(!isOpen));
    navigation.classList.toggle("is-open", !isOpen);
  });

  navigation.addEventListener("click", (event) => {
    if (event.target instanceof HTMLAnchorElement && window.matchMedia("(max-width: 680px)").matches) {
      menuButton.setAttribute("aria-expanded", "false");
      navigation.classList.remove("is-open");
    }
  });
}

const filterButtons = document.querySelectorAll(".filter-button");
const projectCards = document.querySelectorAll(".project-card");

filterButtons.forEach((button) => {
  button.addEventListener("click", () => {
    const filter = button.dataset.filter;

    filterButtons.forEach((filterButton) => {
      const isActive = filterButton === button;
      filterButton.classList.toggle("is-active", isActive);
      filterButton.setAttribute("aria-pressed", String(isActive));
    });

    projectCards.forEach((card) => {
      card.hidden = filter !== "all" && card.dataset.category !== filter;
    });
  });
});

const year = document.querySelector("#current-year");
if (year) {
  year.textContent = String(new Date().getFullYear());
}

const watchGrid = document.querySelector("#watch-grid");
const watchError = document.querySelector("#watch-error");
const watchUpdatedDate = document.querySelector("#watch-updated-date");
const allowedWatchHosts = new Set([
  "cert.cyber.gouv.fr",
  "www.cert.cyber.gouv.fr",
  "blog.github.com",
  "github.blog",
  "www.cnil.fr",
  "cnil.fr",
]);

function createWatchCard(article) {
  const articleUrl = new URL(article.url);
  const publishedAt = new Date(article.publishedAt);
  const requiredText = ["category", "icon", "source", "label", "title", "summary", "takeaway"];

  if (
    articleUrl.protocol !== "https:" ||
    !allowedWatchHosts.has(articleUrl.hostname) ||
    Number.isNaN(publishedAt.getTime()) ||
    requiredText.some((key) => typeof article[key] !== "string" || !article[key].trim())
  ) {
    throw new Error("Un article de veille contient des données invalides.");
  }

  const card = document.createElement("article");
  card.className = "watch-card";

  const top = document.createElement("div");
  top.className = "watch-card-top";

  const topic = document.createElement("span");
  topic.className = "watch-topic";
  const icon = document.createElement("span");
  icon.className = "watch-topic-icon";
  icon.setAttribute("aria-hidden", "true");
  icon.textContent = article.icon;
  topic.append(icon, document.createTextNode(` ${article.category}`));

  const date = document.createElement("time");
  date.dateTime = publishedAt.toISOString();
  date.textContent = new Intl.DateTimeFormat("fr-FR", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  }).format(publishedAt).replace(".", "").toUpperCase();
  top.append(topic, date);

  const source = document.createElement("p");
  source.className = "watch-source";
  source.textContent = article.label;

  const title = document.createElement("h3");
  title.textContent = article.title;

  const summary = document.createElement("p");
  summary.textContent = article.summary;

  const takeaway = document.createElement("div");
  takeaway.className = "watch-takeaway";
  const takeawayLabel = document.createElement("b");
  takeawayLabel.textContent = "À retenir";
  const takeawayText = document.createElement("span");
  takeawayText.textContent = article.takeaway;
  takeaway.append(takeawayLabel, takeawayText);

  const link = document.createElement("a");
  link.href = articleUrl.href;
  link.target = "_blank";
  link.rel = "noreferrer";
  link.append(document.createTextNode(`Lire l’article chez ${article.source} `));
  const arrow = document.createElement("span");
  arrow.setAttribute("aria-hidden", "true");
  arrow.textContent = "↗";
  link.append(arrow);

  card.append(top, source, title, summary, takeaway, link);
  return card;
}

async function loadWatch() {
  if (!watchGrid || !watchError || !watchUpdatedDate) return;

  try {
    const response = await fetch("./news.json", { cache: "no-store" });
    if (!response.ok) {
      throw new Error(`Le flux de veille répond avec le statut ${response.status}.`);
    }

    const news = await response.json();
    const updatedAt = new Date(news.updatedAt);
    if (!Array.isArray(news.articles) || news.articles.length === 0 || Number.isNaN(updatedAt.getTime())) {
      throw new Error("Le flux de veille ne contient aucune édition exploitable.");
    }

    const cards = news.articles.map(createWatchCard);
    watchGrid.replaceChildren(...cards);
    watchUpdatedDate.dateTime = updatedAt.toISOString();
    watchUpdatedDate.textContent = new Intl.DateTimeFormat("fr-FR", {
      day: "2-digit",
      month: "short",
      year: "numeric",
    }).format(updatedAt).replace(".", "").toUpperCase();

    if (Date.now() - updatedAt.getTime() > 36 * 60 * 60 * 1000) {
      watchError.textContent = "La dernière édition date de plus de 36 heures : la mise à jour quotidienne est en retard.";
      watchError.hidden = false;
    }
  } catch (error) {
    console.error("Impossible de charger la veille informatique.", error);
    watchGrid.replaceChildren();
    watchError.textContent = "La veille est momentanément indisponible. Réessaie plus tard.";
    watchError.hidden = false;
  } finally {
    watchGrid.setAttribute("aria-busy", "false");
  }
}

loadWatch();
