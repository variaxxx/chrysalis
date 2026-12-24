# chrysalis

Chrysalis is a self-hosted web app for managing persistent Camoufox browser
profiles. Each profile has its own browser data directory, so cookies, site
storage, and retained tabs can be reused the next time that profile starts. You
can set a profile's locale and time zone, assign a proxy, and open the running
browser from the web interface.

![Chrysalis profile dashboard with demonstration profiles](docs/screenshots/profiles.png)

## How it works

The Next.js frontend is the administrator's workspace. The FastAPI backend
starts and stops Camoufox processes on the server. PostgreSQL stores profile
settings, proxy assignments, and browser session history. The browser data lives
on disk alongside that metadata, so both stores are needed when moving an
installation. Run one API instance per profile store.

In the default `xvnc` mode, each active browser has its own virtual display. The
web interface opens it through noVNC over an authenticated WebSocket. In HTTPS
mode, Caddy serves the interface and forwards noVNC on the same domain. The
browser process and its files stay on the server while you interact with it in
your own browser.

The Docker deployment runs each browser in a Bubblewrap sandbox with its own
process, filesystem, and network namespaces. The browser can write to its
profile and its temporary runtime files. The API retains the database and
authentication credentials. The Docker host must support Linux user namespaces
and expose `/dev/net/tun` for the sandbox's outbound networking. The Compose API
service relaxes the outer Docker syscall and procfs restrictions so Bubblewrap
can create the inner sandbox. Browser launches fail if sandbox setup fails.

![Chrysalis proxy dashboard with demonstration endpoints](docs/screenshots/proxies.png)

## Deploy with the interactive CLI

Install Bash and Docker with the Compose plugin. Fromf the repository root, run

```sh
./tools/chrysalis
```

1. Open the first item in the main menu. Use the arrow keys to navigate, Enter
   to select, and Esc to go back.
2. Choose **local HTTP** to use the app on this machine, or **HTTPS on your own
   domain** to deploy it on a server. For HTTPS, enter the hostname alone
   (for example, `chrysalis.example.com`). Point its DNS records at the server
   and allow inbound TCP ports 80 and 443 before deploying.
3. Set the administrator login and generate a password or enter your own. Save
   the generated password when it is displayed. The CLI creates the root
   `.env` and also generates the PostgreSQL password and signing key.
4. Sign in once the stack is ready. Open `http://localhost:3000` for the default
   local deployment, or the HTTPS address you entered.

For HTTPS, the CLI resolves the domain's A and AAAA records, displays the
addresses, and requires public IPs before enabling Caddy. Check that the
displayed addresses belong to your server or its load balancer. DNS resolution
does not verify inbound connectivity or guarantee that certificate issuance will
succeed. For an existing installation, use the HTTPS domain option in the
deployment menu to enable HTTPS or change the hostname.

### Day-to-day operations

- **Deployment** builds and starts the stack, restarts or stops it, and
  configures the HTTPS domain. Restarting or stopping closes active browser
  sessions while preserving profile data.
- **Administrator access** changes the login or password and rotates the JWT
  signing key. These changes restart the API and require a new sign-in.
- **Database** rotates the PostgreSQL password. If interrupted, resume from this
  menu and keep `.env.db-rotation` until the operation completes.
- **Diagnostics** shows the status and logs of Compose services.

## Environment settings

The CLI creates the root `.env` from [`.env.example`](.env.example). Compose
uses it to configure the containers, published ports, and storage paths. Use
the CLI to change credentials so it can apply changes to the running services.
To apply other edits, choose the build-and-start action in the deployment menu.

| Settings                                                                               | Purpose                                                                                                           |
| -------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| `CHRYSALIS_AUTH_USERNAME`, `CHRYSALIS_AUTH_PASSWORD_HASH`, `CHRYSALIS_AUTH_JWT_SECRET` | Set the administrator login, store the Argon2id password hash, and sign sessions and viewer tickets.              |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `CHRYSALIS_DATABASE_URL`          | Configure PostgreSQL and the backend's connection. The template builds the URL from the database credentials.     |
| `CHRYSALIS_STATE_MOUNT`, `CHRYSALIS_STATE_DIR`                                         | Map the browser data directory on the host into the API container.                                                |
| `CHRYSALIS_HEADLESS`, `CHRYSALIS_XVNC_MAX_SESSIONS`, `CHRYSALIS_RESTORE_TABS`          | Select the browser display mode, cap concurrent viewer sessions, and control tab restoration.                     |
| `CHRYSALIS_WEB_PORT`, `CHRYSALIS_API_PORT`, `POSTGRES_PORT`, `CHRYSALIS_WEB_HOSTNAME`  | Configure the host ports published on loopback and the frontend's bind address inside its container.              |
| `CHRYSALIS_API_URL`, `CHRYSALIS_WS_INTERNAL_HOST`, `CHRYSALIS_WS_LOOPBACK_HOST`        | Connect the frontend to the API over the Compose network and give the local viewer a reachable WebSocket address. |
| `CHRYSALIS_CORS_ORIGINS`, `CHRYSALIS_WS_ORIGINS`                                       | Allow specific frontend origins for direct API requests and local WebSocket connections.                          |
| `CHRYSALIS_PUBLIC_ORIGIN`, `COMPOSE_PROFILES=https`                                    | Set the public HTTPS address and enable Caddy. The CLI sets both when you configure a domain.                     |

Back up `.env`, the `chrysalis-postgres` volume, and the profile directory
(`apps/api/.chrysalis` by default). Keep `.env` private because it contains
credentials. If a database volume exists and `.env` is missing, restore the
original configuration before deploying again.
