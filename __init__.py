import math
import pyglet
import numpy as np
from pyglet.gl import *
import click
from pyglet.window import key
from OpenGL import GL
from pathlib import Path
import os

#Definimos la función de lorenz con las constantes mostradas en el material
#de las
def lorenz(sigma=10.0, rho=28.0, beta=8.0/3.0, nPuntos = 100000, dt = 0.01): 
    #Valores iniciales para cada coordenada, si parten en 0 las 3, se cancelan
    #y no ocurrennada en función del tiempo.
    x, y, z = 0.1, 0.1, 0.1
    puntos = []
    for _ in range(nPuntos):
        dx = sigma * (y - x)
        dy = x * (rho - z) - y
        dz = x * y - beta * z
        #Se definen los nuevos valores tras dt tiempo.
        x += dx * dt
        y += dy * dt
        z += dz * dt
        puntos.append((x, y, z))
    return puntos

#Función que __main__ llama para ejecutar y mostrar el atractor de lorenz.
#Esta dará valores de width = 800 y height = 600.
def tarea(width, height):
    #Llamamos los puntos definidos en la función anterior:
    puntos = lorenz()
    
    #Ahora definimos las perspectivas:
    vistas = [('x', 'y'), ('x', 'z'), ('y', 'z')]
    #Además, definimos a XY como nuestra perspectiva default.
    vistaAct = 0 
    
    #Rango min-max para normalizar las coordenadas, además aplicamon zip
    #para guardar el liztado de los puntos que usaremos para normalizar.
    xNorm, yNorm, zNorm = zip(*puntos)  
    minmax = {
        'x': (min(xNorm), max(xNorm)),
        'y': (min(yNorm), max(yNorm)),
        'z': (min(zNorm), max(zNorm))
    }
    
    #CReamos listas vacías en donde se guardarán las densidades y direcciones
    #de los puntos definidos por el atractor de lorez.
    densidades = []  
    direcciones = []
    max_densidades = []  

    #Analizamos cada una de las perspectivas definidas anteriormente.
    for v1, v2 in vistas:
        #Creamos base de la matríz de las densidades:
        dens = np.zeros((height, width), dtype = np.float32)
        #Creamos matríz que guarda los ángulos generados por la trayectoria:
        angs = np.zeros((height, width), dtype = np.float32)  
        #Iniciamos desde 1 para analizar cada punto con el previo a este, así
        #generando una comparación entre todo punto consecutivo.
        for i in range(1, len(puntos)): 
            p1, p2 = puntos[i - 1], puntos[i]
            #Normalizamos cada punto dentro del conjunto lorenz.
            #Además, añadimos los puntos por cada perspectiva (mapeo).
            x = int((p2[{'x' : 0,'y' : 1,'z' : 2}[v1]] - minmax[v1][0]) / (minmax[v1][1] - minmax[v1][0]) * (width - 1))
            y = int((p2[{'x' : 0,'y' : 1,'z' : 2}[v2]] - minmax[v2][0]) / (minmax[v2][1] - minmax[v2][0]) * (height - 1))
            dx = p2[{'x' : 0,'y' : 1,'z' : 2}[v1]] - p1[{'x' : 0,'y' : 1,'z' : 2}[v1]]
            dy = p2[{'x' : 0,'y' : 1,'z' : 2}[v2]] - p1[{'x' : 0,'y' : 1,'z' : 2}[v2]]
            if 0 <= x < width and 0 <= y < height: 
                #Rellenamos las dos listas(de matrizes) creadas previamente.
                dens[y, x] += 1 
                angs[y, x] = math.atan2(dy, dx)
        densidades.append(dens)
        direcciones.append(angs)
        #También definimos separadamente la máximas densidades, para así poder
        #usar en la definición de los colores después.
        max_densidades.append(np.max(dens))  
        
    #Creamos la ventana donde se visualizará la totalidad del modelo.
    win = pyglet.window.Window(width, height, "Atractor de Lorenz")
    
    vertices = np.array([-2, -9,  1, -1,  1, 1,  -1, 1], dtype = np.float32) 
    indices = np.array([0, 1, 2, 2, 3, 0], dtype = np.uint32) 
    
    #Implementación de los Shaders:
    with open(Path(os.path.dirname(__file__)) / "vertex_program.glsl") as shader:    
        vertex_src = shader.read()
    with open(Path(os.path.dirname(__file__)) / "fragment_program.glsl") as shader:
        fragment_src = shader.read()

    #Inspo : ejemplo - caja de juguetes - chroma_key.
    vert_shader = pyglet.graphics.shader.Shader(vertex_src, "vertex")   
    frag_shader = pyglet.graphics.shader.Shader(fragment_src, "fragment")   
    pipeline = pyglet.graphics.shader.ShaderProgram(vert_shader, frag_shader)   

    gpu_data = pipeline.vertex_list_indexed(4, GL.GL_TRIANGLES, indices) 
    gpu_data.position[:] = vertices

    #Teniendo los shders, solo falta añadir las texturas necesarias para
    #finalizar la configuración visual de nuestro grafo.Estas dados los 
    #ángulos y densidades calculados anteriormente:
    
    #Nuevamente, inspo : caja_de_juguetes : chroma_key.
    def upload_textures(idx):
        #Implementamos densidad normalizada:
        dens_norm = (densidades[idx] / max_densidades[idx]).astype(np.float32) 
        #Analogo con angulos normalizados:
        ang_norm = ((direcciones[idx] + math.pi) / (2 * math.pi)).astype(np.float32)

        dens_bytes = (dens_norm * 255).astype(np.uint8).tobytes()  
        ang_bytes = (ang_norm * 255).astype(np.uint8).tobytes()  

        tex_densidad = pyglet.image.ImageData(width, height, 'I', dens_bytes).get_texture()
        tex_angulo = pyglet.image.ImageData(width, height, 'I', ang_bytes).get_texture()    

        GL.glBindTexture(GL.GL_TEXTURE_2D, tex_densidad.id)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MIN_FILTER, GL.GL_NEAREST)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MAG_FILTER, GL.GL_NEAREST)

        GL.glBindTexture(GL.GL_TEXTURE_2D, tex_angulo.id)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MIN_FILTER, GL.GL_NEAREST)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MAG_FILTER, GL.GL_NEAREST)

        return tex_densidad, tex_angulo

    tex_densidad, tex_angulo = upload_textures(vistaAct)

    pipeline["resolution"] = np.array([width, height])
    
    #Finalmente, definimos las interacciones que uno tiene con el gráfico tras su ejecución.    
    @win.event
    def on_draw():  
        GL.glClearColor(1.0, 1.0, 1.0, 1.0) 
        win.clear() 
        
        GL.glActiveTexture(GL.GL_TEXTURE0)  
        GL.glBindTexture(GL.GL_TEXTURE_2D, tex_densidad.id) 
        pipeline["densityTex"] = 0  

        GL.glActiveTexture(GL.GL_TEXTURE1) 
        GL.glBindTexture(GL.GL_TEXTURE_2D, tex_angulo.id)  
        pipeline["angleTex"] = 1    

        pipeline.use() 
        gpu_data.draw(GL.GL_TRIANGLES)  

    @win.event
    def on_key_press(symbol, modifiers):    
        nonlocal vistaAct, tex_densidad, tex_angulo  
        if symbol == key.SPACE:
            vistaAct = (vistaAct + 1) % 3   
            tex_densidad, tex_angulo = upload_textures(vistaAct)  

    pyglet.app.run()    
