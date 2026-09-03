docker compose -f "$PSScriptRoot\..\docker-compose.yml" exec db psql -U nickc -d prism -c "\dt+"
