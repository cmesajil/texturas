from OpenGL.GL import *
from .Mesh import *
import numpy as np
import pygame
from .Utils import *

class LoadMesh(Mesh):
    def __init__(self, filename, program_id, texture_file=None, draw_type=GL_TRIANGLES,
                 location=pygame.Vector3(0, 0, 0),
                 rotation=Rotation(0, pygame.Vector3(0, 1, 0)),
                 scale=pygame.Vector3(1, 1, 1),
                 move_rotation=Rotation(0, pygame.Vector3(0, 1, 0)),
                 move_translate=pygame.Vector3(0, 0, 0),
                 move_scale=pygame.Vector3(1, 1, 1),
                 ):
        coordinates, triangles, uvs, uvs_ind, normals, normal_ind = self.load_drawing(filename)
        vertices = format_vertices(coordinates, triangles)
        vertex_normals = format_vertices(normals, normal_ind)
        vertex_uvs = format_vertices(uvs, uvs_ind)
        colors = []
        for i in range(len(vertices)):
            colors.append(1)
            colors.append(1)
            colors.append(1)
        
        # Si se proporciona un archivo de textura, cargamos la textura
        self.texture_id = None
        if texture_file:
            texture_id = self.load_texture(texture_file)

        super().__init__(program_id, vertices, vertex_normals, vertex_uvs, colors, draw_type, location, rotation, scale,
                         move_rotation=move_rotation,
                         move_translate=move_translate,
                         move_scale=move_scale,
                         texture_id = texture_id)
        
    def load_texture(self, filename):
        """ Cargar una textura en OpenGL """
        texture_surface = pygame.image.load(filename)
        # ❌ ELIMINAR: texture_surface = texture_surface.convert()
        
        texture_data = pygame.image.tostring(texture_surface, "RGB", True)  # True = flip vertical
        width = texture_surface.get_width()
        height = texture_surface.get_height()
        
        # Crear la textura en OpenGL
        texture_id = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, texture_id)
        
        # ✅ AGREGAR: Parámetros de wrapping
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
        
        # Parámetros de filtrado
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        
        # Cargar la imagen en la textura
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGB, width, height, 0, GL_RGB, GL_UNSIGNED_BYTE, texture_data)
        
        return texture_id

    def load_drawing(self, filename):
        """ Cargar los datos de un archivo OBJ """
        vertices = []
        triangles = []
        normals = []
        normal_ind = []
        uvs = []
        uvs_ind = []
        with open(filename) as fp:
            line = fp.readline()
            while line:
                if line[:2] == "v ":
                    vx, vy, vz = [float(value) for value in line[2:].split()]
                    vertices.append((vx, vy, vz))
                if line[:2] == "vn":
                    vx, vy, vz = [float(value) for value in line[3:].split()]
                    normals.append((vx, vy, vz))
                if line[:2] == "vt":
                    vx, vy = [float(value) for value in line[3:].split()]
                    uvs.append((vx, vy))
                if line[:2] == "f ":
                    t1, t2, t3 = [value for value in line[2:].split()]
                    triangles.append([int(value) for value in t1.split('/')][0]-1)
                    triangles.append([int(value) for value in t2.split('/')][0]-1)
                    triangles.append([int(value) for value in t3.split('/')][0]-1)
                    uvs_ind.append([int(value) for value in t1.split('/')][1] - 1)
                    uvs_ind.append([int(value) for value in t2.split('/')][1] - 1)
                    uvs_ind.append([int(value) for value in t3.split('/')][1] - 1)
                    normal_ind.append([int(value) for value in t1.split('/')][2] - 1)
                    normal_ind.append([int(value) for value in t2.split('/')][2] - 1)
                    normal_ind.append([int(value) for value in t3.split('/')][2] - 1)
                line = fp.readline()
        return vertices, triangles, uvs, uvs_ind, normals, normal_ind
