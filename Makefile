.PHONY: install run test train index export docker check e2e
install:        ## runtime dependencies only
	pip install -r requirements.txt
run:            ## start the web app on http://localhost:8000
	python -m app.server
test:           ## unit + API tests
	python -m unittest discover -s tests -v
train:          ## retrain + evaluate the model (needs data/ and requirements-train.txt)
	python ml/train_evaluate.py --data data/train-00000-of-00001.parquet
export:        ## export the trained model to the light numpy format used by the app
	python ml/export_lite.py
index:          ## rebuild the job index used by the app
	python ml/build_job_index.py --data data/train-00000-of-00001.parquet
docker:         ## build and run with Docker
	docker compose up --build
check:         ## pre-deploy check of the Vercel bundle
	python tools/check_vercel_bundle.py
e2e:            ## browser test + screenshots (server must be running)
	python tools/e2e_and_screenshots.py
