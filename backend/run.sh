#!/bin/sh
cd "$(dirname "$0")" || exit 1
exec python -m app.domains.public.entrypoint
