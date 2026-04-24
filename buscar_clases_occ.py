from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from bs4 import BeautifulSoup
import time

chrome_options = Options()
chrome_options.binary_location = "/usr/bin/brave-browser"

service = webdriver.chrome.service.Service("/home/gael-sanchez/chromedriver/chromedriver-linux64/chromedriver")
driver = webdriver.Chrome(service=service, options=chrome_options)

try:
    url = "https://www.occ.com.mx/empleos/de-cientifico-de-datos/?page=1"
    driver.get(url)
    time.sleep(3)
    
    html = driver.page_source
    soup = BeautifulSoup(html, 'html.parser')
    
    # Guardar HTML completo
    with open('debug_occ.html', 'w', encoding='utf-8') as f:
        f.write(html)
    
    print("HTML guardado en debug_occ.html")
    
    # Busca de diferentes formas
    print("\n--- Buscando títulos de otras formas ---")
    
    # Forma 1: Todos los <p>
    todos_p = soup.find_all('p')
    print(f"Total <p>: {len(todos_p)}")
    
    # Forma 2: <p> que contengan "Cientifico"
    cientifico = [p for p in todos_p if 'cientifico' in p.text.lower() or 'datos' in p.text.lower()]
    print(f"<p> con 'cientifico' o 'datos': {len(cientifico)}")
    for p in cientifico[:5]:
        print(f"  - {p}")
    
    # Forma 3: Buscar por clase específica
    ofertas = soup.find_all(class_='box_detail')
    print(f"Elementos con clase 'box_detail': {len(ofertas)}")
    
    # Forma 4: Cualquier elemento con atributo data-
    elementos_data = soup.find_all(attrs={'data-offers-grid-detail-container': True})
    print(f"Elementos con data-offers-grid-detail-container: {len(elementos_data)}")

finally:
    driver.quit()