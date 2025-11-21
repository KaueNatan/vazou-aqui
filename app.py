from flask import Flask, render_template, request, jsonify
from api import erome_api
import logging
import os
from datetime import datetime
import threading
from time import time

# Configuração
app = Flask(__name__)
app.config['JSON_SORT_KEYS'] = False

# Sistema de cache em memória (thread-safe)
class SearchCache:
    def __init__(self, ttl_seconds=600, max_size=50):
        self.cache = {}
        self.ttl = ttl_seconds
        self.max_size = max_size
        self.lock = threading.Lock()
    
    def get(self, key):
        with self.lock:
            if key in self.cache:
                data, timestamp = self.cache[key]
                # Verificar TTL
                if time() - timestamp < self.ttl:
                    logger.debug(f"Cache HIT: {key}")
                    return data
                else:
                    del self.cache[key]
                    logger.debug(f"Cache EXPIRED: {key}")
            return None
    
    def set(self, key, data):
        with self.lock:
            # Se cache está cheio, remover entrada mais antiga
            if len(self.cache) >= self.max_size:
                oldest_key = min(self.cache.keys(), key=lambda k: self.cache[k][1])
                del self.cache[oldest_key]
                logger.debug(f"Cache FULL - Removido: {oldest_key}")
            
            self.cache[key] = (data, time())
            logger.debug(f"Cache SET: {key} (size: {len(self.cache)}/{self.max_size})")
    
    def clear(self):
        with self.lock:
            self.cache.clear()

search_cache = SearchCache(ttl_seconds=600, max_size=50)

# Limpar log anterior ao iniciar
log_file = 'vazou_aqui_debug.log'
if os.path.exists(log_file):
    os.remove(log_file)
    
# Configurar logging detalhado
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    handlers=[
        logging.FileHandler(log_file, encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)
logger.info("="*80)
logger.info(f"VAZOU AQUI BOT - Iniciado em {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
logger.info("="*80)

# Debug: mostrar onde o Flask está procurando templates
logger.info(f"Template folder: {app.template_folder}")
logger.info(f"Root path: {app.root_path}")

@app.route('/')
def index():
    """Página principal - Home com categorias"""
    return render_template('index.html')

@app.route('/results')
def results():
    """Página de resultados por categoria"""
    category = request.args.get('category', 'brasil')
    return render_template('results.html', category=category)

@app.route('/search', methods=['POST'])
def search_videos():
    """Endpoint para busca de vídeos"""
    try:
        logger.debug("="*60)
        logger.debug("ENDPOINT /search chamado")
        
        data = request.get_json()
        logger.debug(f"Dados recebidos: {data}")
        
        search_term = data.get('search_term', '').strip()
        page = data.get('page', 1)
        
        if not search_term:
            logger.warning("Termo de busca vazio")
            return jsonify({
                'success': False,
                'message': 'Termo de busca não fornecido',
                'videos': []
            })
        
        # Validar página
        try:
            page = int(page)
            if page < 1:
                page = 1
        except (ValueError, TypeError):
            page = 1
        
        logger.info(f"🔍 BUSCA: '{search_term}' | Página: {page}")
        
        # Criar chave de cache
        cache_key = f"{search_term}:page{page}"
        
        # Tentar buscar do cache primeiro
        cached_data = search_cache.get(cache_key)
        if cached_data is not None:
            logger.info(f"💾 Cache HIT para '{search_term}' (página {page})")
            return jsonify(cached_data)
        
        # Se não está em cache, buscar
        logger.info(f"📡 Buscando na API: '{search_term}'")
        videos = erome_api.search_videos(search_term, page=page, limit=20)
        
        # Debug: mostrar estrutura completa do primeiro vídeo
        if videos:
            logger.info(f"✅ Encontrados: {len(videos)} vídeos")
            logger.debug("📹 ESTRUTURA DO PRIMEIRO VÍDEO:")
            first = videos[0]
            logger.debug(f"  - Título: {first.get('title', 'N/A')}")
            logger.debug(f"  - Tipo: {first.get('type', 'N/A')}")
            logger.debug(f"  - Primary URL: {first.get('primary_url', 'N/A')}")
            logger.debug(f"  - Total vídeos: {first.get('total_videos', 0)}")
            logger.debug(f"  - Total fotos: {first.get('total_photos', 0)}")
            logger.debug(f"  - Thumbnails: {len(first.get('thumbnails', []))}")
            if first.get('videos'):
                logger.debug(f"  - Primeiro vídeo interno: {first['videos'][0].get('video_url', 'N/A')}")
        else:
            logger.warning("⚠️ Nenhum vídeo encontrado")
        
        response_data = {
            'success': True,
            'search_term': search_term,
            'page': page,
            'total_results': len(videos),
            'videos': videos
        }
        
        # Armazenar em cache
        search_cache.set(cache_key, response_data)
        
        logger.info(f"✅ Resposta enviada: {len(videos)} vídeos")
        logger.debug("="*60)
        return jsonify(response_data)
        
    except Exception as e:
        logger.error(f"Erro no endpoint /search: {e}")
        return jsonify({
            'success': False,
            'message': f'Erro interno: {str(e)}',
            'videos': []
        }), 500

@app.route('/category-thumbnails', methods=['POST'])
def get_category_thumbnails():
    """Endpoint para obter thumbnails atualizadas das categorias"""
    try:
        logger.debug("🖼️ ENDPOINT /category-thumbnails chamado")
        
        data = request.get_json()
        categories = data.get('categories', [])
        
        if not categories:
            logger.warning("Nenhuma categoria fornecida")
            return jsonify({
                'success': False,
                'message': 'Nenhuma categoria fornecida',
                'thumbnails': {}
            })
        
        logger.info(f"🖼️ Buscando thumbnails: {categories}")
        
        thumbnails = {}
        for category in categories[:10]:  # Limitar a 10 por vez
            try:
                logger.debug(f"  Processando: {category}")
                # Buscar apenas 1 resultado para pegar thumbnail
                results = erome_api.search_videos(category, page=1, limit=1)
                if results and len(results) > 0:
                    first_video = results[0]
                    thumb = first_video.get('thumbnails', [])[0] if first_video.get('thumbnails') else ''
                    if thumb:
                        thumbnails[category] = thumb
                        logger.info(f"  ✅ Thumbnail: {category} → {thumb[:50]}...")
                    else:
                        logger.warning(f"  ⚠️ Sem thumbnail: {category}")
            except Exception as e:
                logger.error(f"  ❌ Erro em '{category}': {e}")
                continue
        
        logger.info(f"✅ Thumbnails encontradas: {len(thumbnails)}/{len(categories)}")
        
        return jsonify({
            'success': True,
            'thumbnails': thumbnails
        })
        
    except Exception as e:
        logger.error(f"Erro ao buscar thumbnails: {e}")
        return jsonify({
            'success': False,
            'message': str(e),
            'thumbnails': {}
        }), 500

@app.route('/related-terms', methods=['POST'])
def get_related_terms():
    """Endpoint para obter termos relacionados (feed infinito)"""
    try:
        data = request.get_json()
        search_term = data.get('search_term', '').strip()
        
        if not search_term:
            return jsonify({
                'success': False,
                'message': 'Termo não fornecido',
                'related_terms': []
            })
        
        related = erome_api.get_related_terms(search_term)
        
        return jsonify({
            'success': True,
            'related_terms': related
        })
        
    except Exception as e:
        logger.error(f"Erro ao buscar termos relacionados: {e}")
        return jsonify({
            'success': False,
            'message': str(e),
            'related_terms': []
        }), 500

@app.route('/video-proxy')
def video_proxy():
    """Proxy para servir vídeos com streaming real (não download completo)"""
    try:
        video_url = request.args.get('url')
        
        if not video_url:
            logger.warning("Proxy: URL não fornecida")
            return jsonify({'error': 'URL não fornecida'}), 400
        
        logger.info(f"🎬 PROXY VIDEO: {video_url}")
        
        # Headers otimizados para contornar bloqueios
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Referer': 'https://www.erome.com/',
            'Accept': 'video/mp4,video/*;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9,pt-BR;q=0.8',
            'Origin': 'https://www.erome.com',
            'Sec-Fetch-Dest': 'video',
            'Sec-Fetch-Mode': 'cors',
            'Sec-Fetch-Site': 'same-site',
        }
        
        import requests
        from flask import Response
        
        logger.debug(f"  Requisição com streaming")
        
        # GET do vídeo com stream=True para streaming real
        response = requests.get(video_url, headers=headers, timeout=30, stream=True, allow_redirects=True)
        response.raise_for_status()
        
        # FORÇAR content-type com codecs para garantir áudio
        # Erome usa H.264 + AAC em MP4
        content_type = 'video/mp4; codecs="avc1.42E01E, mp4a.40.2"'
        content_length = response.headers.get('content-length')
        logger.info(f"  ✅ Video OK - Type: {content_type}, Size: {content_length}")
        
        # Fazer streaming chunks sem carregar tudo na memória
        def generate():
            try:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        yield chunk
            except GeneratorExit:
                logger.debug("  Client desconectado")
            finally:
                response.close()
        
        # Retornar com headers CORS e suporte a range requests
        return Response(
            generate(),
            mimetype=content_type,
            headers={
                'Content-Type': content_type,
                'Accept-Ranges': 'bytes',
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'GET, HEAD, OPTIONS',
                'Access-Control-Allow-Headers': 'Content-Type, Range',
                'Cache-Control': 'public, max-age=86400',
                'X-Content-Type-Options': 'nosniff',
            }
        ), 200
        
    except Exception as e:
        logger.error(f"❌ Erro no proxy de vídeo: {e}", exc_info=True)
        return jsonify({'error': str(e), 'type': type(e).__name__}), 500

@app.route('/trending', methods=['GET'])
def get_trending():
    """Endpoint para vídeos em tendência"""
    try:
        logger.info("Obtendo vídeos em tendência")
        
        videos = erome_api.get_trending_videos(limit=20)
        
        # Debug: mostrar estrutura do primeiro vídeo
        if videos:
            logger.info(f"Exemplo de vídeo retornado: {videos[0]}")
        
        # Não filtrar por video_url pois agora temos estrutura diferente
        response_data = {
            'success': True,
            'total_results': len(videos),
            'videos': videos
        }
        
        return jsonify(response_data)
        
    except Exception as e:
        logger.error(f"Erro no endpoint /trending: {e}")
        return jsonify({
            'success': False,
            'message': f'Erro interno: {str(e)}',
            'videos': []
        }), 500

@app.errorhandler(404)
def not_found(error):
    logger.warning(f"404 - Endpoint não encontrado: {request.path}")
    return jsonify({'success': False, 'message': 'Endpoint não encontrado'}), 404

@app.errorhandler(500)
def internal_error(error):
    logger.error(f"500 - Erro interno: {error}")
    return jsonify({'success': False, 'message': 'Erro interno do servidor'}), 500

if __name__ == '__main__':
    logger.info("🚀 Iniciando servidor Flask...")
    logger.info("🌐 Acesse: http://127.0.0.1:5000")
    logger.info(f"📝 Logs salvos em: {os.path.abspath(log_file)}")
    logger.info("="*80)
    app.run(debug=True, host='0.0.0.0', port=5000)