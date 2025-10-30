from glApp.PyOGApp import *
from glApp.Utils import *
from glApp.Square import *
from glApp.Triangle import *
from glApp.Axes import *
from glApp.Cube import *
from glApp.LoadMesh import *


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
    frag_texcoord = vertex_texcoord;
}
'''

fragment_shader = r'''
#version 330 core

in vec3 frag_color;
in vec3 frag_normal;
in vec3 frag_pos;
in vec2 frag_texcoord;

uniform sampler2D texture_sampler;
uniform vec3 light_pos_diffuse[3];    // 💡 tres luces difusas
uniform vec3 light_pos_specular[3];   // 💎 tres luces especulares
uniform vec3 view_pos;

out vec4 final_color;

void main()
{
    vec3 light_color = vec3(0.5, 0.5, 0.5);
    float ambient_strength = 0.3;  //bajo ambiente
    float specular_strength = 1.2; 
    int shininess = 30;      

    vec3 norm = normalize(frag_normal);

    // 🌙 Curvatura para forma de media luna u óvalo
    vec3 curved_norm = normalize(vec3(
        norm.x * 1.2,        // estira en X (ovalado)
        norm.y * 1.9,        // comprime en Y
        norm.z + 1.2 * sin(frag_pos.x * 0.9)  // curva suave dependiente de posición
    ));

    // 1️⃣ Luz ambiental
    vec3 ambient = ambient_strength * light_color;

    // 2️⃣ Luces difusas con curvatura aplicada
    vec3 total_diffuse = vec3(0.0);
    for (int i = 0; i < 2; i++) {
        vec3 light_dir = normalize(light_pos_diffuse[i] - frag_pos);
        float diff = max(dot(curved_norm, light_dir), 0.0);
        total_diffuse += diff * light_color;
    }

    // 3️⃣ Luces especulares normales (modelo Blinn-Phong)
    vec3 view_dir = normalize(view_pos - frag_pos);
    vec3 total_specular = vec3(0.0);
    for (int i = 0; i < 2; i++){ 
    vec3 light_dir = normalize(light_pos_specular[i] - frag_pos); 
    vec3 halfway_dir = normalize(light_dir + view_dir); 
    // ✨ curva especular para forma de brillo en media luna 
    float curve_factor = 0.6 + 0.4 * sin(frag_pos.y * 0.8); 
    float spec = pow(max(dot(curved_norm, halfway_dir), 0.0), shininess) * curve_factor; 
    total_specular += specular_strength * spec * light_color; }

    // 4️⃣ Luz difusa adicional (más suave, tipo “halo”)
    vec3 diffuse_extra_color = vec3(1.0, 1.0, 1.0);
    vec3 light_dir3 = normalize(light_pos_diffuse[2] - frag_pos);
    float diff3 = pow(max(dot(curved_norm, light_dir3), 0.0), 0.6); // suaviza forma circular
    vec3 diffuse_extra = diff3 * diffuse_extra_color;

    // 5️⃣ Luz especular con modelo Phong clásico (tercera extra)
    vec3 phong_color = vec3(1.0, 1.0, 1.0);
    float phong_shininess = 80.0;
    float phong_strength = 1.2;

    vec3 light_dir_spec3 = normalize(light_pos_specular[2] - frag_pos);
    vec3 reflect_dir = reflect(-light_dir_spec3, curved_norm);
    float spec3 = pow(max(dot(view_dir, reflect_dir), 0.0), phong_shininess);
    vec3 specular_extra = phong_strength * spec3 * phong_color;

    // ✅ Toma el color desde la textura
    vec4 tex_color = texture(texture_sampler, frag_texcoord);

    // ✅ Combinación final
    vec3 result = (ambient + 1.5 * total_diffuse + total_specular + 2.0 * diffuse_extra + specular_extra)
                  * frag_color * tex_color.rgb;

    final_color = vec4(result, 1.0);
}

'''


class ShaderObjects(PyOGApp):

    def __init__(self):
        super().__init__(850, 200, 1000, 800)
        self.teapot = None

    def initialise(self):
        self.program_id = create_program(vertex_shader, fragment_shader)

        self.teapot = LoadMesh("esfera.obj", self.program_id,
                               location=pygame.Vector3(0, 0, 0),
                               scale=pygame.Vector3(1.0, 1.0, 1.0),
                               move_rotation=Rotation(0, pygame.Vector3(0, 1, 0)),
                               texture_file="acero.png")

        self.camera = Camera(self.program_id, self.screen_width, self.screen_height)
        glEnable(GL_DEPTH_TEST)
        glUseProgram(self.program_id)

        # 🔆 Luces difusas (3)
        self.light_diffuse = [
            pygame.Vector3(0.0, 10.0, 5.0),
            pygame.Vector3(-15.0, -5.0, 3.0),
            pygame.Vector3(10.0, 0.0, -8.0)   # ✨ nueva luz difusa
        ]

        # 💎 Luces especulares (3)
        self.light_specular = [
            pygame.Vector3(3.0, 5.0, 5.0),
            pygame.Vector3(17.0, -25.0, 8.0),
            pygame.Vector3(5.0, 5.0, -10.0)   # ✨ nueva luz con modelo Phong
        ]

        # Enviar posiciones al shader
        for i in range(3):
            glUniform3f(glGetUniformLocation(self.program_id, f"light_pos_diffuse[{i}]"),
                        self.light_diffuse[i].x, self.light_diffuse[i].y, self.light_diffuse[i].z)
            glUniform3f(glGetUniformLocation(self.program_id, f"light_pos_specular[{i}]"),
                        self.light_specular[i].x, self.light_specular[i].y, self.light_specular[i].z)

    def camera_init(self):
        pass

    def display(self):
        glClearColor(1.0, 1.0, 1.0, 1.0)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        glUseProgram(self.program_id)
        self.camera.update()

        view_pos = self.camera.camera_position
        glUniform3f(glGetUniformLocation(self.program_id, "view_pos"),
                    view_pos[0], view_pos[1], view_pos[2])

        self.teapot.draw()


ShaderObjects().mainloop()
