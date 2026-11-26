PY=python3
.PHONY: costs film validate smoke narration keyframes shots music assemble clean
film: validate narration keyframes shots music assemble
	@echo "Done: outputs/film_vertical.mp4 and outputs/film_horizontal.mp4"
validate:
	cd pipeline && $(PY) validate.py
smoke:
	cd pipeline && $(PY) smoke_test.py
narration:
	cd pipeline && $(PY) narration.py $(ARGS)
keyframes:
	cd pipeline && $(PY) keyframes.py $(ARGS)
shots:
	cd pipeline && $(PY) shots.py $(ARGS)
music:
	cd pipeline && $(PY) music.py $(ARGS)
assemble:
	cd pipeline && $(PY) assemble.py $(ARGS)
clean:
	rm -rf outputs/narration outputs/keyframes outputs/shots outputs/assemble outputs/film_*.mp4
costs:
	cd pipeline && $(PY) costs.py
