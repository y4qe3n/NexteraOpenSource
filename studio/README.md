# Cortex Studio

Local operator console for the Nextera Cortex runtime.

Start `cortex-api` from the repository root, then:

```bash
npm install
npm run dev
```

Open http://127.0.0.1:3000. The app proxies `/api` to the FastAPI process on
port 8000. Pages read and write the same SQLite store as the CLI.
