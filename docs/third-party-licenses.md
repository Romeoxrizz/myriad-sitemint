# Third-party licenses

MYRIAD SITEMINT is released under the MIT License. It uses these open-source components:

## Backend (Python)

| Package | Purpose | License |
| --- | --- | --- |
| FastAPI | Web framework | MIT |
| Uvicorn | ASGI server | BSD-3-Clause |
| Pydantic / pydantic-settings | Validation and settings | MIT |
| HTTPX | Async HTTP client | BSD-3-Clause |
| httpcore / h11 / certifi / idna / anyio / sniffio | HTTPX dependencies | BSD / MIT / MPL-2.0 |
| BeautifulSoup4 + soupsieve | HTML parsing | MIT |
| SQLAlchemy | ORM | MIT |
| aiosqlite | Async SQLite driver (test support) | MIT |
| Brotli | Brotli decompression | MIT |
| pytest / pytest-asyncio | Testing | MIT / Apache-2.0 |
| uvloop / httptools / watchfiles / websockets / python-dotenv (uvicorn[standard]) | Server extras | MIT / BSD / Apache-2.0 |

## Frontend (JavaScript)

| Package | Purpose | License |
| --- | --- | --- |
| React / React DOM | UI library | MIT |
| React Router | Routing | MIT |
| Recharts | Charts (with d3 modules) | MIT / ISC / BSD-3-Clause |
| Vite | Build tool | MIT |
| Tailwind CSS | Styling | MIT |
| TypeScript | Type checking | Apache-2.0 |
| ESLint / typescript-eslint / eslint-plugin-react-hooks | Linting | MIT |
| Vitest / jsdom / Testing Library | Unit tests | MIT |
| Playwright | End-to-end tests | Apache-2.0 |

Exact versions are pinned in `backend/requirements.txt`, `frontend/package.json` and `frontend/package-lock.json`. Transitive dependency licenses are available in each package's metadata and `node_modules`.

## Data and services

- **skills.sh API / GitHub API** are only used by the separate skill finder project, not by SITEMINT.
- **PageSpeed Insights API** is optional and called only when `SITEMINT_PAGESPEED_API_KEY` is set.
- **OpenAI-compatible AI endpoint** is optional and called only when configured.

No third-party code is vendored in this repository.
