#!/usr/bin/env bash
# Phase C driver — extracts sample rows from the tables that carry the evidence.
# Each table is a separate process so a failure in one does not lose the rest.
set -u

cd /tmp/ed || exit 1
export ED_DUMP=/tmp/ed/data
export ED_WORKERS=10

TABLES=(
  ks_be_users ks_fe_users ks_client ks_news ks_be_sessions
  ks_be_permissions ks_fe_permissions ks_be_groups ks_fe_groups
  ks_meta ks_define ks_content ks_text_page ks_project
  ks_file ks_forms ks_catalog_content ks_lists ks_spam
  ks_counter_pages ks_counter_search ks_partners ks_poll
)

for t in "${TABLES[@]}"; do
  if [ -f "$ED_DUMP/rows_$t.json" ]; then
    echo "SKIP $t (уже есть)"
    continue
  fi
  echo "=== $t ==="
  python3 phaseC.py "$t" 3 100 2>&1 | tail -3
done

echo "=== Фаза C завершена ==="
ls -1 "$ED_DUMP"/rows_*.json 2>/dev/null | wc -l
