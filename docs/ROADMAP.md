# Roadmap — future improvements

Local NotebookLM is usable today for private RAG notebooks. Planned upgrades (not a commitment / no ETA):

## Product / UX

- [ ] In-app MFA recovery codes and account settings page
- [ ] Drag-and-drop multi-file upload with progress bars
- [ ] Source preview / delete / re-embed from the UI
- [ ] Citation click-through to highlight chunk text
- [ ] Mobile-responsive sidebar (collapsible)
- [ ] Shared read-only workspace links (optional, opt-in)
- [ ] Password reset via operator-controlled flow (no email vendor required)

## RAG & AI

- [ ] Better default prompts / study-guide transforms
- [ ] Multi-turn chat history compaction for long sessions
- [ ] Optional CPU-only small LLM profile documented end-to-end
- [ ] Reranker stage after RRF (still local)
- [ ] Image / table-aware Docling paths with clearer status

## Ops & packaging

- [ ] Single root `docker compose` profile that starts app + local-stack together
- [ ] Health dashboard page (LLM / embed / Redis / worker)
- [ ] Backup / restore script for Postgres + uploads volumes
- [ ] Helm / systemd examples for LAN servers
- [ ] CI: pytest + Playwright + Sonar on every PR

## Security

- [ ] Rate limiting on auth endpoints
- [ ] Optional HTTPS reverse-proxy sample (Caddy/Traefik)
- [ ] Audit log of login / MFA / uploads

## Community

- [ ] More languages in the UI
- [ ] Example datasets / demo workspace seed
- [ ] Contribution guide (`CONTRIBUTING.md`)

Ideas welcome via GitHub Issues on [chiraleo2000/Local-Notebooklm](https://github.com/chiraleo2000/Local-Notebooklm).
