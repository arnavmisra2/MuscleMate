// Builds the sidebar and top bar for every dashboard.
// Pages that are not built yet show as "Soon" until we give them an href.

const NAV = {
  owner: [
    { key: "dashboard", label: "Dashboard", href: "/web/owner/dashboard.html" },
    { key: "members", label: "Members", href: "/web/owner/members.html" },
    { key: "trainers", label: "Trainers", href: "/web/owner/trainers.html" },
    { key: "plans", label: "Plans", href: "/web/owner/plans.html" },
    { key: "payments", label: "Payments", href: "/web/owner/payments.html" },
    { key: "attendance", label: "Attendance", href: "/web/owner/attendance.html" },
    { key: "classes", label: "Classes", href: "/web/owner/classes.html" },
    { key: "analytics", label: "Analytics", href: "/web/owner/analytics.html" },
  ],
  trainer: [
    { key: "dashboard", label: "Dashboard", href: "/web/trainer/dashboard.html" },
    { key: "clients", label: "My clients", href: "/web/trainer/clients.html" },
    { key: "classes", label: "Classes", href: "/web/trainer/classes.html" },
  ],
  client: [
    { key: "dashboard", label: "Dashboard", href: "/web/client/dashboard.html" },
    { key: "membership", label: "Membership", href: "/web/client/membership.html" },
    { key: "qr", label: "My QR code", href: "/web/client/qr.html" },
    { key: "classes", label: "Classes", href: "/web/client/classes.html" },
    { key: "trainer", label: "My trainer", href: "/web/client/trainer.html" },
    { key: "plans", label: "Training plans", href: "/web/client/plans.html" },
    { key: "workouts", label: "Workouts", href: "/web/client/workouts.html" },
    { key: "progress", label: "Progress", href: "/web/client/progress.html" },
    { key: "nutrition", label: "Nutrition", href: "/web/client/nutrition.html" },
    { key: "assistant", label: "AI assistant" },
  ],
};

const ROLE_LABEL = { owner: "Gym owner", trainer: "Trainer", client: "Member" };
const CLIENT_QUICK_NAV = [
  { key: "dashboard", label: "Home", icon: "⌂", href: "/web/client/dashboard.html" },
  { key: "qr", label: "QR", icon: "▦", href: "/web/client/qr.html" },
  { key: "workouts", label: "Lift", icon: "↗", href: "/web/client/workouts.html" },
  { key: "nutrition", label: "Food", icon: "◉", href: "/web/client/nutrition.html" },
  { key: "classes", label: "Classes", icon: "▤", href: "/web/client/classes.html" },
];

const Shell = {
  // created_at values come from the server as UTC without a timezone marker.
  parseUtc(value) {
    const hasZone = /(Z|[+-]\d\d:?\d\d)$/.test(value);
    return new Date(hasZone ? value : value + "Z");
  },

  formatDate(value) {
    return this.parseUtc(value).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
  },

  // "2026-12-23" (a calendar day, no time) -> "23 Dec 2026"
  formatDay(value) {
    const [y, m, d] = value.split("-").map(Number);
    return new Date(y, m - 1, d).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
  },

  money(amount) {
    return new Intl.NumberFormat(undefined, { style: "currency", currency: "INR", maximumFractionDigits: 0 }).format(amount);
  },

  // Safe element builder: strings become text, never HTML.
  h(tag, props = {}, ...children) {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(props)) {
      if (value === null || value === undefined || value === false) continue;
      if (key === "text") node.textContent = value;
      else if (key === "class") node.className = value;
      else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
      else node.setAttribute(key, value === true ? "" : value);
    }
    children.flat().forEach((child) => { if (child !== null && child !== undefined) node.append(child); });
    return node;
  },

  greeting() {
    const h = new Date().getHours();
    return h < 12 ? "Good morning" : h < 18 ? "Good afternoon" : "Good evening";
  },

  async mount({ role, active, title }) {
    const user = await API.requireRole(role); // redirects away if the role is wrong
    document.title = "MuscleMate | " + title;

    const items = NAV[role]
      .map((item) =>
        item.href
          ? `<li><a href="${item.href}"${item.key === active ? ' aria-current="page"' : ""}>${item.label}</a></li>`
          : `<li><span class="soon" aria-disabled="true">${item.label}<span class="soon-tag">Soon</span></span></li>`
      )
      .join("");
    const quickNav = role === "client"
      ? `<nav class="mobile-client-nav" aria-label="Quick member navigation">${CLIENT_QUICK_NAV.map((item) => `<a href="${item.href}"${item.key === active ? ' aria-current="page"' : ""}><span class="mobile-client-nav-icon" aria-hidden="true">${item.icon}</span><span>${item.label}</span></a>`).join("")}</nav>`
      : "";

    const root = document.getElementById("app-root");
    root.className = "app";
    root.innerHTML = `
      <aside class="sidebar" id="sidebar">
        <a class="side-brand" href="${HOMES[role]}"><span class="plate-mark" aria-hidden="true"></span>MuscleMate</a>
        <p class="side-role">${ROLE_LABEL[role]}</p>
        <nav aria-label="Main"><ul class="side-nav">${items}</ul></nav>
        <div class="side-foot">
          <p class="side-user" id="side-user"></p>
          <button type="button" class="side-logout" id="logout">Log out</button>
        </div>
      </aside>
      <div class="backdrop" id="backdrop"></div>
      <div class="main">
        <header class="app-top">
          <button type="button" class="menu-btn" id="menu-btn" aria-controls="sidebar" aria-expanded="false">Menu</button>
          <h1 id="page-title"></h1>
        </header>
        <main class="content" id="content"></main>
      </div>
      ${quickNav}`;

    // User-supplied text always goes in through textContent, never innerHTML.
    root.querySelector("#side-user").textContent = user.name;
    root.querySelector("#page-title").textContent = title;

    const menuBtn = root.querySelector("#menu-btn");
    const setOpen = (open) => {
      root.classList.toggle("nav-open", open);
      menuBtn.setAttribute("aria-expanded", String(open));
    };
    menuBtn.addEventListener("click", () => setOpen(!root.classList.contains("nav-open")));
    root.querySelector("#backdrop").addEventListener("click", () => setOpen(false));
    document.addEventListener("keydown", (e) => { if (e.key === "Escape") setOpen(false); });
    root.querySelector("#logout").addEventListener("click", () => API.logout());

    return { user, content: root.querySelector("#content") };
  },
};
