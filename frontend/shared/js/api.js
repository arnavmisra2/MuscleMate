const LOGIN_URL = "/web/auth/login.html";
const HOMES = {
  owner: "/web/owner/dashboard.html",
  trainer: "/web/trainer/dashboard.html",
  client: "/web/client/dashboard.html",
};

function formatError(data) {
  const fallback = "Something went wrong. Please try again.";
  if (!data || !data.detail) return fallback;
  if (typeof data.detail === "string") return data.detail;
  if (Array.isArray(data.detail)) {
    return data.detail.map((d) => d.msg.replace("Value error, ", "")).join(". ");
  }
  return fallback;
}

const API = {
  tokenKey: "mm_token",

  getToken() {
    return localStorage.getItem(this.tokenKey);
  },
  setToken(token) {
    localStorage.setItem(this.tokenKey, token);
  },
  clear() {
    localStorage.removeItem(this.tokenKey);
  },

  async request(path, options = {}) {
    const headers = { ...(options.headers || {}) };
    const token = this.getToken();
    if (token) headers["Authorization"] = "Bearer " + token;

    const res = await fetch(path, { ...options, headers });
    let data = null;
    try {
      data = await res.json();
    } catch (e) {
      /* response had no JSON body */
    }
    if (!res.ok) {
      const err = new Error(formatError(data));
      err.status = res.status;
      throw err;
    }
    return data;
  },

  async login(email, password) {
    const body = new URLSearchParams({ username: email, password: password });
    const data = await this.request("/auth/login", { method: "POST", body });
    this.setToken(data.access_token);
  },

  register(name, email, password) {
    return this.request("/auth/register", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, email, password }),
    });
  },

  me() {
    return this.request("/auth/me");
  },

  goHome(user) {
    const home = user && HOMES[user.role];
    if (!home) {
      this.clear();
      location.href = LOGIN_URL;
      return;
    }
    location.href = home;
  },

  logout() {
    this.clear();
    location.href = LOGIN_URL;
  },

  // Call at the top of every dashboard. Returns the user if the role matches.
  async requireRole(role) {
    let user;
    try {
      user = await this.me();
    } catch (e) {
      this.clear();
      location.href = LOGIN_URL;
      return new Promise(() => {}); // stop the page here
    }
    if (user.role !== role) {
      this.goHome(user);
      return new Promise(() => {});
    }
    return user;
  },
};
