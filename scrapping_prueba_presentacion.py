# ============================================================================
# 🤖 WEB SCRAPING AUTOMÁTICO DE OFERTAS LABORALES EN OCC.COM.MX
# ============================================================================
# Este programa extrae información de empleos de forma automática
# Lo que antes tomaría HORAS copiando y pegando, ¡ahora toma MINUTOS!
# ============================================================================

# ----------------------------------------------------------------------------
# 📦 PASO 1: IMPORTAR LAS HERRAMIENTAS NECESARIAS
# ----------------------------------------------------------------------------
from selenium import webdriver                        # Controla el navegador automáticamente
from selenium.webdriver.chrome.service import Service # Gestiona el driver del navegador
from selenium.webdriver.chrome.options import Options # Configura opciones del navegador
from bs4 import BeautifulSoup                        # Lee y analiza el HTML de las páginas
from selenium.webdriver.common.by import By          # Localiza elementos en la página
import pandas as pd                                  # Organiza los datos en tablas
import time                                          # Controla pausas y tiempos de espera
import re                                            # Busca patrones en texto (expresiones regulares)

# ----------------------------------------------------------------------------
# ⚙️ PASO 2: CONFIGURAR EL NAVEGADOR AUTOMATIZADO
# ----------------------------------------------------------------------------
print("\n" + "="*70)
print("🚀 INICIANDO WEB SCRAPER DE OFERTAS LABORALES")
print("="*70)

# Configurar opciones para que el navegador funcione correctamente
chrome_options = Options()
chrome_options.binary_location = "/usr/bin/brave-browser"  # Ruta del navegador Brave
chrome_options.add_argument("--disable-blink-features=AutomationControlled")  # Evita detección
chrome_options.add_argument("--window-size=1920,1080")  # Tamaño de ventana
chrome_options.page_load_strategy = "eager"  # Carga rápida de páginas

# Inicializar el navegador automatizado
service = Service("/home/gael-sanchez/chromedriver/chromedriver-linux64/chromedriver")
driver = webdriver.Chrome(service=service, options=chrome_options)
driver.set_page_load_timeout(30)  # Tiempo máximo de espera: 30 segundos

print("✅ Navegador configurado correctamente")
print("="*70)

# ----------------------------------------------------------------------------
# 🎯 PASO 3: DEFINIR QUÉ TRABAJOS QUEREMOS BUSCAR
# ----------------------------------------------------------------------------
# Lista de términos que buscaremos en OCC.com.mx
terminos_busqueda = [
    "cientifico-de-datos",          # 👨‍🔬 Científico de Datos
    "analista-de-datos",            # 📊 Analista de Datos
    "big-data",                     # 💾 Big Data
    "ingeniero-de-software",        # 💻 Ingeniero de Software
    "desarrollador-de-software",    # 🔧 Desarrollador de Software
    "full-stack"                    # 🌐 Full Stack
]  

print(f"\n📋 Buscaremos {len(terminos_busqueda)} tipos de empleos diferentes")
print("   Términos:", ", ".join(terminos_busqueda))

# ----------------------------------------------------------------------------
# 📊 PREPARAR ESTRUCTURAS PARA ALMACENAR DATOS
# ----------------------------------------------------------------------------
datos_totales = []           # 📦 Lista que guardará TODAS las ofertas extraídas
ids_procesados = set()       # 🔐 Registro de ofertas ya procesadas (evita duplicados)

# ============================================================================
# 🔧 PASO 4: FUNCIONES INTELIGENTES PARA EXTRAER INFORMACIÓN
# ============================================================================
# Estas funciones analizan el texto y extraen datos específicos automáticamente

def extraer_experiencia(texto):
    """
    🎯 Función: Extrae años de experiencia requeridos
    
    Ejemplo: "Se requieren 3 años de experiencia" → devuelve "3"
    """
    # Patrones de búsqueda (diferentes formas de expresar años de experiencia)
    patrones = [
        r'(\d+)\s*(?:años|anos|year)',     # Encuentra: "3 años", "5 years"
        r'experiencia\D{0,30}(\d+)',       # Encuentra: "Experiencia de mínimo 3"
        r'(\d+)\s*\+',                     # Encuentra: "3+" (asumiendo años)
    ]
    
    # Buscar cada patrón en el texto
    for patron in patrones:
        match = re.search(patron, texto.lower())
        if match:
            return match.group(1)  # Devuelve el número encontrado
        
    return "No especificado"  # Si no encuentra nada


def extraer_lenguaje(texto):
    """
    🐍 Función: Detecta lenguajes de programación requeridos
    
    Busca: Python, R, o ambos
    También detecta otros lenguajes comunes
    """
    texto_lower = texto.lower()
    
    # ¿Menciona Python?
    tiene_python = "python" in texto_lower
    
    # ¿Menciona R? (debe ser cuidadoso, "r" es una letra común)
    patrones_r = [
        r'\br\b',              # Palabra completa "r"
        r'\br,',               # "r" seguida de coma: "Python, R,"
        r'\br\.',              # "r" seguida de punto: "Python, R."
        r'\(r\)',              # Entre paréntesis: "(R)"
        r'lenguaje\s+r',       # "lenguaje r"
        r'/r/',                # Con barras: "/R/"
    ]
    
    tiene_r = False
    for patron in patrones_r:
        if re.search(patron, texto_lower):
            tiene_r = True
            break
    
    # Clasificar según lo encontrado
    if tiene_python and tiene_r:
        return "Ambos"
    elif tiene_python:
        return "Python"
    elif tiene_r:
        return "R"
    
    # Buscar otros lenguajes comunes
    palabras_clave = ["sql", 'java', 'scala', 'c++', 'julia', 'matlab', 'sas', 'programación', 'lenguaje']
    for palabra in palabras_clave:
        if palabra in texto_lower:
            return "Otro"
            
    return "No especificado"


def extraer_espacio_trabajo(soup_detalle):
    """
    🏠 Función: Identifica modalidad de trabajo
    
    Detecta si el trabajo es: Remoto, Presencial o Híbrido
    """
    try:
        # Buscar en todos los divs del panel de detalle
        divs = soup_detalle.find_all('div')
        
        for div in divs:
            texto = div.get_text().lower()
            
            # Buscar palabras clave específicas
            if 'remoto' in texto and 'presencial' not in texto:
                return "Remoto"
            elif 'híbrido' in texto or 'hibrido' in texto or ('remoto' in texto and 'presencial' in texto):
                return "Híbrido"
            elif 'presencial' in texto and 'remoto' not in texto:
                return "Presencial"
    except:
        pass
    
    return "No especificado"


# ----------------------------------------------------------------------------
# 🔄 CONFIGURACIÓN DE REINICIO AUTOMÁTICO
# ----------------------------------------------------------------------------
# Para evitar que el navegador se sobrecargue, lo reiniciamos periódicamente
contador_paginas = 0                  # Lleva la cuenta de páginas procesadas
max_paginas_antes_reinicio = 12       # Reinicia cada 12 páginas
# ============================================================================
# 🚀 PASO 5: PROCESO PRINCIPAL DE WEB SCRAPING
# ============================================================================
# Este bloque try-except protege el código de errores inesperados
try:
    # -----------------------------------------------------------------------
    # 🔁 BUCLE PRINCIPAL: Iterar por cada término de búsqueda
    # -----------------------------------------------------------------------
    for termino in terminos_busqueda:
        print(f"\n{'='*70}")
        print(f"🔍 BÚSQUEDA ACTIVA: {termino.upper().replace('-', ' ')}")
        print(f"{'='*70}")        

        # Construir la URL base para este término
        base_url = f"https://www.occ.com.mx/empleos/de-{termino}/?page="
        ofertas_vistas_termino = set()  # Registro de ofertas vistas en este término

        # -----------------------------------------------------------------------
        # 📄 BUCLE SECUNDARIO: Iterar por cada página (1 a 12)
        # -----------------------------------------------------------------------
        for page in range(1, 13):
            url = f"{base_url}{page}"
            print(f"\n   📄 Cargando página {page}/12 de '{termino}'...")

            # Intentar cargar la página
            try:
                driver.get(url)  # 🌐 Navegar a la URL
                time.sleep(8)    # ⏳ Esperar 8 segundos para que cargue completamente
                print(f"   ✅ Página cargada exitosamente")
            except Exception as e:
                print(f"   ❌ Error cargando página {page}: {e}")
                print(f"   ⏭️  Saltando a la siguiente página...")
                continue

            # -----------------------------------------------------------
            # 🔍 EXTRAER EL HTML DE LA PÁGINA
            # -----------------------------------------------------------
            html = driver.page_source  # Obtiene todo el código HTML de la página
            soup = BeautifulSoup(html, "html.parser")  # Lo convierte en un objeto analizable

            # -----------------------------------------------------------
            # 🎯 BUSCAR TODAS LAS TARJETAS DE OFERTAS EN LA PÁGINA
            # -----------------------------------------------------------
            # Cada oferta está en un div con el atributo 'data-offers-grid-offer-item-container'
            ofertas = soup.find_all('div', attrs={'data-offers-grid-offer-item-container': ''})
            print(f"   🔢 Ofertas detectadas en esta página: {len(ofertas)}")
            
            # -----------------------------------------------------------
            # ⚠️ VERIFICACIÓN 1: ¿La página está vacía?
            # -----------------------------------------------------------
            if len(ofertas) == 0:
                print(f"   🚫 No hay más ofertas disponibles")
                print(f"   🏁 Fin de resultados para '{termino}'")
                break  # Salir del bucle de páginas
            
            # -----------------------------------------------------------
            # ⚠️ VERIFICACIÓN 2: ¿Son ofertas repetidas?
            # -----------------------------------------------------------
            ids_pagina = {oferta.get('data-id') for oferta in ofertas if oferta.get('data-id')}
            if ids_pagina.issubset(ofertas_vistas_termino):
                print(f"   🔁 Todas las ofertas ya fueron procesadas")
                print(f"   🏁 Fin de resultados para '{termino}'")
                break  # Salir del bucle de páginas
            
            # Actualizar el registro de ofertas vistas
            ofertas_vistas_termino.update(ids_pagina)
            print(f"   ✅ Ofertas nuevas listas para procesar: {len(ofertas)}")
            
            # -----------------------------------------------------------
            # 🔄 PROCESAR CADA OFERTA INDIVIDUALMENTE
            # -----------------------------------------------------------
            for idx in range(len(ofertas)):
                try:
                    # Recargar las tarjetas (el DOM puede cambiar después de hacer clic)
                    tarjetas_selenium = driver.find_elements(By.CSS_SELECTOR, "div[data-offers-grid-offer-item-container]")
                    
                    # Verificar que la tarjeta aún existe
                    if idx >= len(tarjetas_selenium):
                        print(f"   ⏭️  Saltando oferta {idx+1} (no encontrada)")
                        continue
                    
                    tarjeta = tarjetas_selenium[idx]
                    
                    # Verificar si esta oferta ya fue procesada (evitar duplicados)
                    data_id = tarjeta.get_attribute("data-id")
                    if data_id and data_id in ids_procesados:
                        print(f"   🔁 Oferta {data_id} ya procesada, saltando...")
                        continue
                    
                    # Marcar como procesada
                    if data_id:
                        ids_procesados.add(data_id)

                    # -----------------------------------------------
                    # 📝 EXTRAER INFORMACIÓN BÁSICA DE LA TARJETA
                    # -----------------------------------------------
                    html_tarjeta = tarjeta.get_attribute('outerHTML')
                    soup_tarjeta = BeautifulSoup(html_tarjeta, 'html.parser')
                    
                    # 🏷️ Título del puesto
                    titulo = soup_tarjeta.find('h2', class_='text-grey-900')
                    titulo_texto = titulo.text.strip() if titulo else "No disponible"
                    
                    # 💰 Salario ofrecido
                    salario = soup_tarjeta.find("span", string=re.compile(r'\$|Mensual'))
                    if not salario:
                        salario = soup_tarjeta.find("span", class_="font-base")
                    salario_texto = salario.text.strip() if salario else "No mostrado"
                    
                    # 📍 Ubicación del trabajo
                    ubicacion = soup_tarjeta.find("p", class_="text-grey-900")
                    ubicacion_texto = ubicacion.text.strip() if ubicacion else "No especificado"
                    
                    # -----------------------------------------------
                    # 🖱️ HACER CLIC EN LA OFERTA
                    # -----------------------------------------------
                    # Desplazar la tarjeta al centro de la pantalla
                    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", tarjeta)
                    time.sleep(0.5)  # Pausa breve para el scroll
                    
                    # Hacer clic en la tarjeta
                    driver.execute_script("arguments[0].click();", tarjeta)
                    time.sleep(2)  # ⏳ Esperar a que cargue el panel de detalles
                    
                    # -----------------------------------------------
                    # 📋 EXTRAER DETALLES DEL PANEL LATERAL
                    # -----------------------------------------------
                    try:
                        # Localizar el panel de detalles que aparece al hacer clic
                        panel_detalle = driver.find_element(By.ID, "job-detail-container")
                        html_detalle = panel_detalle.get_attribute('innerHTML')
                        soup_detalle = BeautifulSoup(html_detalle, 'html.parser')
                        
                        descripcion_completa = ""
                        
                        # Estrategia 1: Buscar en el div principal de descripción
                        descripcion_div = soup_detalle.find('div', class_='break-words')
                        if descripcion_div:
                            descripcion_completa = descripcion_div.get_text(" ", strip=True)
                        
                        # Estrategia 2: Si no encuentra, buscar en listas (viñetas)
                        if not descripcion_completa:
                            bullets = soup_detalle.find_all('li')
                            if bullets:
                                descripcion_completa = " ".join([li.text.strip() for li in bullets])
                        
                        # Estrategia 3: Último recurso - extraer todo el texto
                        if not descripcion_completa:
                            descripcion_completa = soup_detalle.get_text(" ", strip=True)
                        
                        # -----------------------------------------------
                        # 🤖 APLICAR FUNCIONES INTELIGENTES DE EXTRACCIÓN
                        # -----------------------------------------------
                        experiencia = extraer_experiencia(descripcion_completa)
                        lenguaje = extraer_lenguaje(descripcion_completa)
                        espacio_trabajo = extraer_espacio_trabajo(soup_detalle)

                    except Exception as e:
                        # Si falla la extracción de detalles, usar valores por defecto
                        print(f"   ⚠️ Error al leer panel de detalles: {str(e)[:50]}...")
                        descripcion_completa = ""
                        experiencia = "No especificado"
                        lenguaje = "No especificado"
                        espacio_trabajo = "No especificado"
                    
                    # -----------------------------------------------
                    # 💾 GUARDAR LOS DATOS EXTRAÍDOS
                    # -----------------------------------------------
                    datos_totales.append({
                        "tipo_busqueda": termino,
                        "puesto": titulo_texto,
                        "salario": salario_texto,
                        "ubicacion": ubicacion_texto,
                        "experiencia_años": experiencia,
                        "lenguaje": lenguaje,
                        "espacio_trabajo": espacio_trabajo,
                        "pagina": page
                    })
                    
                    # Mostrar progreso en consola
                    print(f"      ✅ [{idx+1}/{len(ofertas)}] {titulo_texto[:30]}...")
                    print(f"         💼 Experiencia: {experiencia} años | 🐍 Lenguaje: {lenguaje} | 🏠 {espacio_trabajo}")
                    
                except Exception as e:
                    print(f"      ❌ Error procesando oferta {idx+1}: {str(e)[:50]}...")
                    continue
            
            # Pausa breve entre páginas (ser respetuoso con el servidor)
            time.sleep(2)

            # -----------------------------------------------
            # 🔄 SISTEMA DE REINICIO AUTOMÁTICO
            # -----------------------------------------------
            # Cada 12 páginas, reiniciamos el navegador para liberar memoria
            contador_paginas += 1
            if contador_paginas >= max_paginas_antes_reinicio:
                print(f"\n   🔄 REINICIANDO NAVEGADOR (optimización de memoria)")
                driver.quit()
                time.sleep(3)
                driver = webdriver.Chrome(service=service, options=chrome_options)
                driver.set_page_load_timeout(30)
                contador_paginas = 0
                print(f"   ✅ Navegador reiniciado correctamente")

        # -------------------------------------------------------
        # 📊 RESUMEN POR TÉRMINO DE BÚSQUEDA
        # -------------------------------------------------------
        ofertas_termino = [d for d in datos_totales if d.get('tipo_busqueda') == termino]
        print(f"\n   📊 SUBTOTAL para '{termino}': {len(ofertas_termino)} ofertas extraídas")
        print(f"   {'─'*66}")
        time.sleep(5)   # Pausa entre términos de búsqueda

    # ========================================================================
    # 🎉 RESUMEN FINAL DE LA EXTRACCIÓN
    # ========================================================================
    print(f"\n{'='*70}")
    print(f"🎉 PROCESO COMPLETADO EXITOSAMENTE")
    print(f"{'='*70}")
    print(f"📊 TOTAL FINAL: {len(datos_totales)} ofertas únicas extraídas")
    print(f"{'='*70}\n")
    
    if len(datos_totales) > 0:
        # ---------------------------------------------------------------
        # 📊 ORGANIZAR DATOS EN UNA TABLA (DataFrame)
        # ---------------------------------------------------------------
        df = pd.DataFrame(datos_totales)
        
        print("╔════════════════════════════════════════════════════════════════════╗")
        print("║                    📈 ESTADÍSTICAS GENERALES                       ║")
        print("╚════════════════════════════════════════════════════════════════════╝\n")
        
        # Vista previa de los datos
        print("🔍 PRIMERAS 10 OFERTAS EXTRAÍDAS:")
        print("─" * 70)
        print(df.head(10).to_string(index=False))
        
        # Estadísticas por tipo de búsqueda
        print(f"\n\n📊 OFERTAS POR TIPO DE BÚSQUEDA:")
        print("─" * 70)
        conteo_busqueda = df['tipo_busqueda'].value_counts()
        for termino, cantidad in conteo_busqueda.items():
            barra = "█" * int(cantidad / 5)  # Barra visual proporcional
            print(f"   {termino:25} | {cantidad:3} ofertas {barra}")
        
        # Estadísticas de lenguajes
        print(f"\n\n🐍 LENGUAJES DE PROGRAMACIÓN REQUERIDOS:")
        print("─" * 70)
        conteo_lenguajes = df['lenguaje'].value_counts()
        for lenguaje, cantidad in conteo_lenguajes.items():
            porcentaje = (cantidad / len(df)) * 100
            print(f"   {lenguaje:20} | {cantidad:3} ofertas ({porcentaje:.1f}%)")
        
        # Estadísticas de experiencia
        print(f"\n\n💼 AÑOS DE EXPERIENCIA REQUERIDOS:")
        print("─" * 70)
        conteo_exp = df['experiencia_años'].value_counts().sort_index()
        for exp, cantidad in conteo_exp.items():
            print(f"   {exp:20} | {cantidad:3} ofertas")
        
        # Estadísticas de modalidad de trabajo
        print(f"\n\n🏠 MODALIDAD DE TRABAJO:")
        print("─" * 70)
        conteo_espacio = df['espacio_trabajo'].value_counts()
        for espacio, cantidad in conteo_espacio.items():
            porcentaje = (cantidad / len(df)) * 100
            print(f"   {espacio:20} | {cantidad:3} ofertas ({porcentaje:.1f}%)")
        
        # ---------------------------------------------------------------
        # 💾 GUARDAR DATOS EN ARCHIVO CSV
        # ---------------------------------------------------------------
        nombre_archivo = "ofertas_completas_occ.csv"
        df.to_csv(nombre_archivo, index=False, encoding="utf-8")
        
        print(f"\n\n{'='*70}")
        print(f"💾 DATOS GUARDADOS EXITOSAMENTE")
        print(f"{'='*70}")
        print(f"📁 Archivo: {nombre_archivo}")
        print(f"📊 Registros: {len(df)} ofertas")
        print(f"📋 Columnas: {', '.join(df.columns)}")
        print(f"{'='*70}\n")
    else:
        print("❌ No se extrajeron datos.")
        print("   Verifica tu conexión a internet o si el sitio web cambió su estructura.\n")

# ============================================================================
# 🔒 BLOQUE FINALLY: LIMPIEZA Y CIERRE
# ============================================================================
# Este bloque SIEMPRE se ejecuta, incluso si hay errores
finally:
    driver.quit()
    print("\n🔴 Navegador cerrado")
    print("✨ Programa finalizado\n")