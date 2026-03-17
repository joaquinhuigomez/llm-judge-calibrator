const state = {
  config: null,
  items: [],
  currentIndex: 0,
  filter: "all",
  currentItem: null,
  selectedLabel: null,
};

const els = {
  title: document.getElementById("project-title"),
  stats: document.getElementById("project-stats"),
  itemList: document.getElementById("item-list"),
  itemPosition: document.getElementById("item-position"),
  itemId: document.getElementById("item-id"),
  saveState: document.getElementById("save-state"),
  suggestedLabel: document.getElementById("suggested-label"),
  suggestedReason: document.getElementById("suggested-reason"),
  contentSections: document.getElementById("content-sections"),
  choiceButtons: document.getElementById("choice-buttons"),
  reviewReason: document.getElementById("review-reason"),
  saveItem: document.getElementById("save-item"),
  saveNext: document.getElementById("save-next"),
  clearReview: document.getElementById("clear-review"),
  prevItem: document.getElementById("prev-item"),
  nextItem: document.getElementById("next-item"),
  filterAll: document.getElementById("filter-all"),
  filterUnreviewed: document.getElementById("filter-unreviewed"),
  jumpNext: document.getElementById("jump-next"),
};

async function fetchJSON(url, options = {}) {
  const response = await fetch(url, options);
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }
  return response.json();
}

async function init() {
  const [{ config, stats }, { items }] = await Promise.all([
    fetchJSON("/api/project"),
    fetchJSON("/api/items"),
  ]);

  state.config = config;
  state.items = items;

  els.title.textContent = config.title;
  renderChoiceButtons();
  updateStats(stats);
  renderItemList();
  await loadItem(0);
  bindEvents();
}

function bindEvents() {
  els.saveItem.addEventListener("click", () => saveCurrent(false));
  els.saveNext.addEventListener("click", () => saveCurrent(true));
  els.clearReview.addEventListener("click", clearCurrentReview);
  els.prevItem.addEventListener("click", () => navigate(-1));
  els.nextItem.addEventListener("click", () => navigate(1));
  els.filterAll.addEventListener("click", () => setFilter("all"));
  els.filterUnreviewed.addEventListener("click", () => setFilter("unreviewed"));
  els.jumpNext.addEventListener("click", jumpToNextUnreviewed);

  window.addEventListener("keydown", (event) => {
    if (event.metaKey || event.ctrlKey) {
      if (event.key.toLowerCase() === "s") {
        event.preventDefault();
        saveCurrent(false);
      }
      return;
    }

    const lowered = event.key.toLowerCase();
    const choice = state.config.choices.find((item) => item.shortcut === lowered);
    if (choice) {
      state.selectedLabel = choice.value;
      updateChoiceButtons();
    }
  });
}

function setFilter(filter) {
  state.filter = filter;
  els.filterAll.classList.toggle("active", filter === "all");
  els.filterUnreviewed.classList.toggle("active", filter === "unreviewed");
  renderItemList();
}

function filteredItems() {
  if (state.filter === "unreviewed") {
    return state.items.filter((item) => !item.review_label);
  }
  return state.items;
}

function renderItemList() {
  const items = filteredItems();
  els.itemList.innerHTML = "";
  for (const item of items) {
    const card = document.createElement("button");
    card.className = "item-card";
    if (item.index === state.currentIndex) {
      card.classList.add("active");
    }
    card.innerHTML = `
      <div class="item-id">${item.id}</div>
      <div class="item-preview">${escapeHtml(item.prompt_preview || "")}</div>
      <div class="badge-row">
        ${item.review_label ? `<span class="badge reviewed">reviewed: ${item.review_label}</span>` : ""}
        ${item.suggested_label ? `<span class="badge">suggested: ${item.suggested_label}</span>` : ""}
      </div>
    `;
    card.addEventListener("click", () => loadItem(item.index));
    els.itemList.appendChild(card);
  }
}

function renderChoiceButtons() {
  els.choiceButtons.innerHTML = "";
  for (const choice of state.config.choices) {
    const button = document.createElement("button");
    button.className = "primary";
    button.dataset.value = choice.value;
    button.textContent = `${choice.label} (${choice.shortcut.toUpperCase()})`;
    button.addEventListener("click", () => {
      state.selectedLabel = choice.value;
      updateChoiceButtons();
    });
    els.choiceButtons.appendChild(button);
  }
}

function updateChoiceButtons() {
  for (const button of els.choiceButtons.querySelectorAll("button")) {
    button.classList.toggle("active", button.dataset.value === state.selectedLabel);
  }
}

async function loadItem(index) {
  const { item } = await fetchJSON(`/api/item?index=${index}`);
  state.currentIndex = index;
  state.currentItem = item;
  state.selectedLabel = item[state.config.review_label_field] || null;
  els.reviewReason.value = item[state.config.review_reason_field] || "";
  els.itemPosition.textContent = `Item ${index + 1} of ${item._total}`;
  els.itemId.textContent = item[state.config.id_field];
  els.suggestedLabel.textContent = item[state.config.suggested_label_field] || "—";
  els.suggestedReason.textContent = item[state.config.suggested_reason_field] || "—";
  updateChoiceButtons();
  renderSections(item);
  renderItemList();
}

function renderSections(item) {
  const metadataField = state.config.metadata_field || "metadata";
  els.contentSections.innerHTML = "";

  for (const section of state.config.sections) {
    const value = item[section.field];
    if (value === undefined || value === null || value === "") {
      continue;
    }
    const card = document.createElement("section");
    card.className = "section-card";
    const heading = document.createElement("h3");
    heading.textContent = section.label;
    card.appendChild(heading);

    if (section.kind === "link") {
      const anchor = document.createElement("a");
      anchor.href = value;
      anchor.textContent = value;
      anchor.target = "_blank";
      card.appendChild(anchor);
    } else {
      const pre = document.createElement("pre");
      pre.textContent = typeof value === "string" ? value : JSON.stringify(value, null, 2);
      card.appendChild(pre);
    }
    els.contentSections.appendChild(card);
  }

  if (item[metadataField]) {
    const card = document.createElement("section");
    card.className = "section-card";
    card.innerHTML = `<h3>Metadata</h3><pre>${escapeHtml(JSON.stringify(item[metadataField], null, 2))}</pre>`;
    els.contentSections.appendChild(card);
  }
}

async function saveCurrent(andNext) {
  if (!state.currentItem) return;
  els.saveState.textContent = "Saving…";

  const payload = {
    id: state.currentItem[state.config.id_field],
    review_label: state.selectedLabel,
    review_reason: els.reviewReason.value.trim() || null,
  };

  const { stats } = await fetchJSON("/api/review", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  const summary = state.items.find((item) => item.index === state.currentIndex);
  if (summary) {
    summary.review_label = state.selectedLabel;
  }
  updateStats(stats);
  renderItemList();
  els.saveState.textContent = "Saved";

  if (andNext) {
    navigate(1);
  }
}

async function clearCurrentReview() {
  if (!state.currentItem) return;
  const { stats } = await fetchJSON("/api/clear", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ id: state.currentItem[state.config.id_field] }),
  });
  const summary = state.items.find((item) => item.index === state.currentIndex);
  if (summary) {
    summary.review_label = null;
  }
  state.selectedLabel = null;
  els.reviewReason.value = "";
  updateChoiceButtons();
  updateStats(stats);
  renderItemList();
  els.saveState.textContent = "Cleared";
}

function navigate(delta) {
  const nextIndex = Math.max(0, Math.min(state.items.length - 1, state.currentIndex + delta));
  if (nextIndex !== state.currentIndex) {
    loadItem(nextIndex);
  }
}

async function jumpToNextUnreviewed() {
  const { index } = await fetchJSON(`/api/next-unreviewed?current=${state.currentIndex}`);
  if (index !== null && index !== undefined) {
    loadItem(index);
  }
}

function updateStats(stats) {
  els.stats.textContent = `${stats.reviewed} reviewed / ${stats.total} total`;
}

function escapeHtml(text) {
  return String(text)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

init().catch((error) => {
  console.error(error);
  els.saveState.textContent = "Failed to load";
});
