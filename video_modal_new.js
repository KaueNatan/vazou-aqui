// Funções globais para modal de vídeo
let useProxy = false;
let currentPlaylist = [];
let currentVideoIndex = 0;

async function openVideoModal(videoUrl, allVideos = []) {
    if (!videoUrl) {
        console.error('URL do vídeo não fornecida');
        return;
    }
    
    console.log('Abrindo modal:', videoUrl);
    currentPlaylist = (allVideos || []).filter(v => v.video_url);
    currentVideoIndex = 0;
    
    const modal = document.getElementById('videoModal');
    const video = document.getElementById('modalVideo');
    const loading = document.getElementById('video-loading');
    const playlist = document.getElementById('video-playlist');
    const playlistItems = document.getElementById('playlist-items');
    
    if (loading) loading.style.display = 'block';
    video.pause();
    video.currentTime = 0;
    video.removeAttribute('src');
    
    // Mostrar playlist se houver múltiplos vídeos
    if (currentPlaylist.length > 1) {
        playlistItems.innerHTML = currentPlaylist.map((v, idx) => `
            <button onclick="loadPlaylistVideo(${idx})" 
                    style="padding: 6px 10px; background: ${idx === 0 ? '#4ADE80' : '#333'}; color: white; border: none; border-radius: 4px; cursor: pointer; font-size: 11px;">
                Video ${idx + 1}
            </button>
        `).join('');
        playlist.style.display = 'block';
    } else {
        playlist.style.display = 'none';
    }
    
    modal.classList.add('active');
    
    try {
        if (!useProxy) {
            console.log('Tentando URL direta...');
            await loadVideoWithUrl(videoUrl, false);
        } else {
            console.log('Usando proxy...');
            await loadVideoWithUrl(videoUrl, true);
        }
    } catch (err) {
        console.error('Erro:', err);
        alert('Erro ao carregar vídeo. Tente outro.');
        useProxy = false;
        if (loading) loading.style.display = 'none';
    }
    
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && modal.classList.contains('active')) {
            closeVideoModal();
        }
    });
}

function loadPlaylistVideo(index) {
    if (index < 0 || index >= currentPlaylist.length) return;
    currentVideoIndex = index;
    const video = currentPlaylist[index];
    openVideoModal(video.video_url, currentPlaylist);
}

async function loadVideoWithUrl(videoUrl, useProxyUrl) {
    const video = document.getElementById('modalVideo');
    const loading = document.getElementById('video-loading');
    
    return new Promise((resolve, reject) => {
        const finalUrl = useProxyUrl 
            ? `/video-proxy?url=${encodeURIComponent(videoUrl)}` 
            : videoUrl;
        
        console.log(`Carregando: ${useProxyUrl ? 'PROXY' : 'DIRETO'}`);
        video.src = finalUrl;
        
        const timeout = setTimeout(() => {
            console.warn('Timeout');
            video.pause();
            reject(new Error('Timeout'));
        }, 10000);
        
        video.onloadstart = () => {
            console.log('Video: loadstart');
            if (loading) loading.style.display = 'block';
        };
        
        video.onloadedmetadata = () => {
            console.log('Video: loadedmetadata');
            clearTimeout(timeout);
            if (loading) loading.style.display = 'none';
        };
        
        video.oncanplay = () => {
            console.log('Video: canplay');
            clearTimeout(timeout);
            if (loading) loading.style.display = 'none';
        };
        
        video.onerror = (e) => {
            clearTimeout(timeout);
            console.error('Video error:', video.error?.message);
            
            if (!useProxyUrl && video.error?.code === 4) {
                console.log('Tentando proxy...');
                useProxy = true;
                loadVideoWithUrl(videoUrl, true).then(resolve).catch(reject);
            } else {
                reject(new Error(video.error?.message || 'Unknown error'));
            }
        };
        
        const playPromise = video.play();
        if (playPromise !== undefined) {
            playPromise.then(() => {
                console.log('Reproduzindo!');
                if (!useProxyUrl) useProxy = false;
                clearTimeout(timeout);
                resolve();
            }).catch(err => {
                clearTimeout(timeout);
                console.error('Play error:', err);
                
                if (!useProxyUrl) {
                    console.log('Tentando proxy...');
                    useProxy = true;
                    loadVideoWithUrl(videoUrl, true).then(resolve).catch(reject);
                } else {
                    reject(err);
                }
            });
        } else {
            resolve();
        }
    });
}

function closeVideoModal() {
    const modal = document.getElementById('videoModal');
    const video = document.getElementById('modalVideo');
    
    video.onloadstart = null;
    video.onloadedmetadata = null;
    video.oncanplay = null;
    video.onerror = null;
    
    video.pause();
    video.removeAttribute('src');
    video.load();
    modal.classList.remove('active');
}

// Event listeners
document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') closeVideoModal();
});

const modal = document.getElementById('videoModal');
if (modal) {
    modal.addEventListener('click', (e) => {
        if (e.target.id === 'videoModal') closeVideoModal();
    });
}
