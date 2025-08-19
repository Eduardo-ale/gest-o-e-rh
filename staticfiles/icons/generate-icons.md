# Geração de Ícones PWA

Este diretório deve conter os ícones necessários para o PWA. Para gerar os ícones, você pode usar ferramentas online como:

## Ícones Necessários:

- icon-72x72.png
- icon-96x96.png
- icon-128x128.png
- icon-144x144.png
- icon-152x152.png
- icon-192x192.png
- icon-384x384.png
- icon-512x512.png

## Ferramentas Recomendadas:

1. **PWA Builder** (https://www.pwabuilder.com/)
2. **Favicon Generator** (https://realfavicongenerator.net/)
3. **App Icon Generator** (https://appicon.co/)

## Especificações:

- Formato: PNG
- Fundo: Transparente ou cor sólida
- Design: Simples e reconhecível
- Cores: Seguir paleta do sistema (azul primário #3B82F6)

## Ícone Base Sugerido:

Um ícone com:
- Símbolo de pessoas/usuários (fas fa-users)
- Fundo circular azul (#3B82F6)
- Ícone branco centralizado
- Bordas arredondadas para iOS

## Comando para gerar via ImageMagick (se disponível):

```bash
# Criar ícone base 512x512
convert -size 512x512 xc:"#3B82F6" -fill white -font Arial-Bold -pointsize 200 -gravity center -annotate +0+0 "👥" icon-512x512.png

# Redimensionar para outros tamanhos
convert icon-512x512.png -resize 384x384 icon-384x384.png
convert icon-512x512.png -resize 192x192 icon-192x192.png
convert icon-512x512.png -resize 152x152 icon-152x152.png
convert icon-512x512.png -resize 144x144 icon-144x144.png
convert icon-512x512.png -resize 128x128 icon-128x128.png
convert icon-512x512.png -resize 96x96 icon-96x96.png
convert icon-512x512.png -resize 72x72 icon-72x72.png
```

## Validação:

Após gerar os ícones, teste o PWA em:
- Chrome DevTools (Lighthouse)
- Firefox Developer Tools
- Safari Web Inspector
- Dispositivos móveis reais