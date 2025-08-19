#!/usr/bin/env python
"""
Script para testar se os arquivos estáticos estão sendo servidos corretamente
"""
import os
import sys
import django
from django.conf import settings

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')
django.setup()

from django.contrib.staticfiles import finders
from django.templatetags.static import static

def test_static_files():
    """Testar se os arquivos estáticos estão sendo encontrados"""
    
    print("🔍 Testando arquivos estáticos...")
    print()
    
    # Testar se o arquivo dollar.png existe
    dollar_path = finders.find('dollar.png')
    if dollar_path:
        print(f"✅ dollar.png encontrado em: {dollar_path}")
        
        # Verificar tamanho do arquivo
        file_size = os.path.getsize(dollar_path)
        print(f"   Tamanho: {file_size} bytes")
        
        # Verificar se é uma imagem válida
        try:
            from PIL import Image
            img = Image.open(dollar_path)
            print(f"   Dimensões: {img.size[0]}x{img.size[1]} pixels")
            print(f"   Formato: {img.format}")
        except ImportError:
            print("   (PIL não disponível para verificar detalhes da imagem)")
        except Exception as e:
            print(f"   ⚠️  Erro ao ler imagem: {e}")
    else:
        print("❌ dollar.png NÃO encontrado!")
    
    print()
    
    # Testar URL estática
    static_url = static('dollar.png')
    print(f"📍 URL estática gerada: {static_url}")
    
    # Listar arquivos na pasta static
    print()
    print("📁 Arquivos na pasta static:")
    static_root = settings.STATICFILES_DIRS[0] if settings.STATICFILES_DIRS else 'static'
    if os.path.exists(static_root):
        files = os.listdir(static_root)
        png_files = [f for f in files if f.endswith('.png')]
        print(f"   Arquivos PNG encontrados: {png_files}")
        
        if 'dollar.png' in files:
            print("   ✅ dollar.png está na pasta static")
        else:
            print("   ❌ dollar.png NÃO está na pasta static")
    else:
        print(f"   ❌ Pasta static não encontrada: {static_root}")
    
    print()
    
    # Verificar configurações do Django
    print("⚙️  Configurações do Django:")
    print(f"   STATIC_URL: {settings.STATIC_URL}")
    print(f"   STATICFILES_DIRS: {settings.STATICFILES_DIRS}")
    if hasattr(settings, 'STATIC_ROOT'):
        print(f"   STATIC_ROOT: {settings.STATIC_ROOT}")
    
    print()
    print("🎯 Para limpar o cache do navegador:")
    print("   1. Pressione Ctrl+Shift+Delete")
    print("   2. Ou abra uma aba anônima/privada")
    print("   3. Ou pressione Ctrl+F5 para hard refresh")

if __name__ == '__main__':
    test_static_files()