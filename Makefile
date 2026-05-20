.PHONY: setup etl analytics viz test clean

setup:
	docker compose up -d db
	@sleep 3
	python scripts/setup_db.py

etl:
	python scripts/run_etl.py --steps all

analytics:
	python scripts/run_analytics.py

viz:
	python scripts/run_viz.py

test:
	pytest tests/ -v

clean:
	docker compose down -v
