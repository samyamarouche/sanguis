const API = {
  get token() {
    return localStorage.getItem('sanguis_token');
  },
  set token(v) {
    if (v) localStorage.setItem('sanguis_token', v);
    else localStorage.removeItem('sanguis_token');
  },
  get user() {
    const u = localStorage.getItem('sanguis_user');
    return u ? JSON.parse(u) : null;
  },
  set user(v) {
    if (v) localStorage.setItem('sanguis_user', JSON.stringify(v));
    else localStorage.removeItem('sanguis_user');
  },

  async request(path, options = {}) {
    const headers = { 'Content-Type': 'application/json', ...options.headers };
    if (this.token) headers['Authorization'] = `Bearer ${this.token}`;
    const res = await fetch(path, { ...options, headers });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || data.message || res.statusText);
    return data;
  },

  async register(username, password, display_name) {
    const data = await this.request('/api/auth/register', {
      method: 'POST',
      body: JSON.stringify({ username, password, display_name }),
    });
    this.token = data.token;
    this.user = data.user;
    return data;
  },

  async login(username, password) {
    const data = await this.request('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    });
    this.token = data.token;
    this.user = data.user;
    return data;
  },

  async me() {
    const data = await this.request('/api/auth/me');
    this.user = data.user;
    return data.user;
  },

  logout() {
    this.token = null;
    this.user = null;
    window.location.href = '/index.html';
  },
};
