/**
 * Purpose & Role: Shared Daily Brew storefront shell injector and data-driven page
 * renderer. Fetches product JSONs from /api/products (fallback /data/products/*.json),
 * populates shared navigation/cart/chat/footer, and renders Home, Shop, Product,
 * Cart, Checkout, Auth, and Contact views without hardcoding product details.
 */

import { renderPackSVG, escapeHtml } from "./packs.js";
import { initOfferBanner } from "./banner.js";
import { initCart, addToCart, getCartDetails, clearCart } from "./cart.js";
import { initChat, openChatWithPrompt } from "./chat.js";
import { getCurrentUser, initAuthPage, syncAccountLinkLabel } from "./auth.js";

let cachedProducts = [];

function injectSharedChrome(pageName) {
  const isHome = pageName === "home";
  const topSlot = document.getElementById("appChromeTop");
  const bottomSlot = document.getElementById("appChromeBottom");

  const navLink = (href, label, key) =>
    `<a href="${href}" ${pageName === key ? 'aria-current="page"' : ""}>${label}</a>`;

  if (topSlot) {
    topSlot.innerHTML = `
      <div id="offerBanner" class="offer-banner" hidden role="region" aria-label="Special Offer">
        <div class="container offer-banner__inner">
          <div class="offer-banner__text">
            <span data-banner-text></span>
            <span class="offer-banner__code" data-banner-code hidden></span>
          </div>
          <button type="button" class="offer-banner__close" data-banner-close aria-label="Dismiss offer banner">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M18 6L6 18M6 6l12 12"/></svg>
          </button>
        </div>
      </div>

      <header id="siteNav" class="site-nav ${isHome ? "site-nav--hero-top" : "site-nav--solid"}">
        <div class="container site-nav__inner">
          <a href="/" class="site-nav__brand">DAILY BREW</a>

          <nav class="site-nav__links" aria-label="Primary Navigation">
            ${navLink("/", "Home", "home")}
            ${navLink("/shop", "Shop", "shop")}
            ${navLink("/brew-guide", "Brew Guide", "brew-guide")}
            ${navLink("/about", "About", "about")}
            ${navLink("/contact", "Contact", "contact")}
          </nav>

          <div class="site-nav__actions">
            <button type="button" id="openSearchBtn" class="icon-btn" aria-label="Search coffees">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>
            </button>

            <button type="button" id="openCartBtn" class="icon-btn" aria-label="Open cart drawer">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" aria-hidden="true"><path d="M6 7h12l-1 13H7L6 7z"/><path d="M9 7a3 3 0 0 1 6 0"/></svg>
              <span id="cartCountBadge" class="nav-badge">0</span>
            </button>

            <a href="/auth" id="navAccountLink" class="icon-btn" aria-label="Account sign in">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" aria-hidden="true"><circle cx="12" cy="8" r="4"/><path d="M4 20c1.8-3.8 5-5.5 8-5.5s6.2 1.7 8 5.5"/></svg>
            </a>

            <button type="button" id="openMobileMenuBtn" class="icon-btn site-nav__hamburger" aria-label="Open menu" aria-expanded="false" aria-controls="mobileMenu">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M3 6h18M3 12h18M3 18h18"/></svg>
            </button>
          </div>
        </div>
      </header>

      <div id="mobileMenu" class="mobile-menu" aria-hidden="true" role="dialog" aria-modal="true" aria-label="Mobile Navigation">
        <div class="mobile-menu__head">
          <span class="site-nav__brand">DAILY BREW</span>
          <button type="button" id="closeMobileMenuBtn" class="icon-btn" aria-label="Close menu">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M18 6L6 18M6 6l12 12"/></svg>
          </button>
        </div>
        <nav class="mobile-menu__links" aria-label="Mobile links">
          <a href="/">Home</a>
          <a href="/shop">Shop Coffees</a>
          <a href="/brew-guide">Brew Guide</a>
          <a href="/about">Our Story</a>
          <a href="/contact">Contact Support</a>
          <a href="/cart">View Bag</a>
          <a href="/auth">Account / Sign In</a>
        </nav>
        <p style="font-size: var(--text-xs); color: rgba(250,244,235,0.72);">Small-batch cold brew, beans, and instant blends crafted across India.</p>
      </div>

      <div id="searchOverlay" class="search-overlay" aria-hidden="true" role="dialog" aria-modal="true" aria-label="Search Daily Brew products">
        <div class="search-box">
          <div class="search-box__bar">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>
            <input id="globalSearchInput" type="search" placeholder="Search cold brew, beans, hazelnut, instant..." autocomplete="off" />
            <button type="button" id="closeSearchBtn" class="icon-btn" aria-label="Close search">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M18 6L6 18M6 6l12 12"/></svg>
            </button>
          </div>
          <div id="globalSearchResults" class="search-box__results"></div>
        </div>
      </div>

      <div id="cartBackdrop" class="drawer-backdrop" aria-hidden="true" role="dialog" aria-modal="true" aria-label="Shopping Bag">
        <aside class="cart-drawer">
          <div class="cart-drawer__head">
            <h2 style="font-size: 1.35rem;">Your Brew Bag</h2>
            <button type="button" class="icon-btn" data-cart-close aria-label="Close cart drawer">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M18 6L6 18M6 6l12 12"/></svg>
            </button>
          </div>
          <div class="cart-progress">
            <div id="cartProgressText">Add ₹499 of coffee for free delivery.</div>
            <div class="cart-progress__bar"><div id="cartProgressFill" class="cart-progress__fill" style="width:0%"></div></div>
          </div>
          <div id="cartDrawerItems" class="cart-drawer__items"></div>
          <div class="cart-drawer__foot">
            <div class="cart-totals-row">
              <span>Subtotal</span>
              <strong id="cartDrawerSubtotal" style="font-family:var(--font-mono);">₹0</strong>
            </div>
            <a id="cartDrawerCheckout" href="/checkout" class="btn btn-primary" style="width:100%;">Proceed to Checkout</a>
            <a href="/cart" class="btn btn-outline" style="width:100%;">Open Full Cart Page</a>
          </div>
        </aside>
      </div>
    `;
  }

  if (bottomSlot) {
    bottomSlot.innerHTML = `
      <footer class="site-footer">
        <div class="container">
          <div class="site-footer__top">
            <div>
              <p class="eyebrow" style="color: #E4A666; margin-bottom: 10px;">Slow-Steeped Coffee Rituals</p>
              <h2 style="color: var(--bg-cream); font-size: clamp(1.6rem, 3vw, 2.2rem); margin-bottom: 12px;">Crafted daily in chilled batches.</h2>
              <p style="font-size: var(--text-sm); color: rgba(250,244,235,0.78); max-width: 40ch; margin-bottom: 18px;">
                Zero-preservative cold brew, fresh Arabica beans, and instant blends delivered cold-chain across Indian metros.
              </p>
              <form id="footerNewsletterForm" style="display:flex; gap:8px; flex-wrap:wrap; max-width:420px;">
                <label for="footerNewsEmail" class="sr-only">Email for roast drops</label>
                <input id="footerNewsEmail" type="email" required placeholder="you@example.com" style="flex:1; min-width:190px; min-height:44px; padding:0 14px; border-radius:var(--radius-pill); border:1px solid rgba(250,244,235,0.28); background:rgba(250,244,235,0.08); color:var(--bg-cream);" />
                <button type="submit" class="btn btn-primary">Join List</button>
              </form>
              <p id="footerNewsStatus" style="font-size:var(--text-xs); color:#E4A666; margin-top:8px;"></p>
            </div>

            <div class="site-footer__cols">
              <div>
                <h4>Coffees</h4>
                <ul>
                  <li><a href="/shop?category=Cold%20Brew">Cold Brew Packs</a></li>
                  <li><a href="/shop?category=Coffee%20Beans">Whole Beans</a></li>
                  <li><a href="/shop?category=Instant%20Coffee">Instant Jars</a></li>
                  <li><a href="/product?product=classic-cold-brew">Classic Cold Brew</a></li>
                </ul>
              </div>
              <div>
                <h4>Ritual</h4>
                <ul>
                  <li><a href="/brew-guide">Brew Guide</a></li>
                  <li><a href="/about">About Us</a></li>
                  <li><a href="/contact">Support & FAQ</a></li>
                  <li><a href="/cart">Your Bag</a></li>
                </ul>
              </div>
              <div>
                <h4>Connect</h4>
                <ul>
                  <li><a href="/auth">Customer Sign In</a></li>
                  <li><a href="mailto:support@dailybrew.example">support@dailybrew.example</a></li>
                  <li><a href="/shop" aria-label="Daily Brew Instagram demo link">Instagram @dailybrew</a></li>
                  <li><a href="/shop" aria-label="Daily Brew YouTube demo link">YouTube Brews</a></li>
                </ul>
              </div>
            </div>
          </div>

          <div class="footer-wordmark" id="footerWordmark" aria-hidden="true">DAILY BREW</div>

          <div class="site-footer__bottom">
            <span>© 2026 Daily Brew Demo Storefront (Fictional D2C Coffee Brand).</span>
            <span>Free delivery above ₹499 · Demo checkout only</span>
          </div>
        </div>
      </footer>

      <div class="chat-anchor">
        <div id="chatPanel" class="chat-panel" role="dialog" aria-label="Brew Buddy AI Assistant">
          <div class="chat-panel__head">
            <div>
              <strong style="display:block; font-size:0.95rem;">Brew Buddy</strong>
              <span style="font-size:0.72rem; opacity:0.8;">Daily Brew AI Barista</span>
            </div>
            <div class="chat-mode-toggle" role="group" aria-label="Chatbot Engine Mode">
              <button type="button" data-mode="improved" class="is-active" aria-pressed="true">Improved</button>
              <button type="button" data-mode="baseline" aria-pressed="false">Baseline</button>
            </div>
            <div style="display:flex; align-items:center; gap:4px;">
              <button type="button" id="chatExpandBtn" class="icon-btn" style="min-width:34px; min-height:34px; color:var(--bg-cream);" aria-label="Expand chat window" aria-pressed="false" title="Expand / Minimize">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M15 3h6v6M9 21H3v-6M21 3l-7 7M3 21l7-7"/></svg>
              </button>
              <button type="button" id="chatCloseBtn" class="icon-btn" style="min-width:34px; min-height:34px; color:var(--bg-cream);" aria-label="Close chat">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M18 6L6 18M6 6l12 12"/></svg>
              </button>
            </div>
          </div>
          <div id="chatMessages" class="chat-panel__messages" aria-live="polite"></div>
          <form id="chatForm" class="chat-panel__form">
            <label for="chatInput" class="sr-only">Ask Brew Buddy a question</label>
            <input id="chatInput" type="text" placeholder="Ask about cold brew, ratios, shipping..." autocomplete="off" />
            <button type="submit" class="btn btn-primary" style="padding: 0 16px;">Send</button>
          </form>
        </div>

        <button type="button" id="chatFab" class="chat-fab" aria-expanded="false" aria-controls="chatPanel" aria-label="Ask Brew Buddy AI">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M21 15a4 4 0 0 1-4 4H8l-5 3V7a4 4 0 0 1 4-4h10a4 4 0 0 1 4 4z"/></svg>
          <span>Brew Buddy</span>
        </button>
      </div>

      <div id="cursorRing" class="cursor-ring" aria-hidden="true"></div>
    `;
  }
}

function wireNavigationControls(products) {
  const mobileMenu = document.getElementById("mobileMenu");
  const openMenuBtn = document.getElementById("openMobileMenuBtn");
  const closeMenuBtn = document.getElementById("closeMobileMenuBtn");

  if (openMenuBtn && mobileMenu) {
    const toggleMenu = (open) => {
      mobileMenu.classList.toggle("is-open", open);
      mobileMenu.setAttribute("aria-hidden", String(!open));
      openMenuBtn.setAttribute("aria-expanded", String(open));
      if (open && closeMenuBtn) closeMenuBtn.focus();
    };
    openMenuBtn.addEventListener("click", () => toggleMenu(true));
    if (closeMenuBtn) closeMenuBtn.addEventListener("click", () => toggleMenu(false));
    mobileMenu.querySelectorAll("a").forEach((a) => {
      a.addEventListener("click", () => toggleMenu(false));
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && mobileMenu.classList.contains("is-open")) {
        toggleMenu(false);
      }
    });
  }

  const searchOverlay = document.getElementById("searchOverlay");
  const openSearchBtn = document.getElementById("openSearchBtn");
  const closeSearchBtn = document.getElementById("closeSearchBtn");
  const searchInput = document.getElementById("globalSearchInput");
  const searchResults = document.getElementById("globalSearchResults");

  function renderSearchList(query) {
    if (!searchResults) return;
    const q = (query || "").trim().toLowerCase();
    const matches = q
      ? products.filter(
          (p) =>
            p.name.toLowerCase().includes(q) ||
            p.category.toLowerCase().includes(q) ||
            (p.tagline || "").toLowerCase().includes(q)
        )
      : products.slice(0, 4);

    if (!matches.length) {
      searchResults.innerHTML = `<p style="padding:16px; color:var(--muted-mocha); font-size:var(--text-sm);">No coffees match "${escapeHtml(query)}".</p>`;
      return;
    }

    searchResults.innerHTML = matches
      .map(
        (p) => `
      <a href="/product?product=${encodeURIComponent(p.id)}" class="search-result-row">
        <div>
          <strong style="display:block; font-size:0.94rem;">${escapeHtml(p.name)}</strong>
          <span style="font-size:0.78rem; color:var(--muted-mocha);">${escapeHtml(p.category)} · ${escapeHtml(p.subtitle || "")}</span>
        </div>
        <span style="font-family:var(--font-mono); font-weight:600;">₹${p.price}</span>
      </a>
    `
      )
      .join("");
  }

  if (openSearchBtn && searchOverlay) {
    const toggleSearch = (open) => {
      searchOverlay.classList.toggle("is-open", open);
      searchOverlay.setAttribute("aria-hidden", String(!open));
      if (open) {
        renderSearchList("");
        if (searchInput) searchInput.focus();
      }
    };
    openSearchBtn.addEventListener("click", () => toggleSearch(true));
    if (closeSearchBtn) closeSearchBtn.addEventListener("click", () => toggleSearch(false));
    searchOverlay.addEventListener("click", (e) => {
      if (e.target === searchOverlay) toggleSearch(false);
    });
    if (searchInput) {
      searchInput.addEventListener("input", (e) => renderSearchList(e.target.value));
    }
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && searchOverlay.classList.contains("is-open")) {
        toggleSearch(false);
      }
    });
  }

  const newsForm = document.getElementById("footerNewsletterForm");
  const newsStatus = document.getElementById("footerNewsStatus");
  if (newsForm && newsStatus) {
    newsForm.addEventListener("submit", (e) => {
      e.preventDefault();
      newsStatus.textContent = "Subscribed to Daily Brew small-batch roast alerts (demo).";
      newsForm.reset();
    });
  }
}

async function fetchAllProducts() {
  try {
    const res = await fetch("/api/products");
    if (res.ok) {
      const list = await res.json();
      if (Array.isArray(list) && list.length) return list;
    }
  } catch {
    // Fallback to static JSON loading if API route is unavailable
  }

  const idxRes = await fetch("/data/products/index.json");
  const ids = await idxRes.json();
  const loaded = await Promise.all(
    ids.map(async (id) => {
      const r = await fetch(`/data/products/${encodeURIComponent(id)}.json`);
      return r.json();
    })
  );
  return loaded;
}

function calcDiscountInfo(product) {
  const price = Number(product.price || 0);
  const mrp = Number(product.mrp || price);
  const save = Math.max(0, mrp - price);
  const pct = mrp > 0 && save > 0 ? Math.round((save / mrp) * 100) : 0;
  return { price, mrp, save, pct };
}

function buildProductCardHTML(product) {
  const { price, mrp, pct } = calcDiscountInfo(product);
  const outlineLabel = escapeHtml((product.shortName || product.name).split(" ").slice(0, 2).join(" "));
  return `
    <article class="shop-card" data-tilt-card style="--product-accent: ${escapeHtml(product.accent || "#C8793A")};">
      <a href="/product?product=${encodeURIComponent(product.id)}" class="pack-stage" aria-label="View ${escapeHtml(product.name)}">
        <span class="pack-outline-title" aria-hidden="true">${outlineLabel}</span>
        ${renderPackSVG(product)}
      </a>
      <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; font-size:var(--text-xs); color:var(--muted-mocha);">
        <span style="font-family:var(--font-mono); text-transform:uppercase;">${escapeHtml(product.category)}</span>
        <span>★ ${Number(product.rating || 4.8).toFixed(1)}</span>
      </div>
      <h3 style="font-size:1.28rem; line-height:1.18;">
        <a href="/product?product=${encodeURIComponent(product.id)}">${escapeHtml(product.name)}</a>
      </h3>
      <p style="font-size:var(--text-sm); color:var(--muted-mocha); flex:1;">${escapeHtml(product.tagline || "")}</p>
      <div style="display:flex; align-items:baseline; justify-content:space-between; gap:8px; margin-top:4px;">
        <div style="display:flex; align-items:baseline; gap:8px;">
          <strong style="font-family:var(--font-display); font-size:1.45rem;">₹${price}</strong>
          ${mrp > price ? `<span style="text-decoration:line-through; color:var(--muted-mocha); font-size:0.85rem;">₹${mrp}</span>` : ""}
        </div>
        ${pct > 0 ? `<span class="product-save">${pct}% OFF</span>` : ""}
      </div>
      <button type="button" class="btn btn-dark shop-card__quick-add" data-quick-add="${escapeHtml(product.id)}">Quick Add to Bag</button>
    </article>
  `;
}

function wireQuickAddButtons(container) {
  if (!container) return;
  container.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-quick-add]");
    if (!btn) return;
    const id = btn.getAttribute("data-quick-add");
    const card = btn.closest(".shop-card");
    addToCart(id, 1, card || btn);
    const prev = btn.textContent;
    btn.textContent = "Added to Bag ✓";
    window.setTimeout(() => {
      btn.textContent = prev;
    }, 1100);
  });
}

function renderHomePage(products) {
  const heroBottleHost = document.getElementById("heroFloatBottle");
  const featuredHost = document.getElementById("featuredGrid");
  const bestHost = document.getElementById("bestSellersGrid");
  const reviewsHost = document.getElementById("homeReviewsStrip");
  const homeNews = document.getElementById("homeNewsletterForm");
  const homeNewsOut = document.getElementById("homeNewsletterMsg");

  if (heroBottleHost && products[0]) {
    heroBottleHost.innerHTML = renderPackSVG(products[0]);
  }
  if (featuredHost) {
    const featured = products.filter((p) => p.featured).slice(0, 3);
    featuredHost.innerHTML = featured.map(buildProductCardHTML).join("");
    wireQuickAddButtons(featuredHost);
  }
  if (bestHost) {
    const best = products.filter((p) => p.bestSeller).slice(0, 3);
    bestHost.innerHTML = best.map(buildProductCardHTML).join("");
    wireQuickAddButtons(bestHost);
  }
  if (reviewsHost) {
    const picks = products
      .filter((p) => Array.isArray(p.reviews) && p.reviews.length)
      .slice(0, 3)
      .map((p) => ({ product: p, review: p.reviews[0] }));
    reviewsHost.innerHTML = picks
      .map(
        ({ product, review }) => `
      <article class="surface-card" data-reveal>
        <div style="color:var(--caramel); font-weight:700; margin-bottom:6px;">★★★★★</div>
        <h3 style="font-size:1.2rem; margin-bottom:6px;">"${escapeHtml(review.title)}"</h3>
        <p style="font-size:var(--text-sm); color:var(--muted-mocha); margin-bottom:12px;">${escapeHtml(review.text)}</p>
        <div style="font-size:var(--text-xs); font-family:var(--font-mono);">${escapeHtml(review.author)} · ${escapeHtml(product.shortName || product.name)}</div>
      </article>
    `
      )
      .join("");
  }
  if (homeNews && homeNewsOut) {
    homeNews.addEventListener("submit", (e) => {
      e.preventDefault();
      homeNewsOut.textContent = "Welcome to Daily Brew First Pour notes (demo sign-up complete).";
      homeNews.reset();
    });
  }
}

function renderShopPage(products) {
  const grid = document.getElementById("shopEditorialGrid");
  const chipsHost = document.getElementById("shopCategoryChips");
  const sortSelect = document.getElementById("shopSortSelect");
  if (!grid || !chipsHost) return;

  const params = new URLSearchParams(window.location.search);
  let activeCategory = params.get("category") || "All";
  let sortBy = "featured";

  const categories = ["All", "Cold Brew", "Coffee Beans", "Instant Coffee"];

  function draw() {
    chipsHost.innerHTML = categories
      .map(
        (cat) => `
      <button type="button" class="filter-chip ${activeCategory === cat ? "is-active" : ""}" data-cat="${escapeHtml(cat)}">
        ${escapeHtml(cat)}
      </button>
    `
      )
      .join("");

    let list = activeCategory === "All"
      ? [...products]
      : products.filter((p) => p.category === activeCategory);

    if (sortBy === "price-asc") list.sort((a, b) => a.price - b.price);
    if (sortBy === "price-desc") list.sort((a, b) => b.price - a.price);

    grid.innerHTML = list.map(buildProductCardHTML).join("");
    document.dispatchEvent(new CustomEvent("db:shop-rendered"));
  }

  chipsHost.addEventListener("click", (e) => {
    const chip = e.target.closest("[data-cat]");
    if (!chip) return;
    activeCategory = chip.getAttribute("data-cat") || "All";
    draw();
  });

  if (sortSelect) {
    sortSelect.addEventListener("change", (e) => {
      sortBy = e.target.value;
      draw();
    });
  }

  wireQuickAddButtons(grid);
  draw();
}

function renderProductPage(products) {
  const host = document.getElementById("productDetailHost");
  if (!host) return;

  const params = new URLSearchParams(window.location.search);
  const reqId = params.get("product") || "classic-cold-brew";
  const product = products.find((p) => p.id === reqId);

  if (!product) {
    host.innerHTML = `
      <div class="surface-card" style="text-align:center; padding:48px 24px; margin-block:32px;">
        <h1 style="font-size:2rem; margin-bottom:12px;">Coffee Not Found</h1>
        <p style="color:var(--muted-mocha); margin-bottom:20px;">We could not find "${escapeHtml(reqId)}" in Daily Brew's current catalog.</p>
        <a href="/shop" class="btn btn-primary">Browse All Coffees</a>
      </div>
    `;
    return;
  }

  document.title = `${product.name} — Daily Brew`;
  document.body.classList.add("has-sticky-buy");

  const { price, mrp, save, pct } = calcDiscountInfo(product);

  host.innerHTML = `
    <nav aria-label="Breadcrumb" style="font-size:var(--text-xs); color:var(--muted-mocha); margin-top: var(--space-2);">
      <a href="/">Home</a> / <a href="/shop">Shop</a> / <span>${escapeHtml(product.category)}</span>
    </nav>

    <div class="product-layout" style="--product-accent:${escapeHtml(product.accent || "#C8793A")};">
      <div>
        <div id="productMainVisual" class="pack-stage" data-tilt-card>
          <span class="pack-outline-title" aria-hidden="true">${escapeHtml((product.shortName || product.name).split(" ").slice(0, 2).join(" "))}</span>
          ${renderPackSVG(product)}
        </div>
      </div>

      <div>
        <span class="eyebrow">${escapeHtml(product.category)} · ${escapeHtml(product.subtitle || "")}</span>
        <h1 style="font-size: clamp(2rem, 4.2vw, 3.1rem); margin-top: 8px; margin-bottom: 10px;">${escapeHtml(product.name)}</h1>
        <div style="display:flex; align-items:center; gap:10px; font-size:var(--text-sm); margin-bottom:14px;">
          <strong style="color:var(--caramel);">★ <span data-countup="${Number(product.rating || 4.8).toFixed(1)}">${Number(product.rating || 4.8).toFixed(1)}</span></strong>
          <span style="color:var(--muted-mocha);">(${Number(product.reviewCount || (product.reviews || []).length)} sample customer reviews)</span>
        </div>
        <p style="font-size: var(--text-base); color: var(--text-roast);">${escapeHtml(product.description)}</p>

        <div class="product-price-row">
          <span class="product-price">₹<span data-countup="${price}">${price}</span></span>
          ${mrp > price ? `<span class="product-mrp">MRP ₹${mrp}</span>` : ""}
          ${save > 0 ? `<span class="product-save">${pct}% OFF · Save ₹${save}</span>` : ""}
        </div>

        <div style="display:flex; flex-wrap:wrap; gap:12px; align-items:center; margin-bottom: 18px;">
          <div class="qty-box" style="margin-top:0;">
            <button type="button" id="pdpQtyDec" aria-label="Decrease quantity">-</button>
            <span id="pdpQtyVal">1</span>
            <button type="button" id="pdpQtyInc" aria-label="Increase quantity">+</button>
          </div>
          <button type="button" id="pdpAddBtn" class="btn btn-primary" style="flex:1; min-width:190px;">Add to Bag — ₹${price}</button>
        </div>

        <button type="button" id="askBrewBuddyBtn" class="btn btn-outline" style="width:100%; justify-content:center;">
          Ask Brew Buddy about this product
        </button>

        <div style="margin-top:16px; font-size:var(--text-xs); color:var(--muted-mocha);">
          Free chilled delivery across eligible cities on orders ₹499+. Keep cold brew refrigerated at 2–6°C.
        </div>
      </div>
    </div>

    <div class="product-sections">
      <section class="surface-card">
        <span class="eyebrow">3 Key Benefits</span>
        <h2 style="font-size:1.55rem; margin:6px 0 14px;">Why Coffee Drinkers Pick This</h2>
        <ul style="padding-left:18px; margin:0; display:flex; flex-direction:column; gap:10px; font-size:var(--text-sm);">
          ${(product.benefits || []).map((b) => `<li>${escapeHtml(b)}</li>`).join("")}
        </ul>
      </section>

      <section class="surface-card">
        <span class="eyebrow">Transparent Label</span>
        <h2 style="font-size:1.55rem; margin:6px 0 14px;">Ingredients</h2>
        <ul style="padding-left:18px; margin:0 0 18px; display:flex; flex-direction:column; gap:8px; font-size:var(--text-sm);">
          ${(product.ingredients || []).map((i) => `<li>${escapeHtml(i)}</li>`).join("")}
        </ul>
        <span class="eyebrow">How to Serve</span>
        <ol style="padding-left:18px; margin:8px 0 0; display:flex; flex-direction:column; gap:8px; font-size:var(--text-sm);">
          ${(product.howToServe || []).map((s) => `<li>${escapeHtml(s)}</li>`).join("")}
        </ol>
      </section>
    </div>

    <section style="margin-top: var(--space-5);">
      <span class="eyebrow">Questions Answered</span>
      <h2 style="font-size:1.75rem; margin:6px 0 16px;">Frequently Asked Questions</h2>
      <div style="display:grid; gap:10px;">
        ${(product.faqs || [])
          .map(
            (f) => `
          <details class="faq-details">
            <summary>${escapeHtml(f.q)}</summary>
            <p>${escapeHtml(f.a)}</p>
          </details>
        `
          )
          .join("")}
      </div>
    </section>

    <section style="margin-top: var(--space-5);">
      <span class="eyebrow">Community Notes</span>
      <h2 style="font-size:1.75rem; margin:6px 0 16px;">Customer Reviews</h2>
      <div class="product-sections" style="margin-top:0;">
        ${(product.reviews || [])
          .map(
            (r) => `
          <article class="surface-card">
            <div style="color:var(--caramel); font-weight:700; margin-bottom:4px;">${"★".repeat(Number(r.rating || 5))}</div>
            <h3 style="font-size:1.15rem; margin-bottom:6px;">${escapeHtml(r.title)}</h3>
            <p style="font-size:var(--text-sm); color:var(--muted-mocha); margin-bottom:10px;">${escapeHtml(r.text)}</p>
            <span style="font-size:var(--text-xs); font-family:var(--font-mono);">${escapeHtml(r.author)}</span>
          </article>
        `
          )
          .join("")}
      </div>
    </section>

    <div class="mobile-sticky-buy">
      <div>
        <strong style="display:block; font-size:0.88rem;">${escapeHtml(product.shortName || product.name)}</strong>
        <span style="font-family:var(--font-mono); font-size:0.82rem; color:var(--caramel-deep); font-weight:600;">₹${price}</span>
      </div>
      <button type="button" id="pdpMobileAddBtn" class="btn btn-primary">Add to Bag</button>
    </div>
  `;

  let qty = 1;
  const qtyVal = document.getElementById("pdpQtyVal");
  const addBtn = document.getElementById("pdpAddBtn");
  const mobileAddBtn = document.getElementById("pdpMobileAddBtn");
  const visual = document.getElementById("productMainVisual");

  const syncQtyLabel = () => {
    if (qtyVal) qtyVal.textContent = String(qty);
    if (addBtn) addBtn.textContent = `Add to Bag — ₹${price * qty}`;
  };

  document.getElementById("pdpQtyDec")?.addEventListener("click", () => {
    qty = Math.max(1, qty - 1);
    syncQtyLabel();
  });
  document.getElementById("pdpQtyInc")?.addEventListener("click", () => {
    qty = Math.min(20, qty + 1);
    syncQtyLabel();
  });
  addBtn?.addEventListener("click", () => addToCart(product.id, qty, visual));
  mobileAddBtn?.addEventListener("click", () => addToCart(product.id, qty, mobileAddBtn));
  document.getElementById("askBrewBuddyBtn")?.addEventListener("click", () => {
    openChatWithPrompt(`Tell me about ${product.name}: caffeine, serving tips, and storage.`);
  });
}

function renderCartPage(products) {
  const host = document.getElementById("cartPageContent");
  if (!host) return;
  const lookup = new Map(products.map((p) => [p.id, p]));

  function draw() {
    const details = getCartDetails(lookup);
    if (!details.items.length) {
      host.innerHTML = `
        <div class="surface-card" style="text-align:center; padding:48px 20px;">
          <h2 style="font-size:1.75rem; margin-bottom:10px;">Your Coffee Bag Is Empty</h2>
          <p style="color:var(--muted-mocha); margin-bottom:20px;">Browse slow-steeped cold brew packs, roasted whole beans, and instant blends.</p>
          <a href="/shop" class="btn btn-primary">Shop Daily Brew</a>
        </div>
      `;
      return;
    }

    host.innerHTML = `
      <div class="product-sections" style="margin-top:0; align-items:start;">
        <div class="surface-card" style="display:flex; flex-direction:column; gap:14px;">
          ${details.items
            .map(
              ({ product, qty, lineTotal }) => `
            <div class="cart-row">
              <div class="cart-row__thumb">${renderPackSVG(product)}</div>
              <div>
                <a href="/product?product=${encodeURIComponent(product.id)}" style="font-weight:600;">${escapeHtml(product.name)}</a>
                <div style="font-size:var(--text-xs); color:var(--muted-mocha);">₹${product.price} × ${qty}</div>
              </div>
              <strong style="font-family:var(--font-mono);">₹${lineTotal}</strong>
            </div>
          `
            )
            .join("")}
        </div>
        <div class="surface-card" style="display:flex; flex-direction:column; gap:12px;">
          <h2 style="font-size:1.45rem;">Order Summary</h2>
          <div class="cart-totals-row"><span>Subtotal</span><strong>₹${details.subtotal}</strong></div>
          <div class="cart-totals-row"><span>Delivery</span><strong>${details.deliveryFee === 0 ? "FREE" : `₹${details.deliveryFee}`}</strong></div>
          <div class="cart-totals-row" style="border-top:1px solid var(--border-warm); padding-top:10px; font-size:1.05rem;">
            <span>Total</span><strong style="font-family:var(--font-mono);">₹${details.total}</strong>
          </div>
          <a href="/checkout" class="btn btn-primary" style="width:100%;">Proceed to Demo Checkout</a>
        </div>
      </div>
    `;
  }

  document.addEventListener("db:cart-updated", draw);
  draw();
}

function renderCheckoutPage(products) {
  const host = document.getElementById("checkoutHost");
  if (!host) return;

  const user = getCurrentUser();
  if (!user) {
    window.location.href = "/auth?redirect=/checkout";
    return;
  }

  const lookup = new Map(products.map((p) => [p.id, p]));
  const details = getCartDetails(lookup);

  if (!details.items.length) {
    host.innerHTML = `
      <div class="surface-card" style="text-align:center; padding:42px 20px;">
        <h2 style="margin-bottom:10px;">Nothing to Check Out Yet</h2>
        <p style="color:var(--muted-mocha); margin-bottom:20px;">Signed in as <strong>${escapeHtml(user.name)}</strong>. Add coffee to your bag first.</p>
        <a href="/shop" class="btn btn-primary">Explore Shop</a>
      </div>
    `;
    return;
  }

  host.innerHTML = `
    <div class="product-sections" style="margin-top:0; align-items:start;">
      <form id="demoCheckoutForm" class="surface-card" style="display:flex; flex-direction:column; gap:14px;">
        <div>
          <span class="eyebrow">Demo Checkout (No Payment Collected)</span>
          <h2 style="font-size:1.6rem; margin-top:6px;">Shipping Details</h2>
          <p style="font-size:var(--text-xs); color:var(--muted-mocha); margin-top:4px;">Signed in as ${escapeHtml(user.name)} (${escapeHtml(user.email)}). Never enter real card details here.</p>
        </div>
        <div class="float-field">
          <input id="shipName" name="fullName" type="text" value="${escapeHtml(user.name)}" placeholder=" " required />
          <label for="shipName">Full Name</label>
        </div>
        <div class="float-field">
          <input id="shipPhone" name="phone" type="tel" value="${escapeHtml(user.phone || "")}" placeholder=" " required />
          <label for="shipPhone">10-Digit Mobile Number</label>
        </div>
        <div class="float-field">
          <input id="shipAddress" name="address" type="text" placeholder=" " required />
          <label for="shipAddress">Delivery Address</label>
        </div>
        <div style="display:grid; grid-template-columns:1fr 1fr; gap:10px;">
          <div class="float-field">
            <input id="shipCity" name="city" type="text" placeholder=" " required />
            <label for="shipCity">City</label>
          </div>
          <div class="float-field">
            <input id="shipPin" name="pin" type="text" pattern="[0-9]{6}" placeholder=" " required />
            <label for="shipPin">6-Digit PIN Code</label>
          </div>
        </div>
        <button type="submit" class="btn btn-primary" style="width:100%;">Place Demo Order — ₹${details.total}</button>
      </form>

      <aside class="surface-card" style="display:flex; flex-direction:column; gap:10px;">
        <h2 style="font-size:1.45rem;">Items (${details.totalCount})</h2>
        ${details.items
          .map(
            ({ product, qty, lineTotal }) => `
          <div class="cart-totals-row">
            <span>${escapeHtml(product.shortName || product.name)} × ${qty}</span>
            <strong style="font-family:var(--font-mono);">₹${lineTotal}</strong>
          </div>
        `
          )
          .join("")}
        <hr style="border:0; border-top:1px solid var(--border-warm); width:100%;" />
        <div class="cart-totals-row"><span>Delivery</span><strong>${details.deliveryFee === 0 ? "FREE" : `₹${details.deliveryFee}`}</strong></div>
        <div class="cart-totals-row" style="font-size:1.1rem;"><span>Total Payable (Demo)</span><strong style="font-family:var(--font-mono);">₹${details.total}</strong></div>
      </aside>
    </div>
  `;

  document.getElementById("demoCheckoutForm")?.addEventListener("submit", (e) => {
    e.preventDefault();
    const orderId = `DB-${Math.floor(100000 + Math.random() * 900000)}`;
    const address = document.getElementById("shipAddress")?.value || "";
    const city = document.getElementById("shipCity")?.value || "";
    clearCart();
    host.innerHTML = `
      <div class="surface-card" style="text-align:center; padding:48px 24px; max-width:620px; margin-inline:auto;">
        <span class="eyebrow" style="color:var(--offer-green);">Demo Order Confirmed</span>
        <h1 style="font-size:clamp(1.8rem, 4vw, 2.6rem); margin:10px 0;">Thank you, ${escapeHtml(user.name)}!</h1>
        <p style="font-family:var(--font-mono); background:var(--bg-latte); display:inline-block; padding:6px 14px; border-radius:var(--radius-pill); margin-bottom:14px;">
          Order ID: ${orderId}
        </p>
        <p style="color:var(--muted-mocha); margin-bottom:24px;">
          This is a simulated Daily Brew storefront confirmation for delivery to ${escapeHtml(address)}, ${escapeHtml(city)}. No real order was placed or charged.
        </p>
        <a href="/shop" class="btn btn-primary">Continue Exploring Coffees</a>
      </div>
    `;
  });
}

function wireContactPage() {
  const form = document.getElementById("contactDemoForm");
  const status = document.getElementById("contactDemoStatus");
  const askBtn = document.getElementById("contactOpenChatBtn");

  if (form && status) {
    form.addEventListener("submit", (e) => {
      e.preventDefault();
      status.textContent = "Thank you! Your message has been sent to Daily Brew Support. For immediate help, chat with Brew Buddy below.";
      form.reset();
    });
  }
  if (askBtn) {
    askBtn.addEventListener("click", () => {
      openChatWithPrompt("How do I track or cancel a Daily Brew order?");
    });
  }
}

document.addEventListener("DOMContentLoaded", async () => {
  const page = document.body.getAttribute("data-page") || "home";
  injectSharedChrome(page);
  syncAccountLinkLabel();

  await initOfferBanner();
  cachedProducts = await fetchAllProducts();

  wireNavigationControls(cachedProducts);
  initCart(cachedProducts);
  initChat();

  if (page === "home") renderHomePage(cachedProducts);
  if (page === "shop") renderShopPage(cachedProducts);
  if (page === "product") renderProductPage(cachedProducts);
  if (page === "cart") renderCartPage(cachedProducts);
  if (page === "checkout") renderCheckoutPage(cachedProducts);
  if (page === "auth") initAuthPage();
  if (page === "contact") wireContactPage();

  document.dispatchEvent(new CustomEvent("db:page-ready", { detail: { page, products: cachedProducts } }));
});
