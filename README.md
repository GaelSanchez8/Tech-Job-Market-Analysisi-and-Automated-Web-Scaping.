# Web Scraping de Ofertas en OCC

Proyecto en Python para extraer ofertas laborales desde OCC usando Selenium + BeautifulSoup.

## Requisitos

- Python 3.10+
- Google Chrome o Brave instalado
- ChromeDriver compatible con tu navegador

## Instalacion

1. Crear y activar entorno virtual:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

2. Instalar dependencias:

```bash
pip install -r requirements.txt
```

## Uso

Script principal:

```bash
python scrapping_prueba_presentacion.py
```

Script auxiliar de inspeccion:

```bash
python buscar_clases_occ.py
```

## Nota importante

Actualmente los scripts usan rutas locales fijas para Brave y ChromeDriver. Antes de ejecutar en otra maquina, ajusta estas rutas en los archivos Python.

## Sugerencia para GitHub

Despues de crear el repositorio, puedes ejecutar:

```bash
git init
git add .
git commit -m "Initial commit: OCC scraper"
git branch -M main
git remote add origin <TU_URL_DEL_REPO>
git push -u origin main
```
