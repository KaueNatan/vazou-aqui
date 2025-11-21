import requests
import re
import logging
import time
from bs4 import BeautifulSoup
from typing import List, Dict, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed

# Configurar logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class EromeAPI:
    def __init__(self):
        self.session = requests.Session()
        self.headers = {
            "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
            "accept-language": "en-US,en;q=0.9",
            "referer": "https://www.erome.com/",
        }
        
        # Mapeamento de termos relacionados por categoria
        self.related_terms = {
            'brutais': ['brutal', 'rough', 'hardcore', 'hard', 'intense', 'violento', 'selvagem'],
            'novinhas': ['teen', 'young', 'novinha', 'jovem', 'teenagers', '18', 'petite'],
            'amadores': ['amateur', 'amador', 'caseiro', 'homemade', 'real', 'couple'],
            'gostosas': ['hot', 'sexy', 'gostosa', 'delicia', 'beautiful', 'linda', 'babe'],
            'universitarias': ['college', 'university', 'estudante', 'student', 'universitaria'],
            'famosas': ['famous', 'celebridade', 'celebrity', 'famosa', 'onlyfans', 'influencer'],
            'funkeiras': ['funk', 'dançando', 'dancing', 'twerk', 'baile', 'mc'],
            'leaked': ['vazou', 'leak', 'vazado', 'exposed', 'private', 'exclusive'],
            'casais': ['couple', 'casal', 'namorados', 'boyfriend', 'girlfriend', 'duo'],
            'orgias': ['orgy', 'orgia', 'group', 'gangbang', 'swingers', 'threesome']
        }
        self.base_url = "https://www.erome.com"
        
    def search_videos(self, search_term: str, page: int = 1, limit: int = 20) -> List[Dict]:
        """
        Busca vídeos no Erome por termo (qualquer idioma) - feed infinito inteligente
        
        Args:
            search_term: Termo para busca (português, inglês, etc)
            page: Página inicial
            limit: Número máximo de resultados
            
        Returns:
            Lista de dicionários com informações dos vídeos
        """
        try:
            logger.info(f"Buscando: '{search_term}' - Página {page}")
            
            # Limpar termo
            search_term = search_term.strip()
            search_term = re.sub(r'\s{2,}', ' ', search_term)
            search_term_encoded = search_term.replace(' ', '+')
            
            url = f"{self.base_url}/search?q={search_term_encoded}&page={page}&o=new"
            logger.info(f"URL: {url}")
            
            # Retry com backoff exponencial
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    response = self.session.get(url, headers=self.headers, timeout=15)
                    response.raise_for_status()
                    
                    results = self._parse_search_results(response.text, limit)
                    logger.info(f"Encontrados: {len(results)} vídeos (tentativa {attempt + 1})")
                    
                    return results
                    
                except requests.RequestException as e:
                    logger.warning(f"Tentativa {attempt + 1} falhou: {e}")
                    if attempt < max_retries - 1:
                        wait_time = 2 ** attempt  # Backoff: 1, 2, 4 segundos
                        logger.info(f"Aguardando {wait_time}s antes de tentar novamente...")
                        time.sleep(wait_time)
                    else:
                        logger.error(f"Todas as tentativas falharam")
                        return []
            
            return []  # Fallback (nunca deve chegar aqui)
            
        except Exception as e:
            logger.error(f"Erro inesperado: {e}")
            return []
    
    def get_related_terms(self, search_term: str) -> List[str]:
        """Retorna termos relacionados para continuar feed infinito"""
        term_lower = search_term.lower().strip()
        
        # Buscar no mapeamento de termos relacionados
        for key, related in self.related_terms.items():
            if key in term_lower or term_lower in key:
                logger.info(f"Termos relacionados para '{search_term}': {related}")
                return related
        
        # Se não encontrou, retornar variações genéricas
        generic = [
            f"{search_term} hot",
            f"{search_term} sexy", 
            f"{search_term} amateur",
            f"brazilian {search_term}",
            f"{search_term} real"
        ]
        logger.info(f"Termos genéricos para '{search_term}': {generic}")
        return generic
    
    def _parse_search_results(self, html_content: str, limit: int) -> List[Dict]:
        """Parseia o HTML dos resultados da busca com paralelização"""
        soup = BeautifulSoup(html_content, 'html.parser')
        albums_div = soup.find('div', id='albums')
        videos = []
        
        if not albums_div:
            logger.warning("Nenhum resultado encontrado - div 'albums' não existe")
            return videos
        
        # Encontrar todos os álbuns
        album_links = albums_div.find_all('a', class_='album-link')
        album_thumbs = albums_div.find_all('img', class_='album-thumbnail')
        album_titles = albums_div.find_all('a', class_='album-title')
        
        logger.info(f"Encontrados {len(album_links)} álbuns na página")
        
        # Preparar dados para processamento paralelo
        album_data = []
        for link, thumb, title in zip(album_links[:limit], album_thumbs[:limit], album_titles[:limit]):
            album_url = link.get('href')
            if album_url:
                album_data.append({
                    'url': str(album_url),
                    'name': title.text.strip(),
                    'thumb': thumb.get('data-src') or thumb.get('src')
                })
        
        logger.info(f"Processando {len(album_data)} álbuns...")
        
        # Processar álbuns em paralelo (máximo 5 threads simultâneas para evitar bloqueio)
        with ThreadPoolExecutor(max_workers=5) as executor:
            future_to_album = {
                executor.submit(self._process_album, album): album 
                for album in album_data
            }
            
            for future in as_completed(future_to_album):
                result = future.result()
                if result:
                    videos.append(result)
        
        logger.info(f"Encontrados {len(videos)} vídeos")
        return videos
    
    def _process_album(self, album_data: Dict) -> Optional[Dict]:
        """Processa um álbum e retorna estrutura completa de mídias"""
        try:
            album_url = album_data['url']
            album_name = album_data['name']
            album_thumb = album_data['thumb']
            
            # Obter detalhes do álbum
            album_details = self._get_album_videos(album_url)
            videos = album_details.get('videos', [])
            photos = album_details.get('photos', [])
            
            logger.info(f"Álbum '{album_name}': {len(videos)} vídeos, {len(photos)} fotos")
            
            if not videos and not photos:
                logger.warning(f"Álbum '{album_name}' sem conteúdo")
                return None
            
            full_album_url = album_url if album_url.startswith('http') else f"{self.base_url}{album_url}"
            
            # Determinar tipo de conteúdo
            total_videos = len(videos)
            total_photos = len(photos)
            
            # Coletar todas as thumbnails (máximo 4 para grid)
            all_thumbs = []
            for video in videos[:4]:
                thumb = video.get('thumb_url') or album_thumb
                if thumb:
                    all_thumbs.append(thumb)
            
            for photo in photos[:4 - len(all_thumbs)]:
                thumb = photo.get('thumb_url')
                if thumb:
                    all_thumbs.append(thumb)
            
            # Garantir que temos pelo menos uma thumb
            if not all_thumbs:
                all_thumbs = [album_thumb] if album_thumb else []
            
            # Estrutura do retorno
            result = {
                "title": album_name,
                "thumbnails": all_thumbs,
                "album_url": full_album_url,
                "total_videos": total_videos,
                "total_photos": total_photos,
                "videos": videos,
                "photos": photos
            }
            
            # Definir tipo baseado no conteúdo
            if total_videos > 0 and total_photos == 0:
                result["type"] = "video" if total_videos == 1 else "album"
                result["primary_url"] = videos[0].get('video_url')
            elif total_photos > 0 and total_videos == 0:
                result["type"] = "photo" if total_photos == 1 else "album"
                result["primary_url"] = photos[0].get('photo_url')
            else:
                result["type"] = "album"
                result["primary_url"] = videos[0].get('video_url') if videos else photos[0].get('photo_url')
            
            return result
            
        except Exception as e:
            logger.warning(f"Erro ao processar álbum: {e}")
        
        return None
    
    def _get_album_videos(self, album_path: str) -> Dict:
        """Obtém vídeos e fotos de um álbum específico"""
        try:
            if not album_path:
                return {"videos": [], "photos": []}
            
            # Garantir URL válida (evitar duplicação de domínio)
            if album_path.startswith('http'):
                url = album_path
            else:
                url = f"{self.base_url}{album_path}"
            
            logger.info(f"Buscando álbum: {url}")
            response = self.session.get(url, headers=self.headers, timeout=8)  # Timeout reduzido
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            videos_data = []
            photos_data = []
            
            # Encontrar TODOS os vídeos do álbum
            video_tags = soup.find_all('video')
            logger.info(f"Elementos <video> encontrados: {len(video_tags)}")
            
            for video in video_tags:
                try:
                    source = video.find('source')
                    if source:
                        video_src = source.get('src')
                        if not video_src or not isinstance(video_src, str):
                            continue
                        
                        # Garantir que é uma URL completa
                        if video_src.startswith('//'):
                            video_src = f"https:{video_src}"
                        elif video_src.startswith('/'):
                            video_src = f"{self.base_url}{video_src}"
                        
                        # Obter poster
                        poster = str(video.get('poster', ''))
                        if poster and poster.startswith('//'):
                            poster = f"https:{poster}"
                        elif poster and poster.startswith('/'):
                            poster = f"{self.base_url}{poster}"
                        
                        # Extrair duração (em segundos, convertemos depois)
                        duration_str = str(video.get('duration', '') or video.get('data-duration', ''))
                        duration_seconds = 0
                        try:
                            if duration_str and duration_str.isdigit():
                                duration_seconds = int(float(duration_str))
                        except (ValueError, TypeError):
                            pass
                            
                        videos_data.append({
                            'video_url': video_src,
                            'thumb_url': poster,
                            'duration': duration_seconds  # em segundos
                        })
                except Exception as e:
                    logger.warning(f"Erro ao processar vídeo: {e}")
                    continue
            
            # Se temos vídeos, retornar rápido (não precisa processar fotos)
            if videos_data:
                logger.info(f"Retornando rápido: {len(videos_data)} vídeos encontrados")
                return {"videos": videos_data, "photos": []}
            
            # Encontrar todas as fotos (apenas se não houver vídeos)
            media_group = soup.find('div', class_='media-group')
            if media_group:
                img_tags = media_group.find_all('img', class_='img-front', limit=4)
                logger.info(f"Elementos <img> encontrados: {len(img_tags)}")
                for img in img_tags:
                    try:
                        img_src = str(img.get('data-src') or img.get('src') or '')
                        if img_src:
                            if img_src.startswith('//'):
                                img_src = f"https:{img_src}"
                            elif img_src.startswith('/'):
                                img_src = f"{self.base_url}{img_src}"
                            
                            photos_data.append({
                                'photo_url': img_src,
                                'thumb_url': img_src
                            })
                    except Exception as e:
                        logger.warning(f"Erro ao processar foto: {e}")
                        continue
            
            return {"videos": videos_data, "photos": photos_data}
            
        except Exception as e:
            logger.error(f"Erro ao obter álbum {album_path}: {e}")
            return {"videos": [], "photos": []}
    
    def get_trending_videos(self, limit: int = 20) -> List[Dict]:
        """Obtém vídeos brasileiros em tendência/novos"""
        try:
            logger.info("Buscando vídeos brasileiros em tendência")
            # Buscar diretamente por conteúdo brasileiro
            url = f"{self.base_url}/search?q=brasil&o=new"
            response = self.session.get(url, headers=self.headers, timeout=10)
            response.raise_for_status()
            
            return self._parse_search_results(response.text, limit)
            
        except Exception as e:
            logger.error(f"Erro ao buscar vídeos em tendência: {e}")
            return []

# Instância global da API
erome_api = EromeAPI()