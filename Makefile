.PHONY: prepare pin start check stop test audit
prepare:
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
