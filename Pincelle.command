#!/bin/zsh
set -eu
cd "${0:A:h}"
export PATH="/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin:$PATH"
if curl -fsS --max-time 1 http://127.0.0.1:8766/ | grep -q 'src="/app.js"'; then
  open http://127.0.0.1:8766/
  exit 0
fi
if ! command -v npm >/dev/null && command -v fnm >/dev/null; then
  eval "$(fnm env --shell zsh)"
fi
[[ -d node_modules ]] || npm ci
npm run build
exec uv run python server.py --open
