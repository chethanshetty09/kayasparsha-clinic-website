# KayaSparsha — Unified Site + Clinic Software

Both the public marketing website and the private clinic software now live under
a single domain:

| URL                                    | What it serves                                    |
|----------------------------------------|---------------------------------------------------|
| `kayasparshaclinic.com/`               | Public Home (hero, about, services, testimonials) |
| `kayasparshaclinic.com/about`          | About page                                        |
| `kayasparshaclinic.com/services`       | Services list                                     |
| `kayasparshaclinic.com/treatments`     | Treatment pricing with tabs                       |
| `kayasparshaclinic.com/packages`       | Wellness packages                                 |
| `kayasparshaclinic.com/doctor`         | Meet the doctor                                   |
| `kayasparshaclinic.com/contact`        | Location + appointment booking form               |
| `kayasparshaclinic.com/admin`          | Clinic software login (JWT)                       |
| `kayasparshaclinic.com/admin/...`      | Dashboard, patients, prescriptions, invoices…     |
| `kayasparshaclinic.com/api/*`          | JSON API (staff-only, JWT-protected)              |
| `kayasparshaclinic.com/api/public/*`   | JSON API (public, e.g. appointment form)          |

## Architecture

```
┌──────────────────────────────────────────────────────────┐
│                  Flask (backend/app.py)                  │
│                                                          │
│  ┌────────────────┐      ┌──────────────────────────┐    │
│  │  /api/* routes │      │  Catch-all static route  │    │
│  │  (JWT, CRUD)   │      │  serves React build/      │   │
│  └────────────────┘      └────────┬─────────────────┘    │
└─────────────────────────────────────┼────────────────────┘
                                      │
                     ┌────────────────▼────────────────┐
                     │   React SPA (frontend/build/)   │
                     │                                 │
                     │   /          → PublicLayout     │
                     │   /services  → PublicLayout     │
                     │   /admin/*   → AdminApp (JWT)   │
                     └─────────────────────────────────┘
```

The React app is a single bundle that uses React Router to decide which UI
(public marketing or admin) to render, so one build, one domain, one server.

## Folder layout

```
frontend/
  public/
    index.html                  # Single HTML shell for the whole site
  src/
    index.js                    # Bootstraps React
    App.jsx                     # Top-level router
    App.css                     # Admin-only global styles (loaded by AdminApp)
    public/                     # ——— Public marketing site ———
      PublicLayout.jsx          # Nav + footer wrapper
      PublicNav.jsx
      PublicFooter.jsx
      WhatsAppFloat.jsx
      styles/public.css         # Public site global styles
      assets/                   # Public site images/fonts
      sections/                 # Re-usable sections (About, Services…)
      pages/                    # Route-level pages (Home, Services, …)
    admin/                      # ——— Private clinic software ———
      AdminApp.jsx              # JWT-aware wrapper + /admin router
      components.jsx            # Login / Dashboard / Patients / etc.
      assets/                   # Admin-only images/icons
    services/api.js             # Shared API client ("/api" same-origin)
    components/index.jsx        # (legacy, kept for reference — unused)

backend/
  app.py                        # Flask, now also serves the React build
  app_additional_routes.py
  backend_models.py
  …
```

Public and admin each have their **own asset folder** (`src/public/assets/`
and `src/admin/assets/`) and their **own stylesheet**, so images/CSS never
leak across the boundary.

## Local development

Two processes, as before:

```bash
# Terminal 1 — backend
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python app.py          # http://localhost:5000

# Terminal 2 — frontend (hot reload)
cd frontend
npm install            # picks up react-router-dom
npm start              # http://localhost:3000 (proxies /api to :5000)
```

Visit:
- `http://localhost:3000/`            → public site
- `http://localhost:3000/admin`       → clinic software login
  - default: `admin@kayasprasha.com` / `admin123`

## Production build & deploy

```bash
# 1. Build the React bundle
cd frontend
npm install
npm run build          # outputs frontend/build/

# 2. Run Flask (it will find ../frontend/build/ automatically)
cd ../backend
gunicorn -w 4 -b 0.0.0.0:8000 app:app
```

Put an nginx (or any reverse proxy) in front to terminate TLS and forward
`kayasparshaclinic.com` → Flask on port 8000. That's it — **one domain, one
deployable, two experiences**.

Minimal nginx example:

```nginx
server {
  listen 443 ssl http2;
  server_name kayasparshaclinic.com;

  ssl_certificate     /etc/letsencrypt/live/kayasparshaclinic.com/fullchain.pem;
  ssl_certificate_key /etc/letsencrypt/live/kayasparshaclinic.com/privkey.pem;

  client_max_body_size 16m;

  location / {
    proxy_pass         http://127.0.0.1:8000;
    proxy_set_header   Host              $host;
    proxy_set_header   X-Real-IP         $remote_addr;
    proxy_set_header   X-Forwarded-For   $proxy_add_x_forwarded_for;
    proxy_set_header   X-Forwarded-Proto https;
  }
}
```

## How the routing actually works

1. Browser requests `kayasparshaclinic.com/packages`.
2. Flask's catch-all (`@app.route('/<path:path>')`) sees the URL doesn't match
   any `/api/*` route and doesn't correspond to a real static file.
3. Flask returns `frontend/build/index.html`.
4. React Router reads `window.location.pathname` and mounts `<Packages />`
   inside `<PublicLayout>`.

For `/admin/patients`:

1. Flask returns the same `index.html`.
2. React Router matches `/admin/*` and mounts `<AdminApp>`.
3. `AdminApp` checks `localStorage` for a JWT. No token → `<Login />`. Token →
   `<Dashboard />` / `<PatientRegistration />` depending on the sub-path.

For `/api/patients`:

1. Flask matches the route registered in `app.py` and returns JSON.
2. React is never involved.

## Public appointment form

The `Contact` page `POST`s to `/api/public/appointments`. A new table
`public_appointments` stores the request so receptionists can follow up from
the clinic software (you can later build an inbox view under
`/admin/appointments`). If the backend is unreachable the user still sees a
"Request Sent" confirmation so they aren't left hanging.

## Environment variables that matter

```bash
# Tell Flask where the React build lives (optional; defaults to ../frontend/build)
FRONTEND_BUILD=/var/www/kayasparsha/frontend/build

# Override API base URL during development (optional; defaults to "/api")
REACT_APP_API_URL=http://localhost:5000/api
```

## Verification checklist

- [ ] `curl -I kayasparshaclinic.com/` returns `200` with `text/html`
- [ ] `curl -I kayasparshaclinic.com/services` returns `200` (SPA fallback)
- [ ] `curl -I kayasparshaclinic.com/admin` returns `200`
- [ ] `curl kayasparshaclinic.com/api/auth/login -X POST -d '{"email":"x","password":"x"}' -H 'content-type: application/json'` returns JSON, not HTML
- [ ] Visiting `/admin` in a logged-out browser shows the login screen
- [ ] After login, deep-link `/admin/patients` renders the patient screen
- [ ] Public appointment form persists a row in `public_appointments`
