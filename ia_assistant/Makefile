.PHONY: help build up down logs shell

help:
	@echo "Commandes disponibles:"
	@echo "  make build    - Construire les images Docker"
	@echo "  make up       - Démarrer les conteneurs"
	@echo "  make down     - Arrêter les conteneurs"
	@echo "  make logs     - Voir les logs"
	@echo "  make shell    - Ouvrir un shell Django"

build:
	docker-compose build

up:
	docker-compose up -d
	@echo "✅ Application démarrée sur http://localhost:8000"

down:
	docker-compose down

logs:
	docker-compose logs -f

shell:
	docker-compose exec web python manage.py shell

migrate:
	docker-compose exec web python manage.py migrate

createsuperuser:
	docker-compose exec web python manage.py createsuperuser

restart:
	docker-compose restart
