.PHONY: run live test check pages scenes chart smoke docker
run:    ; python -m backend.server
live:   ; SHIPMENT_LIVE=1 python -m backend.server
test:   ; python -m unittest discover -s tests -v
check:  ; python -m unittest discover -s tests && for f in frontend/js/*.js; do node --check $$f; done
pages:  ; python tools/build_pages.py          # regenerate the five HTML pages from one shell
scenes: ; python tools/build_scenes.py         # regenerate the 3D harbour scene assets
chart:  ; python tools/build_chart.py land-110m.json   # file from npm package world-atlas@2
smoke:  ; python tools/smoke_test.py           # makes real HTTP calls to Open-Meteo; not run in CI
docker: ; docker build -t shipment-agent .     # build the Docker image
