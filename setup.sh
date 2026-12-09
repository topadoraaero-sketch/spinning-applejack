#!/usr/bin/env bash
set -e

echo "1. Baixando o modelo low-poly do The Models Resource..."
curl -L -A "Mozilla/5.0" \
     -e "https://models.spriters-resource.com/mobile/mylittleponymagicprincess/asset/633031/" \
     "https://spriters-resource.com" \
     -o modelo_aj.zip

echo "2. Extraindo malha e texturas..."
unzip -o modelo_aj.zip -d temp_aj
find temp_aj -type f \( -name "*.dae" -o -name "*.png" \) -exec cp {} . \;

echo "3. Convertendo .dae para .glb com assimp..."
assimp export eg_char_applejack.dae applejack.glb

echo "4. Limpando arquivos temporários..."
rm -rf modelo_aj.zip temp_aj eg_char_applejack.dae

echo "Tudo pronto! Execute: python applejack_obj.py"
