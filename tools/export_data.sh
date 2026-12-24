#!/usr/bin/env bash
# Xuất lại data/*.json từ migration của content-service và library-service. Cần Docker.
#   bash tools/export_data.sh ../backend
# Chỉ lấy lý thuyết của bài đã xuất bản và từ đang dùng; không lấy câu hỏi, đáp án hay lời giải.
set -euo pipefail
export MSYS_NO_PATHCONV=1

out="$(cd "$(dirname "$0")/.." && pwd)/data"
backend="$(cd "${1:?thiếu đường dẫn tới backend}" && { pwd -W 2>/dev/null || pwd; })"
db=chatbot-export-db
password=temp-export

cleanup() {
  docker rm -f "$db" >/dev/null 2>&1 || true
  docker network rm chatbot-export >/dev/null 2>&1 || true
}
trap cleanup EXIT
cleanup

docker network create chatbot-export >/dev/null
docker run -d --name "$db" --network chatbot-export -e POSTGRES_PASSWORD="$password" postgres:15-alpine >/dev/null
# Kiểm tra qua TCP: lúc khởi tạo, server tạm chỉ mở socket nội bộ rồi khởi động lại.
until docker exec "$db" pg_isready -h 127.0.0.1 -U postgres >/dev/null 2>&1; do sleep 1; done

for service in content library; do
  docker exec "$db" createdb -h 127.0.0.1 -U postgres "${service}_db"
  docker run --rm --network chatbot-export \
    -v "$backend/services/$service-service/src/main/resources/db/migration:/flyway/sql:ro" \
    flyway/flyway:11-alpine -url="jdbc:postgresql://$db/${service}_db" -user=postgres -password="$password" \
    -placeholderReplacement=false migrate | grep "Successfully applied"
done

query() { docker exec -i "$db" psql -h 127.0.0.1 -U postgres -d "$1" -At -v ON_ERROR_STOP=1; }

query content_db > "$out/lessons.json" <<'SQL'
SELECT jsonb_pretty(jsonb_agg(lesson ORDER BY lesson->>'code'))
FROM (
    SELECT jsonb_build_object(
        'code', l.code, 'title', l.title, 'topic', t.name, 'skill', t.skill,
        'theory', replace(l.summary_markdown, E'\r', ''),
        'notes', coalesce((SELECT jsonb_agg(replace(b.text_content, E'\r', '') ORDER BY b.sort_order)
                           FROM lesson_blocks b WHERE b.lesson_id = l.id AND b.block_type = 'TEXT'), '[]')) AS lesson
    FROM lessons l JOIN topics t ON t.id = l.topic_id
    WHERE l.status = 'PUBLISHED' AND t.status = 'ACTIVE') published;
SQL

query library_db > "$out/vocabulary.json" <<'SQL'
SELECT jsonb_agg(entry ORDER BY entry->>'word')
FROM (
    SELECT jsonb_build_object(
        'word', i.lemma, 'ipa', coalesce(i.ipa_uk, i.ipa, i.ipa_us),
        'senses', jsonb_agg(jsonb_build_object(
            'type', lower(s.part_of_speech), 'meaning', s.vietnamese_meaning,
            'definition', s.english_definition, 'example', s.example_sentence) ORDER BY s.sort_order, s.id)) AS entry
    FROM vocabulary_items i JOIN vocabulary_senses s ON s.vocabulary_item_id = i.id AND s.status = 'ACTIVE'
    WHERE i.status = 'ACTIVE' GROUP BY i.id) active;
SQL
ls -l "$out"
