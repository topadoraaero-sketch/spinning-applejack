#!/usr/bin/env python3
# Applejack 3D Viewer (Wayland Native - Pure System Packages)
# Copyright (C) 2026 topadora
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.

import ctypes
import math
import os
import random
import time
import glfw
import numpy as np
import trimesh
from OpenGL.GL import *
from OpenGL.GL.shaders import compileProgram, compileShader
from PIL import Image

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

if hasattr(glfw, 'PLATFORM_WAYLAND'):
    glfw.init_hint(glfw.PLATFORM, glfw.PLATFORM_WAYLAND)

if not glfw.init():
    raise RuntimeError("Falha ao inicializar GLFW no Wayland")

glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 3)
glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 3)
glfw.window_hint(glfw.OPENGL_PROFILE, glfw.OPENGL_CORE_PROFILE)
glfw.window_hint(glfw.SAMPLES, 4)

janela = glfw.create_window(1280, 720, "Applejack 3D - Wayland Native (GNU GPLv3)", None, None)
if not janela:
    glfw.terminate()
    raise RuntimeError("Falha ao criar janela Wayland")

glfw.make_context_current(janela)
glEnable(GL_DEPTH_TEST)
glEnable(GL_BLEND)
glEnable(GL_MULTISAMPLE)
glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

VERTEX_SHADER = """
#version 330 core
layout (location = 0) in vec3 in_pos;
layout (location = 1) in vec2 in_uv;
out vec2 v_uv;
uniform mat4 mvp;
uniform float z_bias;
void main() {
    vec4 pos = mvp * vec4(in_pos, 1.0);
    pos.z -= z_bias;
    gl_Position = pos;
    v_uv = in_uv;
}
"""

FRAGMENT_SHADER = """
#version 330 core
in vec2 v_uv;
out vec4 fragColor;
uniform sampler2D tex;
uniform bool is_mouth_or_brow;
void main() {
    vec4 c = texture(tex, v_uv);
    if (c.a < 0.15) discard;
    if (is_mouth_or_brow) {
        vec3 fundo_boca = vec3(252.0 / 255.0, 211.0 / 255.0, 153.0 / 255.0);
        if (distance(c.rgb, fundo_boca) < 0.12) discard;
    }
    fragColor = c;
}
"""

shader = compileProgram(
    compileShader(VERTEX_SHADER, GL_VERTEX_SHADER),
    compileShader(FRAGMENT_SHADER, GL_FRAGMENT_SHADER),
)
glUseProgram(shader)

def carregar_textura(nome_arquivo):
    img = Image.open(os.path.join(BASE_DIR, nome_arquivo)).convert("RGBA")
    dados = img.tobytes()
    tex_id = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, tex_id)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, img.width, img.height, 0, GL_RGBA, GL_UNSIGNED_BYTE, dados)
    glGenerateMipmap(GL_TEXTURE_2D)
    return tex_id

tex_corpo = carregar_textura("eg_applejack_d.png")
tex_olhos = carregar_textura("eg_eyes.png")

cena = trimesh.load(os.path.join(BASE_DIR, "applejack.glb"))
vaos = {}

for nome, malha in cena.geometry.items():
    if not hasattr(malha.visual, "uv") or malha.visual.uv is None:
        continue
    verts = np.array(malha.vertices, dtype=np.float32)
    uvs = np.array(malha.visual.uv, dtype=np.float32)
    uvs[:, 1] = 1.0 - (uvs[:, 1] % 1.0)
    faces = np.array(malha.faces, dtype=np.uint32).flatten()

    vao = glGenVertexArrays(1)
    glBindVertexArray(vao)

    vbo_pos = glGenBuffers(1)
    glBindBuffer(GL_ARRAY_BUFFER, vbo_pos)
    glBufferData(GL_ARRAY_BUFFER, verts.nbytes, verts, GL_STATIC_DRAW)
    glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 0, None)
    glEnableVertexAttribArray(0)

    vbo_uv = glGenBuffers(1)
    glBindBuffer(GL_ARRAY_BUFFER, vbo_uv)
    glBufferData(GL_ARRAY_BUFFER, uvs.nbytes, uvs, GL_STATIC_DRAW)
    glVertexAttribPointer(1, 2, GL_FLOAT, GL_FALSE, 0, None)
    glEnableVertexAttribArray(1)

    ibo = glGenBuffers(1)
    glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, ibo)
    glBufferData(GL_ELEMENT_ARRAY_BUFFER, faces.nbytes, faces, GL_STATIC_DRAW)

    vaos[nome] = (vao, len(faces))

def mat_perspectiva(fov_deg, aspect, near, far):
    f = 1.0 / math.tan(math.radians(fov_deg) / 2.0)
    m = np.zeros((4, 4), dtype=np.float32)
    m[0, 0] = f / aspect
    m[1, 1] = f
    m[2, 2] = (far + near) / (near - far)
    m[2, 3] = (2.0 * far * near) / (near - far)
    m[3, 2] = -1.0
    return m

def mat_lookat(eye, target, up):
    f = target - eye
    f = f / np.linalg.norm(f)
    s = np.cross(f, up)
    s = s / np.linalg.norm(s)
    u = np.cross(s, f)
    m = np.eye(4, dtype=np.float32)
    m[0, :3] = s
    m[1, :3] = u
    m[2, :3] = -f
    m[0, 3] = -np.dot(s, eye)
    m[1, 3] = -np.dot(u, eye)
    m[2, 3] = np.dot(f, eye)
    return m

def mat_modelo(ang_y, escala):
    cy, sy = math.cos(ang_y), math.sin(ang_y)
    ry = np.array([[cy, 0, sy, 0], [0, 1, 0, 0], [-sy, 0, cy, 0], [0, 0, 0, 1]], dtype=np.float32)
    rx180 = np.diag([1.0, -1.0, -1.0, 1.0]).astype(np.float32)
    sc = np.diag([escala, escala, escala, 1.0]).astype(np.float32)
    return ry @ rx180 @ sc

boca_atual = "mouth_smile"
sobrancelha_atual = "brows_default"
girando = True
angulo = 0.0
zoom = 3.6
arrastando = False
ultimo_x = 0.0
piscando = False
tempo_piscar = 2.5

def key_callback(window, key, scancode, action, mods):
    global boca_atual, sobrancelha_atual, girando
    if action != glfw.PRESS:
        return
    if key == glfw.KEY_1:
        boca_atual, sobrancelha_atual = "mouth_smile", "brows_default"
    elif key == glfw.KEY_2:
        boca_atual, sobrancelha_atual = "mouth_open", "brows_default"
    elif key == glfw.KEY_3:
        boca_atual, sobrancelha_atual = "mouth_shut", "brows_frown"
    elif key == glfw.KEY_4:
        boca_atual, sobrancelha_atual = "mouth_sad", "brows_default"
    elif key == glfw.KEY_SPACE:
        girando = not girando
    elif key == glfw.KEY_ESCAPE:
        glfw.set_window_should_close(window, True)

def scroll_callback(window, xoffset, yoffset):
    global zoom
    zoom = max(1.2, min(7.0, zoom - yoffset * 0.25))

def mouse_button_callback(window, button, action, mods):
    global arrastando, ultimo_x
    if button == glfw.MOUSE_BUTTON_LEFT:
        arrastando = (action == glfw.PRESS)
        ultimo_x, _ = glfw.get_cursor_pos(window)

def cursor_pos_callback(window, xpos, ypos):
    global angulo, ultimo_x
    if arrastando:
        dx = xpos - ultimo_x
        angulo += dx * 0.01
        ultimo_x = xpos

glfw.set_key_callback(janela, key_callback)
glfw.set_scroll_callback(janela, scroll_callback)
glfw.set_mouse_button_callback(janela, mouse_button_callback)
glfw.set_cursor_pos_callback(janela, cursor_pos_callback)

loc_mvp = glGetUniformLocation(shader, "mvp")
loc_zbias = glGetUniformLocation(shader, "z_bias")
loc_mouth = glGetUniformLocation(shader, "is_mouth_or_brow")

ultimo_tempo = time.time()

while not glfw.window_should_close(janela):
    agora = time.time()
    dt = agora - ultimo_tempo
    ultimo_tempo = agora

    glfw.poll_events()

    if girando and not arrastando:
        angulo += math.radians(60.0) * dt

    tempo_piscar -= dt
    if tempo_piscar <= 0:
        piscando = not piscando
        tempo_piscar = 0.15 if piscando else random.uniform(2.0, 4.5)

    largura, altura = glfw.get_framebuffer_size(janela)
    glViewport(0, 0, largura, altura)
    glClearColor(0.53, 0.81, 0.92, 1.0)
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

    proj = mat_perspectiva(45.0, largura / max(1, altura), 0.1, 100.0)
    view = mat_lookat(np.array([0.0, 1.0, zoom], dtype=np.float32),
                      np.array([0.0, 0.95, 0.0], dtype=np.float32),
                      np.array([0.0, 1.0, 0.0], dtype=np.float32))
    model = mat_modelo(angulo, 0.02)
    mvp = proj @ view @ model

    glUniformMatrix4fv(loc_mvp, 1, GL_TRUE, mvp)

    for nome, (vao, count) in vaos.items():
        if "body" in nome:
            glUniform1f(loc_zbias, 0.0)
            glUniform1i(loc_mouth, 0)
            glBindTexture(GL_TEXTURE_2D, tex_corpo)
            glBindVertexArray(vao)
            glDrawElements(GL_TRIANGLES, count, GL_UNSIGNED_INT, None)

    olhos_ativos = "eyes_shut" if piscando else "eyes_open"
    for nome, (vao, count) in vaos.items():
        if "glow" in nome or "body" in nome:
            continue
        if any(tag in nome for tag in (olhos_ativos, boca_atual, sobrancelha_atual)):
            glUniform1f(loc_zbias, 0.0015)
            if "eyes" in nome:
                glUniform1i(loc_mouth, 0)
                glBindTexture(GL_TEXTURE_2D, tex_olhos)
            else:
                glUniform1i(loc_mouth, 1)
                glBindTexture(GL_TEXTURE_2D, tex_corpo)
            glBindVertexArray(vao)
            glDrawElements(GL_TRIANGLES, count, GL_UNSIGNED_INT, None)

    glfw.swap_buffers(janela)

glfw.terminate()
