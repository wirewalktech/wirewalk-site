/* Wirewalk aggregate page counts and www-only coarse content attribution. No reader identifiers. */
(() => {
  "use strict";

  const endpoint = "https://wirewalk-orders.wirewalk-upload.workers.dev/event";
  const pages = {
    www: {
      about: "about", capabilities: "services", experience: "about", guides: "guides",
      infrastructure: "services", investigations: "writing", lab: "labs", partners: "services",
      procurement: "services", samples: "resources", "security-compliance": "services",
      services: "services", signal: "signal", subscribe: "subscribe", "working-together": "services", writing: "writing"
    },
    ai: {
      "ai-adoption": "services", "ai-for-business": "services", assurance: "services",
      "how-it-works": "services", industries: "industries", simple: "simple", writing: "writing"
    },
    studio: {
      photography: "portfolio", video: "portfolio", audio: "portfolio", work: "portfolio",
      family: "services", business: "services", process: "services"
    },
    print: {},
    rentals: {
      area: "property", "the-house": "property", "house-rules": "property", rates: "rates"
    },
    forensics: {
      ediscovery: "services", engagement: "services", "evidence-handling": "resources",
      limits: "resources", matters: "services", method: "resources", rates: "rates",
      roles: "resources", scope: "services", security: "resources", "specimen-report": "resources",
      standby: "services", versions: "resources"
    },
    research: { hpc: "services", "research-ai": "services", pricing: "rates" }
  };

  const dns = /^([a-z]+)\.wirewalk\.com$/.exec(location.hostname);
  if (location.protocol !== "https:" || !dns || !Object.hasOwn(pages, dns[1])) return;
  const site = dns[1];
  if (window.__wirewalkTrafficSent || navigator.globalPrivacyControl === true) return;
  if ([navigator.doNotTrack, window.doNotTrack, navigator.msDoNotTrack]
    .some(value => /^(1|yes)$/i.test(String(value)))) return;
  if ([...document.querySelectorAll('meta[name="robots"]')]
    .some(meta => /\b(noindex|none)\b/i.test(meta.content))) return;

  const path = location.pathname.replace(/\/index\.html$/, "/");
  const section = path.split("/")[1]?.replace(/\.html$/, "");
  const families = Object.freeze({
    "architecture-optimization": "arch",
    "commercial-simulation": "commercial",
    "open-scientific-applications": "simulation",
    "scientific-computing": "science"
  });
  const normalizedPath = path.endsWith("/") ? path : path + "/";
  const applicationHub = normalizedPath === "/applications/" ? "index" :
    Object.entries(families).find(([id]) => normalizedPath === "/applications/" + id + "/")?.[1];
  const group = site === "www" && applicationHub ? "applications" :
    path === "/" ? "home" : Object.hasOwn(pages[site], section) ? pages[site][section] : "";
  if (!group || !window.fetch) return;

  window.__wirewalkTrafficSent = true;
  const send = name => fetch(endpoint, {
    method: "POST",
    body: JSON.stringify({ name }),
    headers: { "Content-Type": "text/plain;charset=UTF-8" },
    mode: "cors",
    credentials: "omit",
    referrerPolicy: "no-referrer",
    keepalive: true
  }).catch(() => {});
  send(site + ".page-" + group);
  // Audience classes are estimates, not people or sessions. Keep the raw page
  // event unchanged; these fixed labels supplement it without identifiers.
  function classifyTraffic(site, group, send) {
    const optedOut = () => navigator.globalPrivacyControl === true ||
      [navigator.doNotTrack, window.doNotTrack, navigator.msDoNotTrack]
        .some(value => /^(1|yes)$/i.test(String(value)));
    const record = label => { if (!optedOut()) send(site + "." + label); };
    const ua = String(navigator.userAgent || "");
    let markedQA = window.__wirewalkQA === true || /\bWirewalk-(?:QA|Validation|SmokeTest|aggregate-report)\b/i.test(ua);
    try { markedQA ||= new URLSearchParams(location.search).get("ww_qa") === "1"; }
    catch (_) { /* no query contents are sent */ }
    const crawler = /\b(?:Googlebot|Bingbot|DuckDuckBot|Baiduspider|YandexBot|Applebot|GPTBot|OAI-SearchBot|ChatGPT-User|ClaudeBot|Claude-SearchBot|Claude-User|PerplexityBot|CCBot|AhrefsBot|SemrushBot|MJ12bot|facebookexternalhit|Twitterbot|LinkedInBot)\b/i.test(ua);
    const automation = navigator.webdriver === true ||
      /\b(?:HeadlessChrome|PhantomJS|Playwright|Puppeteer|Selenium|python-requests|curl|wget|Go-http-client)\b/i.test(ua);
    const kind = markedQA ? "qa" : crawler ? "crawler" : automation ? "automation" :
      document.prerendering === true ? "prerender" : "browser";
    record("class-" + kind);
    // A reload may be human or automated; it is a separate signal, not a verdict.
    try {
      if (performance.getEntriesByType("navigation")[0]?.type === "reload") record("class-reload");
    } catch (_) { /* unsupported Navigation Timing */ }
    if (kind !== "browser") return kind;

    // Count foreground dwell and explicit trusted input; never collect input
    // values, coordinates, scroll position, URL, user agent, or raw dwell time.
    // 10 seconds foreground plus input -> likely-human engagement proxy.
    // 30 seconds foreground -> visible-reading proxy (not proof of a human).
    let accumulated = 0, visibleSince = null, timer = null;
    let interacted = false, engaged = false, visible = false;
    const now = () => performance.now();
    const onScreen = () => document.visibilityState === "visible" && document.prerendering !== true;
    const elapsed = () => accumulated + (visibleSince === null ? 0 : Math.max(0, now() - visibleSince));
    const cleanup = () => {
      if (timer !== null) clearTimeout(timer);
      timer = null;
      document.removeEventListener("visibilitychange", onVisibility);
      for (const event of ["pointerdown", "keydown", "touchstart", "wheel"]) {
        document.removeEventListener(event, onInput, true);
      }
    };
    function tick() {
      if (timer !== null) clearTimeout(timer);
      timer = null;
      if (optedOut()) { cleanup(); return; }
      if (!onScreen() || visibleSince === null) return;
      const ms = elapsed();
      if (!engaged && interacted && ms >= 10000) {
        engaged = true;
        record("class-engaged");
        if (/^[a-z0-9_-]{1,16}$/.test(group)) record("engaged-" + group);
      }
      if (!visible && ms >= 30000) {
        visible = true;
        record("class-visible");
      }
      if (engaged && visible) { cleanup(); return; }
      const due = [];
      if (!engaged && interacted) due.push(10000 - ms);
      if (!visible) due.push(30000 - ms);
      if (due.length) timer = setTimeout(tick, Math.max(1, Math.ceil(Math.min(...due))));
    }
    function onVisibility() {
      if (visibleSince !== null && !onScreen()) {
        accumulated += Math.max(0, now() - visibleSince);
        visibleSince = null;
      } else if (visibleSince === null && onScreen()) visibleSince = now();
      tick();
    }
    function onInput(event) {
      if (event.isTrusted === true && onScreen()) { interacted = true; tick(); }
    }
    document.addEventListener("visibilitychange", onVisibility);
    for (const event of ["pointerdown", "keydown", "touchstart", "wheel"]) {
      document.addEventListener(event, onInput, {capture: true, passive: true});
    }
    onVisibility();
    return kind;
  }

  // Keep legacy attribution counters separate; only qualified browser documents
  // contribute new attribution after this rollout (raw totals remain unchanged).
  if (group === "labs") return; // Keep existing raw lab tally; no audience profiling on hosted labs.
  const trafficClass = classifyTraffic(site, group, send);
  if (trafficClass !== "browser") return;

  // Attribution is deliberately confined to the flagship's public pages.
  // The existing page totals remain independent of these additional counters.
  if (site !== "www") return;

  // Do not expand attribution onto hosted labs or account/session pages.
  // The pre-existing page-labs tally is unchanged.
  if (group === "labs" || document.prerendering === true) return;
  const groups = Object.freeze({
    home: "home", about: "about", guides: "guides", services: "services",
    resources: "resources", signal: "signal", writing: "writing",
    applications: "apps", subscribe: "subscribe"
  });
  let sourceGroup = groups[group];
  if (!sourceGroup) return;

  // The client reduces the browser's local referrer to ONE finite category.
  // Neither the hostname nor any URL, path, search term or query value is sent.
  function sourceCategory(referrer) {
    if (!referrer) return "unknown";
    let url;
    try { url = new URL(referrer); } catch (_) { return "unknown"; }
    if (url.protocol !== "https:" && url.protocol !== "http:") return "unknown";
    const host = url.hostname.toLowerCase().replace(/\.$/, "");
    if (host === "www.wirewalk.com" || host === "wirewalk.com") return "same-site";
    const sister = new Set(["ai.wirewalk.com", "studio.wirewalk.com", "institute.wirewalk.com",
      "print.wirewalk.com", "rentals.wirewalk.com", "forensics.wirewalk.com",
      "research.wirewalk.com", "systems.wirewalk.com"]);
    const assistants = new Set(["chatgpt.com", "chat.openai.com", "claude.ai", "perplexity.ai",
      "www.perplexity.ai", "gemini.google.com", "copilot.microsoft.com", "poe.com"]);
    const mail = new Set(["mail.google.com", "outlook.live.com", "outlook.office.com",
      "outlook.office365.com", "mail.yahoo.com", "mail.proton.me", "icloud.com", "www.icloud.com"]);
    const google = new Set(["google.com", "google.co.uk", "google.ca", "google.com.au", "google.co.in",
      "google.de", "google.fr", "google.it", "google.es", "google.nl", "google.co.jp", "google.com.br",
      "google.com.mx", "google.pl", "google.ch", "google.se", "google.co.za", "google.com.sg"]);
    const search = new Set(["bing.com", "duckduckgo.com", "search.yahoo.com", "search.brave.com",
      "ecosia.org", "startpage.com", "qwant.com", "baidu.com", "yandex.com", "yandex.ru", "search.naver.com"]);
    const social = new Set(["linkedin.com", "lnkd.in", "facebook.com", "l.facebook.com",
      "m.facebook.com", "instagram.com", "l.instagram.com", "x.com", "twitter.com", "t.co",
      "youtube.com", "youtu.be", "threads.net", "bsky.app", "mastodon.social"]);
    const community = new Set(["reddit.com", "old.reddit.com", "news.ycombinator.com",
      "stackoverflow.com", "superuser.com", "serverfault.com", "github.com", "gitlab.com",
      "lobste.rs", "discuss.huggingface.co", "discourse.julialang.org"]);
    // Match exact known hostnames (or their www alias); never arbitrary suffix text.
    const plainHost = host.replace(/^www\./, "");
    if (sister.has(host)) return "sister";
    if (assistants.has(host) || assistants.has(plainHost)) return "assistant";
    if (mail.has(host)) return "mail";
    if (google.has(plainHost) || search.has(plainHost)) return "search";
    if (social.has(plainHost)) return "social";
    if (community.has(plainHost)) return "community";
    return "referral";
  }

  // Only canonical published /writing articles, never user-generated or private paths.
  // The ID is the first 16 hex characters of SHA-256(canonical public path).
  // It identifies a document, not a browser, reader, request, session, or account.
  const canonical = document.querySelector('link[rel="canonical"]');
  const articleType = document.querySelector('meta[property="og:type"]');
  let articlePath = "";
  if (group === "writing" && articleType?.content === "article" && canonical) {
    try {
      const url = new URL(canonical.href);
      if (url.origin === "https://www.wirewalk.com" &&
          /^\/writing\/[a-z0-9_-]+\/$/.test(url.pathname) &&
          !url.search && !url.hash && url.pathname === normalizedPath) articlePath = url.pathname;
    } catch (_) { /* no document counter without a valid public canonical route */ }
  }
  if (applicationHub) send("www.apphub-" + applicationHub);
  if (articlePath) {
    const family = document.querySelector('meta[name="wirewalk-application-family"]')?.content;
    if (Object.hasOwn(families, family)) {
      send("www.appread-" + families[family]);
      sourceGroup = "appread";
    }
    if (window.crypto?.subtle && typeof TextEncoder === "function") {
      window.crypto.subtle.digest("SHA-256", new TextEncoder().encode(articlePath)).then(hash => {
        const id = Array.from(new Uint8Array(hash).slice(0, 8), b => b.toString(16).padStart(2, "0")).join("");
        return send("www.article-" + id);
      }).catch(() => {});
    }
  }
  send("www.src-" + sourceGroup + "-" + sourceCategory(document.referrer));

  // Count one fixed category for a trusted link activation; not a conversion.
  // These counters never transmit a link URL, filename, form value or identifier.
  document.addEventListener("click", event => {
    if (!event.isTrusted || navigator.globalPrivacyControl === true ||
        [navigator.doNotTrack, window.doNotTrack, navigator.msDoNotTrack]
          .some(value => /^(1|yes)$/i.test(String(value)))) return;
    const link = event.target?.closest?.("a[href]");
    if (!link) return;
    let url;
    try { url = new URL(link.href); } catch (_) { return; }
    let intent = "";
    if (url.origin === "https://www.wirewalk.com") {
      const target = url.pathname.replace(/\/index\.html$/, "/");
      if (/^\/assets\/lab-tools\/[a-z0-9._-]+$/i.test(target)) intent = "download";
      else if (/^\/(?:feed\.xml|signal\/feed\.xml|applications\/(?:[a-z0-9-]+\/)?(?:feed\.xml|feeds\/[a-z0-9-]+\.xml)|writing\/(?:infrastructure-feed\.xml|feeds\/[a-z0-9-]+\.xml))$/.test(target)) intent = "feed";
      else if (target === "/subscribe/" || target === "/subscribe") intent = "subscribe";
      else if (target === "/contact/" || target === "/contact") intent = "contact";
      else if (target === "/lab/" || target === "/lab") intent = "labs";
      else if (applicationHub && /^\/writing\/[a-z0-9_-]+\/$/.test(target)) intent = "appguide";
      else if (applicationHub && Object.keys(families).some(id => target === "/applications/" + id + "/")) intent = "appfamily";
    } else if (url.origin === "https://feedmail.org" && url.pathname === "/subscriptions/new") intent = "email";
    else if (url.origin === "https://slack.com" && url.pathname === "/help/articles/218688467-Add-RSS-feeds-to-Slack") intent = "slack";
    if (intent) send("www.intent-" + intent);
  }, {capture: true, passive: true});
})();
