// Builds the sidebar and top bar for every dashboard.
// Pages that are not built yet show as "Soon" until we give them an href.

const NAV = {
  owner: [
    { key: "dashboard", label: "Dashboard", href: "/web/owner/dashboard.html" },
    { key: "members", label: "Members" },
    { key: "trainers", label: "Trainers" },
    { key: "plans", label: "Plans" },
    { key: "payments", label: "Payments" },
    { key: "attendance", label: "Attendance" },
    { key: "classes", label: "Classes" },
    { key: "analytics", label: "Analytics" },
  ],
  trainer: [
    { key: "dashboard", label: "Dashboard", href: "/web/trainer/dashboard.html" },
    { key: "clients", label: "My clients" },
    { key: "classes", label: "Classes" },
  ],
  client: [
    { key: "dashboard", label: "Dashboard", href: "/web/client/dashboard.html" },
    { key: "membership", label: "Membership" },
    { key: "qr", label: "My QR code" },
    { key: "classes", label: "Classes" },
    { key: "workouts", label: "Workouts" },
    { key: "progress", label: "Progress" },
    { key: "nutrition", label: "Nutrition" },
    { key: "assistant", label: "AI assistant" },
  ],
};

const ROLE_LABEL = { owner: "Gym owner", trainer: "Trainer", client: "Member" };

const Shell = {
  // created_at values come from the server as UTC without a timezone marker.
  parseUtc(value) {
    const hasZone = /(Z|[+-]\d\d:?\d\d)$/.test(value);
    return new Date(hasZone ? value : value + "Z");
  },

  formatDate(value) {
    return this.parseUtc(value).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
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
      </div>`;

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
