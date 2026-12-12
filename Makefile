.PHONY: test api
api:
	cd backend && uvicorn app.main:app --reload

test:
	cd backend && pytest -q
