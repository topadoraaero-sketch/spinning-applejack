# Applejack 3D Viewer
# Copyright (C) 2026 topadora
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://gnu.org>.

import os
import random
from panda3d.core import Filename, RenderState, TextureStage, TransparencyAttrib
from ursina import *

app = Ursina()

window.title = 'Applejack 3D - GNU GPLv3'
window.color = color.rgb(135, 206, 235)

# Caminho relativo à pasta atual do script (funciona em qualquer computador)
base_dir = os.path.dirname(os.path.abspath(__file__))

modelo = loader.loadModel(Filename.fromOsSpecific(os.path.join(base_dir, 'applejack.glb')))
modelo.clearMaterial()
modelo.clearColor()
modelo.setTransparency(TransparencyAttrib.MAlpha)

tex_corpo = loader.loadTexture(Filename.fromOsSpecific(os.path.join(base_dir, 'eg_applejack_d.png')))
tex_olhos = loader.loadTexture(Filename.fromOsSpecific(os.path.join(base_dir, 'eg_eyes.png')))

ts = TextureStage('uv0')
ts.setTexcoordName('0')

partes = {}

for geom in modelo.findAllMatches('**/+GeomNode'):
    nome = geom.getName()
    geom.clearMaterial()
    geom.clearColor()
    node = geom.node()
    for i in range(node.getNumGeoms()):
        node.setGeomState(i, RenderState.makeEmpty())

    if 'eyes' in nome:
        geom.setTexture(ts, tex_olhos, 1)
    else:
        geom.setTexture(ts, tex_corpo, 1)

    partes[nome] = geom
    if nome != 'a_applejack_body-mesh':
        geom.hide()

def definir_expressao(boca, sobrancelha, titulo):
    for nome_parte, geom in partes.items():
        if 'mouth' in nome_parte or 'brows' in nome_parte:
            geom.hide()
    if boca in partes:
        partes[boca].show()
    if sobrancelha in partes:
        partes[sobrancelha].show()
    texto_hud.text = (
        f'Expressao: {titulo}\n'
        '[1] Sorrindo  [2] Falando  [3] Brava  [4] Triste  [Espaco] Pausar giro'
    )

texto_hud = Text(
    text='',
    position=(-0.86, 0.46),
    scale=0.75,
    color=color.white,
    background=True,
)

# Aviso legal exigido pela Seção 0 da GNU GPLv3 (Appropriate Legal Notices)
aviso_gpl = Text(
    text='Copyright (C) 2026 topadora | Licenciado sob GNU GPLv3 (Sem garantias)',
    position=(-0.86, -0.46),
    scale=0.6,
    color=color.white,
    background=True,
)

if 'a_applejack_eyes_open-mesh' in partes:
    partes['a_applejack_eyes_open-mesh'].show()
definir_expressao('a_applejack_mouth_smile-mesh', 'a_applejack_brows_default-mesh', 'Sorrindo')

pivo = Entity(position=(0, -1, 0))

applejack = Entity(
    parent=pivo,
    model=modelo,
    scale=0.02,
    rotation_x=180,
    double_sided=True,
)

chao = Entity(
    model='plane', scale=(15, 1, 15), color=color.rgb(106, 176, 76), y=-1
)

DirectionalLight(y=5, z=5, color=color.rgba(255, 248, 235, 0.7))
AmbientLight(color=color.rgba(210, 210, 210, 0.55))

EditorCamera()

girando = True
tempo_para_piscar = 2.5
piscando = False

def input(key):
    global girando
    if key == '1':
        definir_expressao('a_applejack_mouth_smile-mesh', 'a_applejack_brows_default-mesh', 'Sorrindo')
    elif key == '2':
        definir_expressao('a_applejack_mouth_open-mesh', 'a_applejack_brows_default-mesh', 'Falando / Surpresa')
    elif key == '3':
        definir_expressao('a_applejack_mouth_shut-mesh', 'a_applejack_brows_frown-mesh', 'Brava / Seria')
    elif key == '4':
        definir_expressao('a_applejack_mouth_sad-mesh', 'a_applejack_brows_default-mesh', 'Triste')
    elif key == 'space':
        girando = not girando

def update():
    global tempo_para_piscar, piscando

    if girando:
        pivo.rotation_y += 60 * time.dt

    olhos_abertos = partes.get('a_applejack_eyes_open-mesh')
    olhos_fechados = partes.get('a_applejack_eyes_shut-mesh')

    tempo_para_piscar -= time.dt
    if tempo_para_piscar <= 0 and olhos_abertos and olhos_fechados:
        if not piscando:
            olhos_abertos.hide()
            olhos_fechados.show()
            piscando = True
            tempo_para_piscar = 0.15
        else:
            olhos_fechados.hide()
            olhos_abertos.show()
            piscando = False
            tempo_para_piscar = random.uniform(2.0, 4.5)

app.run()
