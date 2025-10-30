from glApp.PyOGApp import *
from glApp.Utils import *
from glApp.Square import *
from glApp.Triangle import *
from glApp.Axes import *
from glApp.Cube import *
from glApp.LoadMesh import *
import math

vertex_shader = r'''
#version 330 core

uniform vec3 light_pos; // posición de la luz en espacio mundial

in vec3 position;
in vec3 vertex_color;
in vec3 vertex_normal;
in vec2 vertex_texcoord;

uniform mat4 projection_mat;
uniform mat4 model_mat;
uniform mat4 view_mat;

out vec3 frag_color;
out vec3 frag_normal;
out vec3 frag_pos;
out vec2 frag_texcoord;

void main()
{
    gl_Position = projection_mat * view_mat * model_mat * vec4(position, 1.0);
    frag_pos = vec3(model_mat * vec4(position, 1.0));
    frag_normal = mat3(transpose(inverse(model_mat))) * vertex_normal;
    frag_color = vertex_color;
    frag_texcoord = vertex_texcoord; // ✅ Pasa las UV al fragment shader
}

'''

fragment_shader = r'''
#version 330 core

in vec3 frag_color;
in vec3 frag_normal;
in vec3 frag_pos;
in vec2 frag_texcoord;     // ✅ Recibe UVs correctamente

uniform sampler2D texture_sampler;  // ✅ Textura
uniform vec3 light_pos_diffuse;
uniform vec3 light_pos_specular;
uniform vec3 view_pos;

out vec4 final_color;

void main() {
    vec3 light_color = vec3(1.0, 1.0, 1.0);
    float ambient_strength = 0.1;
    float specular_strength = 2.0;
    int shininess = 60;

    vec3 norm = normalize(frag_normal);

    // 🔹 Luz ambiental
    vec3 ambient = ambient_strength * light_color;

    // 🔹 Luz difusa
    vec3 light_dir_diffuse = normalize(light_pos_diffuse - frag_pos);
    float diff = max(dot(norm, light_dir_diffuse), 0.0);
    vec3 diffuse = diff * light_color;

    // 🔹 Luz especular
    vec3 light_dir_specular = normalize(light_pos_specular - frag_pos);
    vec3 view_dir = normalize(view_pos - frag_pos);
    vec3 halfway_dir = normalize(light_dir_specular + view_dir);
    float spec = pow(max(dot(norm, halfway_dir), 0.0), shininess);
    vec3 specular = specular_strength * spec * light_color;

    // ✅ Color final con textura
    vec4 tex_color = texture(texture_sampler, frag_texcoord);
    vec3 result = (ambient + 1.2*diffuse + specular) * frag_color * tex_color.rgb;
    final_color = vec4(result, 1.0); // Mantiene tu alpha en 0.5
}


'''


class ShaderObjects(PyOGApp):

    def __init__(self):
        super().__init__(850, 200, 1000, 800)
        self.axes = None
        self.moving_cube = None
        self.teapot1 = None
        self.teapot2 = None


    def initialise(self):
        self.program_id = create_program(vertex_shader, fragment_shader)
        #self.axes = Axes(self.program_id, pygame.Vector3(0, 0, 0))
        #self.moving_cube = Cube(self.program_id, location=pygame.Vector3(2, 1, 2),
         #                       move_rotation=Rotation(1, pygame.Vector3(0, 1, 0)))
        #self.teapot1 = LoadMesh("models/teapot.obj", self.program_id,
         #                       move_translate=pygame.Vector3(0.1, 0, 0),
          #                      move_rotation=Rotation(2, pygame.Vector3(1, 1, 0)))
        self.teapot2 = LoadMesh("esfera.obj", self.program_id,
                                location=pygame.Vector3(0, 0, 0),
                                scale=pygame.Vector3(1.0, 1.0, 1.0),
                                move_rotation=Rotation(1, pygame.Vector3(0, 1, 1)),
                                texture_file="aguaclara.png")
        self.camera = Camera(self.program_id, self.screen_width, self.screen_height)
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

            # === Nueva línea: posición de la luz ===
        glUseProgram(self.program_id)

        # Luz difusa (esta se moverá)
        self.light_diffuse = pygame.Vector3(0.0, -2.0, 5.0) # y positivo arriba 

        # Luz especular (fija)
        self.light_specular = pygame.Vector3(3.0, 15.0, 5.0)

        # Enviar valores iniciales
        glUniform3f(glGetUniformLocation(self.program_id, "light_pos_diffuse"),
                    self.light_diffuse.x, self.light_diffuse.y, self.light_diffuse.z)
        glUniform3f(glGetUniformLocation(self.program_id, "light_pos_specular"),
                    self.light_specular.x, self.light_specular.y, self.light_specular.z)


    def camera_init(self):
        pass

    def display(self):
        glClearColor(1.0, 1.0, 1.0, 1.0)  # ⬅️ Fondo blanco
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        glUseProgram(self.program_id)
        self.camera.update()
        #self.axes.draw()
        #self.moving_cube.draw()
        #self.teapot1.draw()
        view_pos = self.camera.camera_position  # ✅ usa la propiedad definida
        glUniform3f(glGetUniformLocation(self.program_id, "view_pos"),
                    view_pos[0], view_pos[1], view_pos[2])
        time_now = pygame.time.get_ticks() / 1000.0
        
        '''
        #luz moviendose
        self.light_diffuse.x = 5.0 * math.cos(time_now)
        self.light_diffuse.z = 5.0 * math.sin(time_now)

        glUniform3f(glGetUniformLocation(self.program_id, "light_pos_diffuse"),
                    self.light_diffuse.x, self.light_diffuse.y, self.light_diffuse.z)

        # La luz especular no se toca, queda fija
        glUniform3f(glGetUniformLocation(self.program_id, "light_pos_specular"),
                    self.light_specular.x, self.light_specular.y, self.light_specular.z)
        '''
        glDepthMask(GL_FALSE)
        self.teapot2.draw()
        glDepthMask(GL_TRUE)


ShaderObjects().mainloop()
