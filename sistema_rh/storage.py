"""
Sistema de storage customizado com compressão de assets
"""
import gzip
import os
from django.contrib.staticfiles.storage import ManifestStaticFilesStorage
from django.core.files.base import ContentFile
from django.utils.encoding import force_bytes
import logging

logger = logging.getLogger(__name__)


class CompressedManifestStaticFilesStorage(ManifestStaticFilesStorage):
    """Storage que comprime automaticamente arquivos estáticos"""
    
    # Tipos de arquivo que devem ser comprimidos
    COMPRESSIBLE_TYPES = {
        '.css', '.js', '.html', '.xml', '.json', '.txt', '.svg'
    }
    
    def post_process(self, paths, dry_run=False, **options):
        """Pós-processamento com compressão"""
        # Primeiro executa o processamento padrão
        for name, hashed_name, processed in super().post_process(paths, dry_run, **options):
            yield name, hashed_name, processed
            
            # Comprime arquivos elegíveis
            if not dry_run and processed and hashed_name:
                self._compress_file(hashed_name)
    
    def _compress_file(self, name):
        """Comprime um arquivo específico"""
        try:
            # Verifica se o arquivo deve ser comprimido
            _, ext = os.path.splitext(name)
            if ext.lower() not in self.COMPRESSIBLE_TYPES:
                return
            
            # Lê o arquivo original
            if not self.exists(name):
                return
                
            with self.open(name, 'rb') as original_file:
                content = original_file.read()
            
            # Comprime o conteúdo
            compressed_content = gzip.compress(content)
            
            # Só salva se a compressão reduziu o tamanho significativamente
            compression_ratio = len(compressed_content) / len(content)
            if compression_ratio < 0.9:  # Pelo menos 10% de redução
                compressed_name = f"{name}.gz"
                compressed_file = ContentFile(compressed_content)
                
                # Salva arquivo comprimido
                self.save(compressed_name, compressed_file)
                
                logger.info(f"Arquivo {name} comprimido: {len(content)} -> {len(compressed_content)} bytes "
                           f"({compression_ratio:.2%})")
            
        except Exception as e:
            logger.error(f"Erro ao comprimir {name}: {e}")


class AssetOptimizer:
    """Otimizador de assets estáticos"""
    
    def __init__(self):
        self.css_optimizations = [
            self._remove_comments,
            self._minify_whitespace,
            self._optimize_colors,
        ]
        
        self.js_optimizations = [
            self._remove_js_comments,
            self._minify_js_whitespace,
        ]
    
    def optimize_css(self, content: str) -> str:
        """Otimiza conteúdo CSS"""
        for optimization in self.css_optimizations:
            content = optimization(content)
        return content
    
    def optimize_js(self, content: str) -> str:
        """Otimiza conteúdo JavaScript"""
        for optimization in self.js_optimizations:
            content = optimization(content)
        return content
    
    def _remove_comments(self, content: str) -> str:
        """Remove comentários CSS"""
        import re
        return re.sub(r'/\*.*?\*/', '', content, flags=re.DOTALL)
    
    def _minify_whitespace(self, content: str) -> str:
        """Minifica espaços em branco CSS"""
        import re
        # Remove espaços extras
        content = re.sub(r'\s+', ' ', content)
        # Remove espaços ao redor de caracteres especiais
        content = re.sub(r'\s*([{}:;,>+~])\s*', r'\1', content)
        return content.strip()
    
    def _optimize_colors(self, content: str) -> str:
        """Otimiza cores CSS"""
        import re
        # Converte cores hex longas para curtas quando possível
        def shorten_hex(match):
            color = match.group(1)
            if len(color) == 6 and color[0] == color[1] and color[2] == color[3] and color[4] == color[5]:
                return f"#{color[0]}{color[2]}{color[4]}"
            return match.group(0)
        
        return re.sub(r'#([0-9a-fA-F]{6})', shorten_hex, content)
    
    def _remove_js_comments(self, content: str) -> str:
        """Remove comentários JavaScript"""
        import re
        # Remove comentários de linha
        content = re.sub(r'//.*$', '', content, flags=re.MULTILINE)
        # Remove comentários de bloco
        content = re.sub(r'/\*.*?\*/', '', content, flags=re.DOTALL)
        return content
    
    def _minify_js_whitespace(self, content: str) -> str:
        """Minifica espaços JavaScript"""
        import re
        # Remove espaços extras
        content = re.sub(r'\s+', ' ', content)
        # Remove espaços ao redor de operadores
        content = re.sub(r'\s*([{}();,=+\-*/])\s*', r'\1', content)
        return content.strip()


def compress_static_files():
    """Função para comprimir todos os arquivos estáticos"""
    from django.conf import settings
    import os
    
    static_root = settings.STATIC_ROOT
    if not static_root or not os.path.exists(static_root):
        logger.warning("STATIC_ROOT não encontrado, executando collectstatic primeiro")
        return
    
    optimizer = AssetOptimizer()
    compressed_count = 0
    total_original_size = 0
    total_compressed_size = 0
    
    for root, dirs, files in os.walk(static_root):
        for file in files:
            file_path = os.path.join(root, file)
            _, ext = os.path.splitext(file)
            
            if ext.lower() in CompressedManifestStaticFilesStorage.COMPRESSIBLE_TYPES:
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                    
                    original_size = len(content.encode('utf-8'))
                    
                    # Otimiza conteúdo baseado no tipo
                    if ext.lower() == '.css':
                        optimized_content = optimizer.optimize_css(content)
                    elif ext.lower() == '.js':
                        optimized_content = optimizer.optimize_js(content)
                    else:
                        optimized_content = content
                    
                    # Comprime
                    compressed_content = gzip.compress(optimized_content.encode('utf-8'))
                    compressed_size = len(compressed_content)
                    
                    # Salva arquivo comprimido se houver benefício
                    if compressed_size < original_size * 0.9:
                        compressed_path = f"{file_path}.gz"
                        with open(compressed_path, 'wb') as f:
                            f.write(compressed_content)
                        
                        compressed_count += 1
                        total_original_size += original_size
                        total_compressed_size += compressed_size
                        
                        logger.info(f"Comprimido: {file} ({original_size} -> {compressed_size} bytes)")
                
                except Exception as e:
                    logger.error(f"Erro ao processar {file_path}: {e}")
    
    if compressed_count > 0:
        savings = total_original_size - total_compressed_size
        savings_percent = (savings / total_original_size) * 100
        
        logger.info(f"Compressão concluída: {compressed_count} arquivos, "
                   f"{savings} bytes economizados ({savings_percent:.1f}%)")
    else:
        logger.info("Nenhum arquivo foi comprimido")


def setup_nginx_compression_config():
    """Gera configuração do Nginx para servir arquivos comprimidos"""
    config = """
# Configuração de compressão para o Nginx
location ~* \.(css|js|html|xml|txt|svg)$ {
    # Tenta servir arquivo .gz primeiro
    location ~ \.(css|js)$ {
        add_header Vary Accept-Encoding;
        try_files $uri$gzip_static $uri =404;
    }
    
    # Configurações de cache
    expires 1y;
    add_header Cache-Control "public, immutable";
    
    # Compressão gzip
    gzip on;
    gzip_vary on;
    gzip_min_length 1024;
    gzip_types
        text/plain
        text/css
        text/xml
        text/javascript
        application/javascript
        application/xml+rss
        application/json;
}

# Configuração geral de compressão
gzip on;
gzip_vary on;
gzip_min_length 1024;
gzip_comp_level 6;
gzip_types
    text/plain
    text/css
    text/xml
    text/javascript
    application/javascript
    application/xml+rss
    application/json
    image/svg+xml;
"""
    
    return config