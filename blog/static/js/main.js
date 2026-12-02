(function () {
  // 1. Dark / Light Theme Toggle
  const root = document.documentElement;
  const toggleBtn = document.getElementById("theme-toggle");
  const savedTheme = localStorage.getItem("theme");
  const prefersDark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;

  function applyTheme(theme) {
    root.setAttribute("data-theme", theme);
    if (toggleBtn) {
      toggleBtn.textContent = theme === "dark" ? "☀️" : "🌙";
    }
  }

  applyTheme(savedTheme || (prefersDark ? "dark" : "light"));

  if (toggleBtn) {
    toggleBtn.addEventListener("click", function () {
      const next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      localStorage.setItem("theme", next);
      applyTheme(next);
    });
  }

  // 2. Homepage Language Filter
  const langFilter = document.getElementById("lang-filter");
  if (langFilter) {
    const buttons = langFilter.querySelectorAll(".pill");
    const cards = document.querySelectorAll("#posts-grid .post-card");
    buttons.forEach(function (btn) {
      btn.addEventListener("click", function () {
        buttons.forEach(function (b) { b.classList.remove("active"); });
        btn.classList.add("active");
        const filter = btn.getAttribute("data-filter");
        cards.forEach(function (card) {
          const match = filter === "all" || card.getAttribute("data-lang") === filter;
          card.classList.toggle("hidden-card", !match);
        });
      });
    });
  }

  // 3. Language Hub Category Filter
  const catFilter = document.getElementById("category-filter");
  if (catFilter) {
    const buttons = catFilter.querySelectorAll(".pill");
    const cards = document.querySelectorAll("#posts-grid .post-card");
    buttons.forEach(function (btn) {
      btn.addEventListener("click", function () {
        buttons.forEach(function (b) { b.classList.remove("active"); });
        btn.classList.add("active");
        const cat = btn.getAttribute("data-category");
        cards.forEach(function (card) {
          const match = cat === "all" || card.getAttribute("data-category") === cat;
          card.classList.toggle("hidden-card", !match);
        });
      });
    });
  }

  // 4. Copy Link Button
  document.querySelectorAll(".copy-link-btn").forEach(function (btn) {
    btn.addEventListener("click", function () {
      const url = btn.getAttribute("data-url") || window.location.href;
      if (navigator.clipboard) {
        navigator.clipboard.writeText(url).then(function () {
          const orig = btn.textContent;
          btn.textContent = "✓ Copied!";
          setTimeout(function () { btn.textContent = orig; }, 1800);
        });
      }
    });
  });

  // 5. Client-Side Instant Search
  const searchInput = document.getElementById("global-search");
  const searchDropdown = document.getElementById("search-results");
  let searchIndex = null;

  async function loadSearchIndex() {
    if (searchIndex !== null) return searchIndex;
    try {
      const prefix = window.BLOG_ROOT_PREFIX || "";
      const res = await fetch(prefix + "search-index.json");
      searchIndex = await res.json();
    } catch (e) {
      searchIndex = [];
    }
    return searchIndex;
  }

  if (searchInput && searchDropdown) {
    searchInput.addEventListener("input", async function () {
      const q = searchInput.value.trim().toLowerCase();
      if (q.length < 2) {
        searchDropdown.classList.add("hidden");
        searchDropdown.innerHTML = "";
        return;
      }

      const items = await loadSearchIndex();
      const prefix = window.BLOG_ROOT_PREFIX || "";
      const matches = items.filter(function (item) {
        const haystack = (item.title + " " + item.description + " " + (item.tags || []).join(" ") + " " + item.category).toLowerCase();
        return haystack.includes(q);
      }).slice(0, 6);

      if (matches.length === 0) {
        searchDropdown.innerHTML = '<div class="search-item"><div class="search-item-meta">No results found.</div></div>';
      } else {
        searchDropdown.innerHTML = matches.map(function (m) {
          return (
            '<a class="search-item" href="' + prefix + m.url + '">' +
            '<div class="search-item-title">' + m.title + '</div>' +
            '<div class="search-item-meta">' + m.lang.toUpperCase() + ' • ' + m.category + ' • ' + m.date + '</div>' +
            '</a>'
          );
        }).join("");
      }
      searchDropdown.classList.remove("hidden");
    });

    document.addEventListener("click", function (e) {
      if (!searchInput.contains(e.target) && !searchDropdown.contains(e.target)) {
        searchDropdown.classList.add("hidden");
      }
    });
  }
})();
