.PHONY: prepare pin start check stop test audit colima
colima:
	colima start --runtime docker
prepare: colima
	docker compose pull database
	docker compose build worker
	$(MAKE) pin
pin:
	python3 scripts/start.py --pin
start:
	python3 scripts/start.py
check:
	python3 scripts/start.py --check
stop:
	-docker stop rfp-assist-processor
	docker compose stop
test:
	python3 -m unittest discover -s tests -v
audit:
	docker exec rfp-assist-processor python -c 'import os,socket; assert os.listdir("/sys/class/net")==["lo"]; print("Worker has loopback only")'
	docker compose exec -T database sh -ec 'test "$$(ls /sys/class/net)" = lo; test -z "$$(psql -U writer -d tenders -Atc "show listen_addresses")"; echo "Database has loopback only and TCP disabled"'

.PHONY: integration
integration:
	python3 -m tests.stack

.PHONY: knowledge knowledge-status
knowledge:
	python3 scripts/sources.py
knowledge-status:
	docker compose exec -T database psql -U writer -d tenders -v ON_ERROR_STOP=1 -c "SELECT d.kind, count(DISTINCT d.id) AS documents, count(DISTINCT d.id) FILTER (WHERE d.title LIKE 'Source · %') AS downloaded_pages, count(c.embedding) AS vectors, min(vector_dims(c.embedding)) AS dimensions FROM docs d LEFT JOIN chunks c ON c.doc=d.id WHERE d.project IS NULL GROUP BY d.kind ORDER BY d.kind"

.PHONY: test-imports
test-imports:
	docker compose run --pull never --rm -T --no-deps --entrypoint python -v "$(CURDIR)/tests/imports.py:/work/imports.py:ro" worker imports.py
