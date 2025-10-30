import pygame
from pygame.locals import *
from OpenGL.GL import *
from OpenGL.GLU import *
import numpy as np

# ========== SHADERS ==========
vertex_shader = """
#version 330 core

in vec3 position;
in vec2 vertex_uv;
in vec3 vertex_normal;

uniform mat4 model_mat;
uniform mat4 view_mat;
uniform mat4 projection_mat;

out vec2 uv;
out vec3 frag_normal;
out vec3 frag_pos;

void main()
{
    gl_Position = projection_mat * view_mat * model_mat * vec4(position, 1.0);
    uv = vertex_uv;
    frag_pos = vec3(model_mat * vec4(position, 1.0));
    frag_normal = mat3(transpose(inverse(model_mat))) * vertex_normal;
}
"""

fragment_shader = """
#version 330 core

in vec2 uv;
in vec3 frag_normal;
in vec3 frag_pos;

uniform sampler2D texture_sampler;
uniform vec3 light_pos;
uniform vec3 view_pos;

out vec4 frag_color;

void main()
{
    // Textura
    vec4 tex_color = texture(texture_sampler, uv);
    
    // Iluminación ambiente
    float ambient_strength = 0.3;
    vec3 ambient = ambient_strength * vec3(1.0);
    
    // Iluminación difusa
    vec3 norm = normalize(frag_normal);
    vec3 light_dir = normalize(light_pos - frag_pos);
    float diff = max(dot(norm, light_dir), 0.0);
    vec3 diffuse = diff * vec3(1.0);
    
    // Iluminación especular
    float specular_strength = 0.5;
    vec3 view_dir = normalize(view_pos - frag_pos);
    vec3 reflect_dir = reflect(-light_dir, norm);
    float spec = pow(max(dot(view_dir, reflect_dir), 0.0), 32);
    vec3 specular = specular_strength * spec * vec3(1.0);
    
    // Resultado final
    vec3 result = (ambient + diffuse + specular) * tex_color.rgb;
    frag_color = vec4(result, 1.0);
}
"""

# ========== FUNCIONES AUXILIARES ==========
def compile_shader(source, shader_type):
    shader = glCreateShader(shader_type)
    glShaderSource(shader, source)
    glCompileShader(shader)
    
    if not glGetShaderiv(shader, GL_COMPILE_STATUS):
        error = glGetShaderInfoLog(shader).decode()
        print(f"Error compilando shader: {error}")
        raise Exception(error)
    
    return shader

def create_program(vertex_src, fragment_src):
    vertex = compile_shader(vertex_src, GL_VERTEX_SHADER)
    fragment = compile_shader(fragment_src, GL_FRAGMENT_SHADER)
    
    program = glCreateProgram()
    glAttachShader(program, vertex)
    glAttachShader(program, fragment)
    glLinkProgram(program)
    
    if not glGetProgramiv(program, GL_LINK_STATUS):
        error = glGetProgramInfoLog(program).decode()
        print(f"Error enlazando programa: {error}")
        raise Exception(error)
    
    glDeleteShader(vertex)
    glDeleteShader(fragment)
    
    return program

def load_texture(filename):
    texture_surface = pygame.image.load(filename)
    texture_data = pygame.image.tostring(texture_surface, "RGB", True)
    width = texture_surface.get_width()
    height = texture_surface.get_height()
    
    texture_id = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, texture_id)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGB, width, height, 0, GL_RGB, GL_UNSIGNED_BYTE, texture_data)
    
    return texture_id

def load_obj(filename):
    vertices = []
    uvs = []
    normals = []
    faces = []
    
    with open(filename, 'r') as f:
        for line in f:
            if line.startswith('v '):
                vertices.append(list(map(float, line.split()[1:4])))
            elif line.startswith('vt '):
                uvs.append(list(map(float, line.split()[1:3])))
            elif line.startswith('vn '):
                normals.append(list(map(float, line.split()[1:4])))
            elif line.startswith('f '):
                face = []
                for vertex in line.split()[1:]:
                    indices = vertex.split('/')
                    face.append([int(indices[0]), int(indices[1]) if len(indices) > 1 and indices[1] else 0,
                                int(indices[2]) if len(indices) > 2 else 0])
                faces.append(face)
    
    # Convertir a arrays de OpenGL
    vertex_data = []
    uv_data = []
    normal_data = []
    
    for face in faces:
        for v_idx, uv_idx, n_idx in face:
            vertex_data.extend(vertices[v_idx - 1])
            if uv_idx > 0:
                uv_data.extend(uvs[uv_idx - 1])
            else:
                uv_data.extend([0.0, 0.0])
            if n_idx > 0:
                normal_data.extend(normals[n_idx - 1])
            else:
                normal_data.extend([0.0, 0.0, 1.0])
    
    return np.array(vertex_data, dtype=np.float32), \
           np.array(uv_data, dtype=np.float32), \
           np.array(normal_data, dtype=np.float32)

def create_vao(program, vertices, uvs, normals):
    vao = glGenVertexArrays(1)
    glBindVertexArray(vao)
    
    # Buffer de vértices
    vbo = glGenBuffers(1)
    glBindBuffer(GL_ARRAY_BUFFER, vbo)
    glBufferData(GL_ARRAY_BUFFER, vertices.nbytes, vertices, GL_STATIC_DRAW)
    position_loc = glGetAttribLocation(program, "position")
    glEnableVertexAttribArray(position_loc)
    glVertexAttribPointer(position_loc, 3, GL_FLOAT, GL_FALSE, 0, None)
    
    # Buffer de UVs
    uv_vbo = glGenBuffers(1)
    glBindBuffer(GL_ARRAY_BUFFER, uv_vbo)
    glBufferData(GL_ARRAY_BUFFER, uvs.nbytes, uvs, GL_STATIC_DRAW)
    uv_loc = glGetAttribLocation(program, "vertex_uv")
    glEnableVertexAttribArray(uv_loc)
    glVertexAttribPointer(uv_loc, 2, GL_FLOAT, GL_FALSE, 0, None)
    
    # Buffer de normales
    normal_vbo = glGenBuffers(1)
    glBindBuffer(GL_ARRAY_BUFFER, normal_vbo)
    glBufferData(GL_ARRAY_BUFFER, normals.nbytes, normals, GL_STATIC_DRAW)
    normal_loc = glGetAttribLocation(program, "vertex_normal")
    glEnableVertexAttribArray(normal_loc)
    glVertexAttribPointer(normal_loc, 3, GL_FLOAT, GL_FALSE, 0, None)
    
    glBindVertexArray(0)
    
    return vao, len(vertices) // 3

def perspective_matrix(fov, aspect, near, far):
    f = 1.0 / np.tan(np.radians(fov) / 2.0)
    return np.array([
        [f/aspect, 0, 0, 0],
        [0, f, 0, 0],
        [0, 0, (far+near)/(near-far), (2*far*near)/(near-far)],
        [0, 0, -1, 0]
    ], dtype=np.float32)

def look_at(eye, center, up):
    f = (center - eye)
    f = f / np.linalg.norm(f)
    s = np.cross(f, up)
    s = s / np.linalg.norm(s)
    u = np.cross(s, f)
    
    return np.array([
        [s[0], s[1], s[2], -np.dot(s, eye)],
        [u[0], u[1], u[2], -np.dot(u, eye)],
        [-f[0], -f[1], -f[2], np.dot(f, eye)],
        [0, 0, 0, 1]
    ], dtype=np.float32)

def rotation_matrix(angle, axis):
    axis = axis / np.linalg.norm(axis)
    x, y, z = axis
    c = np.cos(angle)
    s = np.sin(angle)
    
    return np.array([
        [c + x*x*(1-c), x*y*(1-c) - z*s, x*z*(1-c) + y*s, 0],
        [y*x*(1-c) + z*s, c + y*y*(1-c), y*z*(1-c) - x*s, 0],
        [z*x*(1-c) - y*s, z*y*(1-c) + x*s, c + z*z*(1-c), 0],
        [0, 0, 0, 1]
    ], dtype=np.float32)

# ========== MAIN ==========
def main():
    # Configuración
    obj_file = 'esfera.obj'  # Cambia por tu archivo OBJ
    texture_file = 'crate.png'  # Cambia por tu textura
    
    # Inicializar Pygame y OpenGL
    pygame.init()
    screen_width, screen_height = 800, 600
    pygame.display.set_mode((screen_width, screen_height), DOUBLEBUF | OPENGL)
    pygame.display.set_caption("OBJ Loader con Textura")
    
    # Crear programa de shaders
    program = create_program(vertex_shader, fragment_shader)
    
    # Cargar modelo y textura
    vertices, uvs, normals = load_obj(obj_file)
    texture_id = load_texture(texture_file)
    vao, vertex_count = create_vao(program, vertices, uvs, normals)
    
    # Configurar OpenGL
    glEnable(GL_DEPTH_TEST)
    glClearColor(0.2, 0.3, 0.3, 1.0)
    
    # Matrices
    projection = perspective_matrix(45, screen_width/screen_height, 0.1, 100.0)
    
    # Posición de cámara
    camera_pos = np.array([0.0, 0.0, 5.0], dtype=np.float32)
    camera_target = np.array([0.0, 0.0, 0.0], dtype=np.float32)
    camera_up = np.array([0.0, 1.0, 0.0], dtype=np.float32)
    
    # Luz
    light_pos = np.array([5.0, 5.0, 5.0], dtype=np.float32)
    
    # Variables de animación
    angle = 0.0
    clock = pygame.time.Clock()
    
    # Loop principal
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == QUIT:
                running = False
            elif event.type == KEYDOWN:
                if event.key == K_ESCAPE:
                    running = False
        
        # Actualizar rotación
        angle += 0.01
        model = rotation_matrix(angle, np.array([0.5, 1.0, 0.0]))
        view = look_at(camera_pos, camera_target, camera_up)
        
        # Limpiar pantalla
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        
        # Usar programa y configurar uniforms
        glUseProgram(program)
        
        # Enviar matrices
        glUniformMatrix4fv(glGetUniformLocation(program, "model_mat"), 1, GL_TRUE, model)
        glUniformMatrix4fv(glGetUniformLocation(program, "view_mat"), 1, GL_TRUE, view)
        glUniformMatrix4fv(glGetUniformLocation(program, "projection_mat"), 1, GL_TRUE, projection)
        
        # Enviar posiciones
        glUniform3fv(glGetUniformLocation(program, "light_pos"), 1, light_pos)
        glUniform3fv(glGetUniformLocation(program, "view_pos"), 1, camera_pos)
        
        # Enviar textura
        glActiveTexture(GL_TEXTURE0)
        glBindTexture(GL_TEXTURE_2D, texture_id)
        glUniform1i(glGetUniformLocation(program, "texture_sampler"), 0)
        
        # Dibujar
        glBindVertexArray(vao)
        glDrawArrays(GL_TRIANGLES, 0, vertex_count)
        
        pygame.display.flip()
        clock.tick(60)
    
    pygame.quit()

if __name__ == '__main__':
    main()