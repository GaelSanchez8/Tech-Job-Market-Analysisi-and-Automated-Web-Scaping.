from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from bs4 import BeautifulSoup
from selenium.webdriver.common.by import By
import pandas as pd
import time
import re

# Configurar opciones para usar Brave
chrome_options = Options()
chrome_options.binary_location = "/usr/bin/brave-browser"
chrome_options.add_argument("--disable-blink-features=AutomationControlled")
chrome_options.add_argument("--window-size=1920,1080")
chrome_options.page_load_strategy = "eager"

service = Service("/home/gael-sanchez/chromedriver/chromedriver-linux64/chromedriver")
driver = webdriver.Chrome(service=service, options=chrome_options)
driver.set_page_load_timeout(30)

terminos_busqueda = [
    "cientifico-de-datos",
    "analista-de-datos",
    "big-data",
    "ingeniero-de-software",
    "desarrollador-de-software",  
    "full-stack"
]  

datos_totales = []
ids_procesados = set() #Evitar duplicados
        
#Extraer años de experiencia
def extraer_experiencia(texto):
    # Busca números cercanos a la palabra "años" o "experiencia"
    patrones = [
        r'(\d+)\s*(?:años|anos|year)',           # "3 años"
        r'experiencia\D{0,30}(\d+)',             # "Experiencia de mínimo 3..."
        r'(\d+)\s*\+',                           # "3+ (asumiendo años)"
    ]
    
    for patron in patrones:
        match = re.search(patron, texto.lower())
        if match:
            return match.group(1)
        
    return "No especificado"

#Sacar el lenguaje
def extraer_lenguaje(texto):
    texto_lower = texto.lower()
    tiene_python = "python" in texto_lower
    
    # Buscar R con mayor precisión
    # Busca: " r,", " r.", " r ", "r)", "(r", "/r/", "lenguaje r"
    patrones_r = [
        r'\br\b',  # palabra completa "r"
        r'\br,',   # "r" seguida de coma
        r'\br\.',  # "r" seguida de punto
        r'\(r\)',  # (r)
        r'lenguaje\s+r',  # "lenguaje r"
        r'/r/',    # /r/
    ]
    
    tiene_r = False
    for patron in patrones_r:
        if re.search(patron, texto_lower):
            tiene_r = True
            break
    
    # Lógica de las 4 opciones
    if tiene_python and tiene_r:
        return "Ambos"
    elif tiene_python:
        return "Python"
    elif tiene_r:
        return "R"
    
    # En caso de que use otros lenguajes
    palabras_clave = ["sql", 'java', 'scala', 'c++', 'julia', 'matlab', 'sas', 'programación', 'lenguaje']
    for palabra in palabras_clave:
        if palabra in texto_lower:
            return "Otro"
            
    return "No especificado"

def extraer_espacio_trabajo(soup_detalle):
    """
    Extrae el tipo de espacio de trabajo desde el panel de detalle lateral
    Busca el texto "Remoto", "Presencial" o "Híbrido" en la descripción
    """
    try:
        # Buscar todos los divs del panel de detalle
        divs = soup_detalle.find_all('div')
        
        for div in divs:
            texto = div.get_text().lower()
            
            # Buscar las palabras clave específicas
            if 'remoto' in texto and 'presencial' not in texto:
                return "Remoto"
            elif 'híbrido' in texto or 'hibrido' in texto or ('remoto' in texto and 'presencial' in texto):
                return "Híbrido"
            elif 'presencial' in texto and 'remoto' not in texto:
                return "Presencial"
    except:
        pass
    
    return "No especificado"

contador_paginas = 0
max_paginas_antes_reinicio = 12
#try es para que el codigo se ejecute incluso si hay un error
try:
    for termino in terminos_busqueda:
        print(f"\n{'='*60}")
        print(f"🔍 BÚSQUEDA: {termino.upper()}")
        print(f"{'='*60}")        

        base_url = f"https://www.occ.com.mx/empleos/de-{termino}/?page="
        ofertas_vistas_termino = set()  # ← Corregido nombre de variable

        for page in range(1, 13):
            url = f"{base_url}{page}"
            print(f"\n Cargando página {page} de {termino}...")

            try:
                driver.get(url)
                time.sleep(8)
            except Exception as e:
                print(f"Error cargando pagina {page}: {e}")
                print("Saltando pagina")

            # Obtiene el HTML y lo convierte a BeautifulSoup
            html = driver.page_source
            soup = BeautifulSoup(html, "html.parser")

            # Buscar las tarjetas de las ofertas
            ofertas = soup.find_all('div', attrs={'data-offers-grid-offer-item-container': ''})
            print(f"   Ofertas encontradas: {len(ofertas)}")
            
            # ✅ Detectar página vacía
            if len(ofertas) == 0:
                print(f"   ⚠️ No hay ofertas. Fin de resultados para '{termino}'.")
                break  # ← CORRECCIÓN: Agregué break
            
            # ✅ Detectar ofertas repetidas
            ids_pagina = {oferta.get('data-id') for oferta in ofertas if oferta.get('data-id')}
            if ids_pagina.issubset(ofertas_vistas_termino):
                print(f"   ⚠️ Ofertas repetidas. Fin de resultados para '{termino}'.")
                break
            ofertas_vistas_termino.update(ids_pagina)
            
            print(f"   ✅ Ofertas encontradas: {len(ofertas)}")
            
            # Procesar cada oferta
            for idx in range(len(ofertas)):
                try:
                    # Volver a buscar las tarjetas (importante: el DOM puede cambiar)
                    tarjetas_selenium = driver.find_elements(By.CSS_SELECTOR, "div[data-offers-grid-offer-item-container]")
                    
                    if idx >= len(tarjetas_selenium):
                        print(f"   Saltando oferta {idx+1} (no encontrada)")
                        continue
                    
                    tarjeta = tarjetas_selenium[idx]
                    
                    #verificar si esta oferta ya fue procesada para evitar duplicados
                    data_id = tarjeta.get_attribute("data-id")  # ← Corregido: data-id, no data_id
                    if data_id and data_id in ids_procesados:
                        print(f"Oferta {data_id} ya procesada, saltando...")
                        continue
                    #Marcar que fue procesada
                    if data_id:
                        ids_procesados.add(data_id)

                    # Extraer datos básicos ANTES de hacer clic (usando BeautifulSoup en la tarjeta actual)
                    html_tarjeta = tarjeta.get_attribute('outerHTML')
                    soup_tarjeta = BeautifulSoup(html_tarjeta, 'html.parser')
                    
                    # Título
                    titulo = soup_tarjeta.find('h2', class_='text-grey-900')
                    titulo_texto = titulo.text.strip() if titulo else "No disponible"
                    
                    # Salario
                    salario = soup_tarjeta.find("span", string=re.compile(r'\$|Mensual'))
                    if not salario:
                        salario = soup_tarjeta.find("span", class_="font-base")
                    salario_texto = salario.text.strip() if salario else "No mostrado"
                    
                    # Ubicación
                    ubicacion = soup_tarjeta.find("p", class_="text-grey-900")
                    ubicacion_texto = ubicacion.text.strip() if ubicacion else "No especificado"
                    
                    # Hacer scroll a la tarjeta y hacer clic
                    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", tarjeta)
                    time.sleep(0.5)
                    driver.execute_script("arguments[0].click();", tarjeta)
                    time.sleep(2)  # Esperar a que cargue el panel lateral
                    
                    # Buscar el panel de detalle (lado derecho)
                    try:
                        panel_detalle = driver.find_element(By.ID, "job-detail-container")
                        html_detalle = panel_detalle.get_attribute('innerHTML')
                        soup_detalle = BeautifulSoup(html_detalle, 'html.parser')
                        
                        descripcion_completa = ""
                        
                        # 1. Buscar en el div principal de descripción
                        descripcion_div = soup_detalle.find('div', class_='break-words')
                        if descripcion_div:
                            # Extraer todo el texto del div
                            descripcion_completa = descripcion_div.get_text(" ", strip=True)
                        
                        # 2. Si no encuentra, buscar en listas (bullets)
                        if not descripcion_completa:
                            bullets = soup_detalle.find_all('li')
                            if bullets:
                                descripcion_completa = " ".join([li.text.strip() for li in bullets])
                        
                        # 3. Último recurso: tomar párrafos
                        if not descripcion_completa:
                            descripcion_completa = soup_detalle.get_text(" ", strip=True)
                        
                        # Aplicar tus funciones
                        experiencia = extraer_experiencia(descripcion_completa)
                        lenguaje = extraer_lenguaje(descripcion_completa)
                        espacio_trabajo = extraer_espacio_trabajo(soup_detalle)

                    except Exception as e:
                        print(f"   ⚠️ Error leyendo panel: {e}")
                        descripcion_completa = ""
                        experiencia = "No especificado"
                        lenguaje = "No especificado"
                        espacio_trabajo = "No especificado"
                    
                    # Guardar datos
                    datos_totales.append({
                        "tipo_busqueda": termino,  # ← Corregido: tipo_busqueda (sin 's')
                        "puesto": titulo_texto,
                        "salario": salario_texto,
                        "ubicacion": ubicacion_texto,
                        "experiencia_años": experiencia,
                        "lenguaje": lenguaje,
                        "espacio_trabajo": espacio_trabajo,
                        "pagina": page
                    })
                    
                    print(f"    [{idx+1}] {titulo_texto[:25]}... | Exp: {experiencia} | Leng: {lenguaje} | Espacio: {espacio_trabajo}")
                    
                except Exception as e:
                    print(f"    Error en oferta {idx+1}: {e}")
                    continue
            
            time.sleep(2)

            contador_paginas += 1
            if contador_paginas >= max_paginas_antes_reinicio:
                print("REINICIANDO NAVEGADOR")
                driver.quit()
                time.sleep(3)
                driver = webdriver.Chrome(service=service, options=chrome_options)
                driver.set_page_load_timeout(30)
                contador_paginas = 0

        ofertas_termino = [d for d in datos_totales if d.get('tipo_busqueda') == termino]
        print(f"\n    Subtotal de '{termino}': {len(ofertas_termino)} ofertas")
        time.sleep(5)   # Pausa entre términos

    print(f"\n{'='*60}")
    print(f" TOTAL FINAL: {len(datos_totales)} ofertas únicas")
    print(f"{'='*60}")
    
    if len(datos_totales) > 0:
        df = pd.DataFrame(datos_totales)
        
        print("\nPrimeras 10 ofertas:")
        print(df.head(10))
        
        print("\n Ofertas por tipo de búsqueda:")
        print(df['tipo_busqueda'].value_counts())
        
        print("\n Estadísticas de lenguajes:")
        print(df['lenguaje'].value_counts())
        
        print("\nEstadísticas de experiencia:")
        print(df['experiencia_años'].value_counts())
        
        print("\n Estadísticas de espacio de trabajo:")
        print(df['espacio_trabajo'].value_counts())
        
        # Guardar en CSV
        df.to_csv("ofertas_completas_occ.csv", index=False, encoding="utf-8")
        print("\nDatos guardados en 'ofertas_completas_occ.csv'")
    else:
        print("No se extrajeron datos.")

finally:
    driver.quit()
    print("Navegador cerrado")