.PHONY: test demo serve grafico check assets

test:
	PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -m unittest discover -s tests -v

demo:
	./bin/ara490 demo

serve:
	./bin/ara490 serve

grafico:
	./bin/ara490 grafico

assets:
	python3 tools/make_assets.py

check: test demo
	./bin/ara490 grafico /tmp/ara490-grafico.svg
	diff assets/grafico.svg /tmp/ara490-grafico.svg
