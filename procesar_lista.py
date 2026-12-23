import re
import urllib.request
import ssl
from collections import defaultdict

URLS = [
    "https://raw.githubusercontent.com/JMigue85/IPTV-SV/refs/heads/main/IPTVSV.m3u",
    "https://iptv-org.github.io/iptv/languages/spa.m3u",
    "https://www.tdtchannels.com/lists/tv.m3u8",
    "https://www.m3u.cl/lista/total.m3u"
]

EPG_URLS = [
    "https://iptv-epg.org",
    "https://iptv-epg.org",
    "https://iptv-epg.org",
    "https://iptv-epg.org",
    "https://iptv-epg.org",
    "https://iptv-epg.org",
    "https://iptv-epg.org",
    "https://iptv-epg.org",
    "https://iptv-epg.org",
    "https://iptv-epg.org",
    "https://iptv-epg.org",
    "https://iptv-epg.org",
    "https://iptv-epg.org",
    "https://iptv-epg.org",
    "https://iptv-epg.org",
    "https://iptv-epg.org",
    "https://iptv-epg.org",
    "https://tdtchannels.com"
]

# Prioridad 1: Marcas, franquicias y plataformas (nunca van dentro de grupos de país)
MARCAS_PATRONES = [
    ("Pluto TV", r"\bpluto\s*tv\b|plu-"),
    ("FreeTV", r"\bfreetv\b|free\s*tv"),
    ("ViX", r"\bvix\b"),
    ("Rakuten TV", r"\brakuten\b"),
    ("Plex", r"\bplex\b"),
    ("Tubi", r"\btubi\b"),
    ("Canela TV", r"\bcanela\b"),
    ("Samsung TV Plus", r"\bsamsung\b|stvp-"),
    ("LG Channels", r"\blg\s*1\b|lg\s*channels"),
    ("Runtime TV", r"\brun\s*:?\s*time\b"),
    ("HBO", r"\bhbo\b"),
    ("ESPN", r"\bespn\b"),
    ("FOX Sports", r"\bfox\s*sports\b"),
    ("FOX", r"\bfox\b"),
    ("Universal", r"\buniversal\b|studio\s*universal"),
    ("Sony", r"\bsony\b|axn\b"),
    ("Warner", r"\bwarner\b|\btnt\b|\btcm\b|\bspace\b|cartoon\s*network|cartoonito|tooncast|adult\s*swim"),
    ("Disney", r"\bdisney\b|\bstar\s*channel\b|\bfx\b"),
    ("Discovery", r"\bdiscovery\b|animal\s*planet|\btlc\b|investigation\s*discovery|\bhgtv\b|food\s*network"),
    ("Paramount / MTV", r"\bmtv\b|nickelodeon|nick\s*jr|comedy\s*central|\bparamount\b"),
    ("AMC", r"\bamc\b|europa\s*europa|el\s*gourmet|film\s*&\s*arts"),
    ("History / A&E", r"\bhistory\b|\bh2\b|\ba&e\b|\blifetime\b"),
    ("Claro Sports", r"\bclaro\s*sports\b|canal\s*claro|claro\s*cinema|claro\s*musica"),
    ("DSports", r"\bdsports\b|directv\s*sports"),
    ("Win Sports", r"\bwin\s*sports\b|win\+"),
    ("Movistar", r"\bmovistar\b"),
    ("Sky Sports", r"\bsky\s*sports\b"),
    ("DAZN", r"\bdazn\b"),
    ("beIN Sports", r"\bbein\s*sports\b"),
    ("TUDN", r"\btudn\b"),
    ("FIFA+", r"\bfifa\+"),
    ("Telemundo", r"\btelemundo\b"),
    ("Univision", r"\bunivision\b|unimas|galavision"),
    ("VEVO", r"\bvevo\b"),
    ("Stingray", r"\bstingray\b"),
    ("RTVE", r"\brtve\b|\btve\b|la\s*1\b|la\s*2\b|teledeporte|\bclan\b|24h\b")
]

# Prioridad 2: Países (por código ISO, dominio tvg-id o nombre explícito)
PAISES_MAP = {
    "ec": "Ecuador", "ecuador": "Ecuador",
    "ar": "Argentina", "argentina": "Argentina",
    "bo": "Bolivia", "bolivia": "Bolivia",
    "cl": "Chile", "chile": "Chile",
    "co": "Colombia", "colombia": "Colombia",
    "cr": "Costa Rica", "costa rica": "Costa Rica",
    "cu": "Cuba", "cuba": "Cuba",
    "do": "República Dominicana", "dr": "República Dominicana", "dominicana": "República Dominicana",
    "sv": "El Salvador", "salvador": "El Salvador",
    "es": "España", "spain": "España", "españa": "España", "andalucía": "España", "cataluña": "España", "madrid": "España", "galicia": "España", "valenciana": "España", "canarias": "España", "país vasco": "España",
    "gt": "Guatemala", "guatemala": "Guatemala",
    "hn": "Honduras", "honduras": "Honduras",
    "mx": "México", "mexico": "México", "méxico": "México",
    "ni": "Nicaragua", "nicaragua": "Nicaragua",
    "pa": "Panamá", "panama": "Panamá", "panamá": "Panamá",
    "py": "Paraguay", "paraguay": "Paraguay",
    "pe": "Perú", "peru": "Perú", "perú": "Perú",
    "pr": "Puerto Rico", "puerto rico": "Puerto Rico",
    "uy": "Uruguay", "uruguay": "Uruguay",
    "ve": "Venezuela", "venezuela": "Venezuela",
    "us": "Estados Unidos", "usa": "Estados Unidos"
}

# Prioridad 3: Categorías unificadas (elimina UNDEFINED y fusiona idiomas)
CATEGORIAS_PATRONES = [
    ("Música", r"music|música|musicales|radio|fm\b|hits|rock|salsa|cumbia|vallenato|pop|k-?pop"),
    ("Deportes", r"sport|deporte|deportivo|futbol|fútbol|liga|racing|motor|mma|ufc|golf|tennis"),
    ("Cine y Películas", r"movie|cine|película|pelicula|film|horror|terror|western|accion|acción"),
    ("Series y Novelas", r"series|novela|telenovela|drama|comedia|comedy|sitcom"),
    ("Infantil y Anime", r"kid|infantil|anime|animacion|animación|cartoon|toons|peque|baby"),
    ("Noticias", r"news|informativo|noticias|24/7|actualidad"),
    ("Documentales y Cultura", r"documentary|documental|cultura|culture|science|ciencia|nature|naturaleza|historia|history|travel|viajes|outdoor"),
    ("Religión", r"relig|cristo|dios|iglesia|catolic|evangel|jesus|jesús|enlace|ewtn|bethel|mana|maná"),
    ("Educación y Legislativos", r"educa|universidad|legisla|congreso|senado|parlamento|public"),
    ("Entretenimiento y Variedades", r"entertainment|entretenimiento|lifestyle|estilo|fashion|moda|cooking|cocina|shop|family|familia")
]
def descargar_contenido(url):
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=25) as resp:
            return resp.read().decode('utf-8', errors='ignore')
    except Exception as e:
        print(f"Error descargando {url}: {e}")
        return ""

def limpiar_nombre_canal(nombre_crudo):
    # Elimina etiquetas técnicas manteniendo el nombre original del canal
    nombre = re.sub(r'\[.*?\]', '', nombre_crudo)
    nombre = re.sub(r'\((?:1080p|720p|576p|480p|360p|240p|SD|HD|FHD|UHD|4K|Opc\.?\s*\d+|V\d+|Auto|Geo-blocked|Not 24/7|No 24/7|Nacional|Local|ES|EN|PT|LAT|SUB|IA DUB)\)', '', nombre, flags=re.IGNORECASE)
    nombre = re.sub(r'\b(?:HD|SD|FHD|UHD|1080p|720p)\b$', '', nombre.strip(), flags=re.IGNORECASE)
    nombre = re.sub(r'\s+', ' ', nombre).strip(' -|')
    return nombre

def calcular_calidad_stream(canal):
    score = 0
    url = canal['url'].lower()
    raw = canal['raw_name'].lower()
    
    # Preferir HTTPS y dominios CDN sobre IPs crudas con puertos (menos congelamientos)
    if url.startswith("https://"):
        score += 30
    if not re.search(r'http://\d+\.\d+\.\d+\.\d+', url):
        score += 25
    if any(cdn in url for cdn in ['cloudfront', 'akamaized', 'amagi', 'wurl', 'mdstrm', 'rudo.video', 'rtve.es', 'dps.live']):
        score += 20
        
    # Preferir mayor resolución
    if '1080' in raw or 'fhd' in raw:
        score += 15
    elif '720' in raw or 'hd' in raw:
        score += 10
        
    # Penalizar enlaces de YouTube/Twitch/Dailymotion si hay m3u8 directo disponible
    if any(web in url for web in ['youtube.com', 'twitch.tv', 'dailymotion.com', 'kick.com']):
        score -= 40
    if 'inestable' in raw:
        score -= 50
    return score

def clasificar_canal(canal):
    texto_busqueda = f"{canal['clean_name']} {canal['tvg_id']} {canal['orig_group']}".lower()
    
    # 1. Prioridad máxima: Marca o Plataforma
    for marca, patron in MARCAS_PATRONES:
        if re.search(patron, texto_busqueda, re.IGNORECASE):
            return ("MARCA", marca)
            
    # 2. Segunda prioridad: País (por extensión @xx, .xx o nombre en grupo/título)
    match_id = re.search(r'[\.@]([a-z]{2})(?:@|$|\b)', canal['tvg_id'].lower())
    if match_id:
        codigo = match_id.group(1)
        if codigo in PAISES_MAP:
            return ("PAIS", PAISES_MAP[codigo])
            
    for clave, pais in PAISES_MAP.items():
        if re.search(rf'\b{re.escape(clave)}\b', canal['orig_group'].lower()):
            return ("PAIS", pais)
        if re.search(rf'\({re.escape(clave)}\)', canal['raw_name'].lower()):
            return ("PAIS", pais)

    # 3. Tercera prioridad: Categoría técnica (reemplaza Undefined)
    for cat, patron in CATEGORIAS_PATRONES:
        if re.search(patron, texto_busqueda, re.IGNORECASE):
            return ("CATEGORIA", cat)
            
    # 4. Sin grupo identificable -> General
    return ("GENERAL", "General")
def parsear_listas():
    canales_por_url = {}
    
    for url in URLS:
        contenido = descargar_contenido(url)
        lineas = contenido.splitlines()
        extinf_actual = None
        extras = []
        
        for linea in lineas:
            linea = linea.strip()
            if not linea:
                continue
            if linea.startswith("#EXTINF:"):
                extinf_actual = linea
                extras = []
            elif linea.startswith("#EXTVLCOPT:") or linea.startswith("#KODIPROP:"):
                extras.append(linea)
            elif not linea.startswith("#") and extinf_actual:
                stream_url = linea
                # Deduplicación exacta por URL
                if stream_url in canales_por_url:
                    extinf_actual = None
                    continue
                
                tvg_id = re.search(r'tvg-id="([^"]*)"', extinf_actual)
                tvg_logo = re.search(r'tvg-logo="([^"]*)"', extinf_actual)
                group_title = re.search(r'group-title="([^"]*)"', extinf_actual)
                raw_name = extinf_actual.split(",")[-1].strip()
                
                canal_obj = {
                    'tvg_id': tvg_id.group(1) if tvg_id else "",
                    'tvg_logo': tvg_logo.group(1) if tvg_logo else "",
                    'orig_group': group_title.group(1) if group_title else "",
                    'raw_name': raw_name,
                    'clean_name': limpiar_nombre_canal(raw_name),
                    'extras': extras,
                    'url': stream_url
                }
                canales_por_url[stream_url] = canal_obj
                extinf_actual = None
                
    return list(canales_por_url.values())

def construir_lista_final():
    todos = parsear_listas()
    
    # Deduplicación por nombre limpio dejando la señal más estable
    mejores_por_nombre = {}
    logos_respaldo = {}
    ids_respaldo = {}
    
    for c in todos:
        clave = re.sub(r'[^a-z0-9]', '', c['clean_name'].lower())
        if not clave:
            clave = c['url']
            
        if c['tvg_logo'] and clave not in logos_respaldo:
            logos_respaldo[clave] = c['tvg_logo']
        if c['tvg_id'] and clave not in ids_respaldo:
            ids_respaldo[clave] = c['tvg_id']
            
        if clave not in mejores_por_nombre:
            mejores_por_nombre[clave] = c
        else:
            if calcular_calidad_stream(c) > calcular_calidad_stream(mejores_por_nombre[clave]):
                mejores_por_nombre[clave] = c

    # Asignar logos y EPG IDs rescatados de duplicados si la mejor señal no los tenía
    agrupados = defaultdict(list)
    for clave, c in mejores_por_nombre.items():
        if not c['tvg_logo'] and clave in logos_respaldo:
            c['tvg_logo'] = logos_respaldo[clave]
        if not c['tvg_id'] and clave in ids_respaldo:
            c['tvg_id'] = ids_respaldo[clave]
            
        tipo, grupo = clasificar_canal(c)
        agrupados[(tipo, grupo)].append(c)

    # Aplicar mínimo de 10 canales (excepción: Ecuador, Países o Marcas principales)
    grupos_finales = defaultdict(list)
    for (tipo, grupo), lista_canales in agrupados.items():
        if tipo == "CATEGORIA" and len(lista_canales) < 10:
            grupos_finales[("GENERAL", "General")].extend(lista_canales)
        else:
            grupos_finales[(tipo, grupo)].extend(lista_canales)

    # Limitar a máximo 100 grupos fusionando los más pequeños en General
    if len(grupos_finales) > 100:
        orden_tamano = sorted(grupos_finales.items(), key=lambda x: len(x[1]), reverse=True)
        seleccionados = dict(orden_tamano[:99])
        for k, v in orden_tamano[99:]:
            seleccionados[("GENERAL", "General")].extend(v)
        grupos_finales = seleccionados

    # Ordenamiento solicitado:
    # 1. Ecuador -> 2. Países (A-Z) -> 3. Marcas (A-Z) -> 4. Categorías (A-Z) -> 5. General
    def clave_orden_grupo(item):
        tipo, nombre = item[0]
        if nombre == "Ecuador":
            return (0, "")
        elif tipo == "PAIS":
            return (1, nombre)
        elif tipo == "MARCA":
            return (2, nombre)
        elif tipo == "CATEGORIA":
            return (3, nombre)
        else:
            return (4, nombre)

    grupos_ordenados = sorted(grupos_finales.items(), key=clave_orden_grupo)

    # Generar archivo M3U
    epg_str = ",".join(EPG_URLS)
    salida = [f'#EXTM3U x-tvg-url="{epg_str}"']
    
    for (tipo, grupo_nombre), canales in grupos_ordenados:
        canales.sort(key=lambda x: x['clean_name'].lower())
        for c in canales:
            atributos = []
            if c['tvg_id']:
                atributos.append(f'tvg-id="{c["tvg_id"]}"')
            if c['tvg_logo']:
                atributos.append(f'tvg-logo="{c["tvg_logo"]}"')
            atributos.append(f'group-title="{grupo_nombre}"')
            
            attr_str = " ".join(atributos)
            salida.append(f'#EXTINF:-1 {attr_str},{c["clean_name"]}')
            for extra in c['extras']:
                salida.append(extra)
            salida.append(c['url'])

    with open("lista_unificada.m3u", "w", encoding="utf-8") as f:
        f.write("\n".join(salida))

if __name__ == "__main__":
    construir_lista_final()
