docker compose -f "$PSScriptRoot\..\docker-compose.yml" exec db psql -U nickc -d prism `
  -c "\d+ channel_raw" `
  -c "select count(*) as row_count from channel_raw;"
