#!/usr/bin/env python3
# Applejack 3D Viewer v1.1.1 (Unified Wayland/X11 - Pure OpenGL)
# Copyright (C) 2026 topadora
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.

import importlib.util, shutil, subprocess, sys

DEPS = [
    ("glfw", "python3-glfw", "glfw"),
    ("OpenGL", "python3-pyopengl", "PyOpenGL"),
    ("numpy", "python3-numpy", "numpy"),
    ("PIL", "python3-pillow", "pillow"),
    ("trimesh", "python3-trimesh", "trimesh"),
]
faltando = [d for d in DEPS if importlib.util.find_spec(d[0]) is None]
if faltando:
    if shutil.which("dnf") and sys.prefix == "/usr":
        subprocess.check_call(["sudo", "dnf", "install", "-y", *[d[1] for d in faltando]])
    else:
        if importlib.util.find_spec("pip") is None:
            subprocess.check_call([sys.executable, "-m", "ensurepip", "--user"])
        subprocess.check_call([sys.executable, "-m", "pip", "install", "--user", "--break-system-packages", *[d[2] for d in faltando]])

import math, os, random, time, glfw, trimesh
import numpy as np
from OpenGL.GL import *
from OpenGL.GL.EXT.texture_filter_anisotropic import GL_MAX_TEXTURE_MAX_ANISOTROPY_EXT, GL_TEXTURE_MAX_ANISOTROPY_EXT
from OpenGL.GL.shaders import compileProgram, compileShader
from PIL import Image

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sessao = os.environ.get("XDG_SESSION_TYPE", "").lower()
backend = "Wayland" if (hasattr(glfw, "PLATFORM_WAYLAND") and sessao == "wayland") else "X11"
if hasattr(glfw, "PLATFORM_WAYLAND"):
    glfw.init_hint(glfw.PLATFORM, glfw.PLATFORM_WAYLAND if backend == "Wayland" else glfw.PLATFORM_X11)

if not glfw.init():
    if backend == "Wayland" and hasattr(glfw, "PLATFORM_X11"):
        glfw.init_hint(glfw.PLATFORM, glfw.PLATFORM_X11)
        backend = "X11 (Fallback)"
    if not glfw.init():
        raise RuntimeError("Falha ao inicializar GLFW")

glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 3)
glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 3)
glfw.window_hint(glfw.OPENGL_PROFILE, glfw.OPENGL_CORE_PROFILE)
glfw.window_hint(glfw.SAMPLES, 4)

janela = glfw.create_window(1280, 720, f"Applejack 3D v1.1.1 - {backend} (GNU GPLv3)", None, None)
if not janela:
    glfw.terminate()
    raise RuntimeError("Falha ao criar janela OpenGL")

glfw.make_context_current(janela)
glfw.swap_interval(1)
glEnable(GL_DEPTH_TEST)
glEnable(GL_BLEND)
glEnable(GL_MULTISAMPLE)
glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

VS = "#version 330 core\nlayout(location=0)in vec3 p;layout(location=1)in vec2 u;out vec2 v;uniform mat4 mvp;uniform float zb;void main(){vec4 pos=mvp*vec4(p,1.0);pos.z-=zb;gl_Position=pos;v=u;}"
FS = "#version 330 core\nin vec2 v;out vec4 f;uniform sampler2D t;uniform bool mb;uniform bool sc;uniform vec4 col;void main(){if(sc){f=col;return;}vec4 c=texture(t,v);if(c.a<0.15)discard;if(mb&&distance(c.rgb,vec3(252./255.,211./255.,153./255.))<0.12)discard;f=c;}"
shader = compileProgram(compileShader(VS, GL_VERTEX_SHADER), compileShader(FS, GL_FRAGMENT_SHADER))
glUseProgram(shader)

def load_tex(arq):
    img = Image.open(os.path.join(BASE_DIR, arq)).convert("RGBA")
    tid = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, tid)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    try:
        glTexParameterf(GL_TEXTURE_2D, GL_TEXTURE_MAX_ANISOTROPY_EXT, min(8.0, glGetFloatv(GL_MAX_TEXTURE_MAX_ANISOTROPY_EXT)))
    except Exception:
        pass
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, img.width, img.height, 0, GL_RGBA, GL_UNSIGNED_BYTE, img.tobytes())
    glGenerateMipmap(GL_TEXTURE_2D)
    return tid

def make_vao(verts, uvs, faces):
    vao = glGenVertexArrays(1)
    glBindVertexArray(vao)
    for idx, arr, dim in ((0, verts, 3), (1, uvs, 2)):
        vbo = glGenBuffers(1)
        glBindBuffer(GL_ARRAY_BUFFER, vbo)
        glBufferData(GL_ARRAY_BUFFER, arr.nbytes, arr, GL_STATIC_DRAW)
        glVertexAttribPointer(idx, dim, GL_FLOAT, GL_FALSE, 0, None)
        glEnableVertexAttribArray(idx)
    ibo = glGenBuffers(1)
    glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, ibo)
    glBufferData(GL_ELEMENT_ARRAY_BUFFER, faces.nbytes, faces, GL_STATIC_DRAW)
    return vao, len(faces)

tex_corpo, tex_olhos = load_tex("eg_applejack_d.png"), load_tex("eg_eyes.png")
cena = trimesh.load(os.path.join(BASE_DIR, "applejack.glb"))
vaos = {}
for nome, m in cena.geometry.items():
    if hasattr(m.visual, "uv") and m.visual.uv is not None:
        uvs = np.array(m.visual.uv, dtype=np.float32)
        uvs[:, 1] = 1.0 - (uvs[:, 1] % 1.0)
        vaos[nome] = make_vao(np.array(m.vertices, dtype=np.float32), uvs, np.array(m.faces, dtype=np.uint32).flatten())

vao_chao, _ = make_vao(np.array([-7.5,0,-7.5, 7.5,0,-7.5, 7.5,0,7.5, -7.5,0,7.5], dtype=np.float32), np.zeros(8, dtype=np.float32), np.array([0,1,2,0,2,3], dtype=np.uint32))

def mat_persp(fov, asp, n, f):
    t = 1.0 / math.tan(math.radians(fov) / 2.0)
    m = np.zeros((4, 4), dtype=np.float32)
    m[0,0], m[1,1], m[2,2], m[2,3], m[3,2] = t/asp, t, (f+n)/(n-f), (2*f*n)/(n-f), -1.0
    return m

def mat_lookat(eye, tgt, up):
    f = (tgt - eye) / np.linalg.norm(tgt - eye)
    s = np.cross(f, up) / np.linalg.norm(np.cross(f, up))
    u = np.cross(s, f)
    m = np.eye(4, dtype=np.float32)
    m[0,:3], m[1,:3], m[2,:3] = s, u, -f
    m[0,3], m[1,3], m[2,3] = -np.dot(s, eye), -np.dot(u, eye), np.dot(f, eye)
    return m

boca, sobr, girando, ang = "mouth_smile", "brows_default", True, 0.0
yaw, pitch, zoom, drag, lx, ly = 0.0, 0.15, 3.6, False, 0.0, 0.0
piscando, t_piscar = False, 2.5

def on_key(w, k, sc, act, mod):
    global boca, sobr, girando, yaw, pitch, zoom
    if act != glfw.PRESS: return
    if k == glfw.KEY_1: boca, sobr = "mouth_smile", "brows_default"
    elif k == glfw.KEY_2: boca, sobr = "mouth_open", "brows_default"
    elif k == glfw.KEY_3: boca, sobr = "mouth_shut", "brows_frown"
    elif k == glfw.KEY_4: boca, sobr = "mouth_sad", "brows_default"
    elif k == glfw.KEY_SPACE: girando = not girando
    elif k == glfw.KEY_R: yaw, pitch, zoom = 0.0, 0.15, 3.6
    elif k == glfw.KEY_ESCAPE: glfw.set_window_should_close(w, True)

def on_btn(w, b, act, mod):
    global drag, lx, ly
    if b == glfw.MOUSE_BUTTON_LEFT:
        drag = (act == glfw.PRESS)
        lx, ly = glfw.get_cursor_pos(w)

def on_pos(w, x, y):
    global yaw, pitch, lx, ly
    if drag:
        yaw -= (x - lx) * 0.008
        pitch = max(-0.2, min(1.4, pitch + (y - ly) * 0.008))
        lx, ly = x, y

glfw.set_key_callback(janela, on_key)
glfw.set_scroll_callback(janela, lambda w, x, y: globals().update(zoom=max(1.2, min(8.0, zoom - y * 0.25))))
glfw.set_mouse_button_callback(janela, on_btn)
glfw.set_cursor_pos_callback(janela, on_pos)

u_mvp, u_zb, u_mb, u_sc, u_col = [glGetUniformLocation(shader, n) for n in ("mvp", "zb", "mb", "sc", "col")]
t_ant = time.time()
up = np.array([0.0, 1.0, 0.0], dtype=np.float32)
alvo = np.array([0.0, 0.95, 0.0], dtype=np.float32)

while not glfw.window_should_close(janela):
    agora = time.time()
    dt, t_ant = agora - t_ant, agora
    glfw.poll_events()
    if girando: ang += math.radians(60.0) * dt
    t_piscar -= dt
    if t_piscar <= 0:
        piscando = not piscando
        t_piscar = 0.15 if piscando else random.uniform(2.0, 4.5)

    w, h = glfw.get_framebuffer_size(janela)
    glViewport(0, 0, w, h)
    glClearColor(0.53, 0.81, 0.92, 1.0)
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

    eye = np.array([zoom * math.cos(pitch) * math.sin(yaw), max(0.1, 0.95 + zoom * math.sin(pitch)), zoom * math.cos(pitch) * math.cos(yaw)], dtype=np.float32)
    pv = mat_persp(45.0, w / max(1, h), 0.1, 100.0) @ mat_lookat(eye, alvo, up)

    glUniformMatrix4fv(u_mvp, 1, GL_TRUE, pv)
    glUniform1i(u_sc, 1)
    glUniform4f(u_col, 106/255, 176/255, 76/255, 1.0)
    glUniform1f(u_zb, 0.0)
    glBindVertexArray(vao_chao)
    glDrawElements(GL_TRIANGLES, 6, GL_UNSIGNED_INT, None)

    cy, sy = math.cos(ang), math.sin(ang)
    model = np.array([[cy*0.02,0,sy*0.02,0],[0,-0.02,0,0],[-sy*0.02,0,cy*0.02,0],[0,0,0,1]], dtype=np.float32)
    glUniformMatrix4fv(u_mvp, 1, GL_TRUE, pv @ model)
    glUniform1i(u_sc, 0)

    olhos = "eyes_shut" if piscando else "eyes_open"
    for nome, (vao, count) in vaos.items():
        if "glow" in nome: continue
        is_body = "body" in nome
        if not is_body and not any(tag in nome for tag in (olhos, boca, sobr)): continue
        glUniform1f(u_zb, 0.0 if is_body else 0.0015)
        glUniform1i(u_mb, 0 if (is_body or "eyes" in nome) else 1)
        glBindTexture(GL_TEXTURE_2D, tex_olhos if "eyes" in nome else tex_corpo)
        glBindVertexArray(vao)
        glDrawElements(GL_TRIANGLES, count, GL_UNSIGNED_INT, None)

    glfw.swap_buffers(janela)

glfw.terminate()
